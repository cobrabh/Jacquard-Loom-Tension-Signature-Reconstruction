from pathlib import Path
import random
import string

import pandas as pd


LANES = 16
ALPHABET = string.digits + string.ascii_uppercase
FAMILIES = ["linen", "cotton", "hemp", "silk"]
PHASES = ["draft", "sley", "beat", "takeup", "lease"]
HUMIDITY = ["dry", "nominal", "damp", "saturated"]
MODES = ["edge", "center", "neighbor", "global"]
OPS = ["LOAD", "PULL", "BLEED", "TWIST", "DYE", "SWAP", "CROSS", "SPLICE", "MIRROR", "SHIFT", "CLAMP", "KNOT"]


def _b36(value):
    return ALPHABET[int(value) % 36]


def _blank():
    return [{"t": 0, "c": 0, "x": 0, "f": 0} for _ in range(LANES)]


def _clip(value, lo=0, hi=96):
    return max(lo, min(hi, int(value)))


def _execute(state, op):
    parts = op.split()
    cmd = parts[0]
    if cmd == "LOAD":
        _, i, t, c, x, f = parts
        state[int(i)] = {"t": int(t) % 97, "c": int(c) % 12, "x": int(x) % 8, "f": int(f) % 6}
    elif cmd == "PULL":
        _, i, d = parts
        lane = state[int(i)]
        lane["t"] = _clip(lane["t"] + int(d))
    elif cmd == "BLEED":
        _, i, d = parts
        lane = state[int(i)]
        lane["t"] = _clip(lane["t"] - int(d))
        lane["c"] = (lane["c"] + int(d)) % 12
    elif cmd == "TWIST":
        _, i, d = parts
        lane = state[int(i)]
        lane["x"] = (lane["x"] + int(d)) % 8
        lane["t"] = _clip(lane["t"] + (int(d) % 3) - 1)
    elif cmd == "DYE":
        _, i, d = parts
        lane = state[int(i)]
        lane["c"] = (lane["c"] + int(d)) % 12
    elif cmd == "SWAP":
        _, a, b = parts
        a, b = int(a), int(b)
        state[a], state[b] = state[b], state[a]
    elif cmd == "CROSS":
        _, a, b, w = parts
        a, b, w = int(a), int(b), int(w)
        la, lb = state[a], state[b]
        ta, tb = la["t"], lb["t"]
        la["t"] = _clip((ta * (10 - w) + tb * w) // 10)
        lb["t"] = _clip((tb * (10 - w) + ta * w) // 10)
        la["x"], lb["x"] = (la["x"] + lb["f"]) % 8, (lb["x"] + la["f"]) % 8
    elif cmd == "SPLICE":
        _, dst, a, b = parts
        dst, a, b = int(dst), int(a), int(b)
        la, lb = state[a], state[b]
        state[dst] = {
            "t": _clip((la["t"] + lb["t"]) // 2 + ((la["x"] - lb["x"]) % 5) - 2),
            "c": (la["c"] * 2 + lb["c"]) % 12,
            "x": (la["x"] + 2 * lb["x"]) % 8,
            "f": (la["f"] + lb["f"] + dst) % 6,
        }
    elif cmd == "MIRROR":
        _, lo, hi = parts
        lo, hi = int(lo), int(hi)
        state[lo:hi + 1] = list(reversed(state[lo:hi + 1]))
    elif cmd == "SHIFT":
        _, k = parts
        k = int(k) % LANES
        state[:] = state[-k:] + state[:-k]
    elif cmd == "CLAMP":
        _, i, lo, hi = parts
        lane = state[int(i)]
        lane["t"] = _clip(lane["t"], int(lo), int(hi))
    elif cmd == "KNOT":
        _, i, s = parts
        i, s = int(i), int(s)
        left = state[(i - 1) % LANES]
        lane = state[i]
        right = state[(i + 1) % LANES]
        lane["t"] = _clip(lane["t"] + ((left["t"] + right["t"] + s) % 11) - 5)
        lane["f"] = (lane["f"] + left["f"] + right["f"] + s) % 6


def run(program):
    state = _blank()
    for op in program.split(" ; "):
        _execute(state, op)
    return state


def signature(state, query_lane, query_mode, warp_family, shuttle_phase, humidity_band):
    q = int(query_lane)
    fam = FAMILIES.index(warp_family)
    phase = PHASES.index(shuttle_phase)
    hum = HUMIDITY.index(humidity_band)
    lane = state[q]
    left = state[(q - 1) % LANES]
    right = state[(q + 1) % LANES]
    total_t = sum(x["t"] for x in state)
    total_c = sum(x["c"] for x in state)
    total_x = sum(x["x"] for x in state)
    total_f = sum(x["f"] for x in state)

    if query_mode == "edge":
        vals = [
            lane["t"] + 3 * left["x"] + fam * 7 + hum,
            abs(lane["c"] - right["c"]) * 5 + phase * 4 + left["f"],
            lane["x"] * 6 + right["f"] * 3 + q,
            (left["t"] + right["t"]) // 3 + hum * 8,
            lane["f"] * 9 + total_x + fam,
        ]
    elif query_mode == "center":
        vals = [
            (lane["t"] + left["t"] + right["t"]) // 2 + phase,
            (lane["c"] * 7 + total_c + hum * 5),
            (lane["x"] + left["x"] + right["x"]) * 4 + fam * 6,
            (lane["f"] * 11 + total_f + q),
            (total_t // 9) + lane["c"] * 3,
        ]
    elif query_mode == "neighbor":
        vals = [
            abs(left["t"] - right["t"]) + lane["x"] * 2,
            (left["c"] + 2 * right["c"] + phase * 3),
            (left["f"] * right["f"] + fam * 5 + hum),
            (lane["t"] // 4 + total_x + q * 2),
            (right["x"] * 8 + left["x"] * 3 + lane["f"]),
        ]
    else:
        vals = [
            total_t // 11 + fam * 5,
            total_c * 2 + phase * 9,
            total_x * 3 + hum * 7,
            total_f * 5 + q,
            (lane["t"] + 4 * lane["c"] + 7 * lane["x"] + 9 * lane["f"]),
        ]
    return "".join(_b36(v) for v in vals)


def build_program(rng, hard=False):
    ops = []
    for i in range(LANES):
        ops.append(f"LOAD {i} {rng.randrange(20, 78)} {rng.randrange(12)} {rng.randrange(8)} {rng.randrange(6)}")
    n_extra = rng.randrange(42, 72) if hard else rng.randrange(24, 48)
    for _ in range(n_extra):
        cmd = rng.choices(OPS[1:], weights=[8, 6, 6, 4, 5, 5, 5, 5, 4, 4, 5])[0]
        if cmd == "PULL":
            ops.append(f"PULL {rng.randrange(LANES)} {rng.randrange(-9, 16)}")
        elif cmd == "BLEED":
            ops.append(f"BLEED {rng.randrange(LANES)} {rng.randrange(1, 14)}")
        elif cmd == "TWIST":
            ops.append(f"TWIST {rng.randrange(LANES)} {rng.randrange(-5, 8)}")
        elif cmd == "DYE":
            ops.append(f"DYE {rng.randrange(LANES)} {rng.randrange(-7, 9)}")
        elif cmd == "SWAP":
            a, b = rng.sample(range(LANES), 2)
            ops.append(f"SWAP {a} {b}")
        elif cmd == "CROSS":
            a, b = rng.sample(range(LANES), 2)
            ops.append(f"CROSS {a} {b} {rng.randrange(2, 9)}")
        elif cmd == "SPLICE":
            dst, a, b = rng.sample(range(LANES), 3)
            ops.append(f"SPLICE {dst} {a} {b}")
        elif cmd == "MIRROR":
            lo = rng.randrange(0, 12)
            hi = rng.randrange(lo + 2, 16)
            ops.append(f"MIRROR {lo} {hi}")
        elif cmd == "SHIFT":
            ops.append(f"SHIFT {rng.randrange(1, 16)}")
        elif cmd == "CLAMP":
            lo = rng.randrange(8, 48)
            hi = rng.randrange(lo + 12, 97)
            ops.append(f"CLAMP {rng.randrange(LANES)} {lo} {hi}")
        elif cmd == "KNOT":
            ops.append(f"KNOT {rng.randrange(LANES)} {rng.randrange(1, 19)}")
    return " ; ".join(ops)


def main():
    rng = random.Random(2026063001)
    rows = []
    for i in range(3400):
        hard = i >= 1450
        program = build_program(rng, hard=hard)
        query_lane = rng.randrange(LANES)
        query_mode = rng.choice(MODES if hard else MODES[:3])
        warp_family = rng.choice(FAMILIES)
        shuttle_phase = rng.choice(PHASES)
        humidity_band = rng.choice(HUMIDITY)
        state = run(program)
        answer = signature(state, query_lane, query_mode, warp_family, shuttle_phase, humidity_band)
        rows.append({
            "case_id": f"jlt_{i:06d}",
            "program_text": program,
            "query_lane": query_lane,
            "query_mode": query_mode,
            "warp_family": warp_family,
            "shuttle_phase": shuttle_phase,
            "humidity_band": humidity_band,
            "operation_count": program.count(" ; ") + 1,
            "difficulty_tier": "hard" if hard else ("medium" if program.count(" ; ") + 1 >= 54 else "easy"),
            "dominant_operation": max(OPS[1:], key=lambda op: program.count(op)),
            "answer_signature": answer,
        })
    out = Path("raw") / "data.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(out, index=False)
    print(f"wrote {out} with {len(rows)} rows")


if __name__ == "__main__":
    main()
