# Jacquard Loom Tension Signature Dataset

## Overview

This synthetic dataset contains deterministic jacquard loom-control programs generated locally by `generate_raw.py` with a fixed random seed. Each row represents one proof-strip inspection case. The program mutates a 16-lane loom state, and the target is a five-character base-36 signature derived from the final state plus public query context.

The dataset is intended for a from-scratch benchmark. Participants should implement the loom virtual machine, execute each program, and apply the query-specific signature formula. The public train set is small, and the public test set focuses on long hard programs with `neighbor` and `global` query modes.

## File Structure

The uploaded raw dataset zip contains exactly these files:

| File | Description |
|---|---|
| `data.csv` | Raw generated cases with programs, query context, grouping metadata, and the target `answer_signature`. |
| `generate_raw.py` | Deterministic Python generator used to create `data.csv`. |

The prepare script creates these challenge files:

| Prepared File | Description |
|---|---|
| `train.csv` | Public labeled training rows with `answer_signature`. |
| `test.csv` | Public held-out rows without `answer_signature`. |
| `sample_submission.csv` | Example submission with `case_id` and random valid signatures. |
| `private/answers.csv` | Private test signatures and hidden robustness groups used by the grader. |

## Raw Columns

| Column | Type | Description |
|---|---|---|
| `case_id` | string | Raw case identifier; remapped by `prepare.py` before public release. |
| `program_text` | string | Semicolon-separated loom-control program. |
| `query_lane` | int | Zero-based lane index used by the signature formula. |
| `query_mode` | categorical | Formula branch: `edge`, `center`, `neighbor`, or `global`. |
| `warp_family` | categorical | Warp material context: `linen`, `cotton`, `hemp`, or `silk`. |
| `shuttle_phase` | categorical | Loom phase: `draft`, `sley`, `beat`, `takeup`, or `lease`. |
| `humidity_band` | categorical | Humidity context: `dry`, `nominal`, `damp`, or `saturated`. |
| `operation_count` | int | Number of operations in `program_text`. |
| `difficulty_tier` | categorical | Difficulty label: `easy`, `medium`, or `hard`. |
| `dominant_operation` | categorical | Most frequent non-LOAD operation family in the row. |
| `answer_signature` | string | Correct five-character base-36 signature. |

## Public Prepared Columns

| Column | Type | Train | Test | Description |
|---|---|---|---|---|
| `case_id` | string | yes | yes | Opaque remapped case identifier. |
| `program_text` | string | yes | yes | Program to execute from left to right. |
| `query_lane` | int | yes | yes | Zero-based queried lane. |
| `query_mode` | categorical | yes | yes | Signature formula branch. |
| `warp_family` | categorical | yes | yes | Public warp material context. |
| `shuttle_phase` | categorical | yes | yes | Public loom phase context. |
| `humidity_band` | categorical | yes | yes | Public humidity context. |
| `operation_count` | int | yes | yes | Program length. |
| `difficulty_tier` | categorical | yes | yes | Easy, medium, or hard. |
| `dominant_operation` | categorical | yes | yes | Most common operation family. |
| `answer_signature` | string | yes | no | Five-character target signature. |

## Data Characteristics

- 3,400 raw generated programs.
- The prepared train split contains 420 labeled rows.
- The prepared test split contains 607 long hard programs with `neighbor` and `global` query modes.
- Each program starts by loading all 16 lanes and then applies 24-72 additional operations, yielding 40-88 total operations per row.
- Operations include `LOAD`, `PULL`, `BLEED`, `TWIST`, `DYE`, `SWAP`, `CROSS`, `SPLICE`, `MIRROR`, `SHIFT`, `CLAMP`, and `KNOT`.
- The target is not a class label. It is a five-character base-36 signature computed from the final VM state.
- Hidden scoring groups test robustness by difficulty, query mode, material family, loom phase, humidity band, dominant operation, and operation-count band.

## License and Source

The data is generated locally from the included script and released as CC0 1.0 Public Domain. No external source data is used.
