# Part A pipeline improvement log (development papers only)

Started 2026-12-02. Each entry names the files added, the change, the reason (a concrete dev error case),
and dev scores before and after.

**How to read the scores.** They come from `score_pagewise_dev.py`, which uses part_a's core-field matcher: name, role, operator, unit-normalised value, condition patterns and evidence page, with no duplicate credit. They are measured against **14 DRAFT reference facts on 2 dev papers** (OTA 9, LDO 5). Every change below was designed after looking at these dev outputs, so gains may be overfit. **None of this is evidence about held-out performance.** The held-out papers are not touched until the gold files are reviewed and the protocol is frozen. Neither `part_a.py` nor any existing result is modified.

## Baseline 0: `pagewise_development_v1` (existing outputs, re-scored)
- Files: `score_pagewise_dev.py` (new scorer). Output: `results/pagewise_dev_scores/v1_baseline_*.csv`.
- Probe: `part_a_grounded_probe.py` (unchanged). These are the outputs from the Dec 2 JupyterLab session.

| method | TP | FP | FN | pooled F1 | mean per-paper F1 | failed pages | candidates | with guard warnings |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| plain | 1 | 3 | 13 | 0.111 | 0.077 | 1 | 11 | 9 |
| structured | 4 | 2 | 10 | 0.400 | 0.267 | 2 | 13 | 5 |

Error cases that drive the changes below:
1. **Parse failures.** 3 LDO pages returned a literal `{}` (plain p7, structured p3 and p6).
2. **Under-extraction.** Many pages return an empty list. On LDO page 1, the abstract says "implemented in 0.25-μm BCD technology", yet the model returned `[]`. LDO scored 0 TP for both methods.
3. **Qualifiers in names.** `psrr_low_frequency`, `psrr_dc`, `psrr_high_freq` and `overshoot_time` fall outside the scored names, so they can't match `psrr` with a DC condition.
4. **Restated duplicates.** OTA structured has 1.65 µW (U+00B5) next to 1.65 μW (U+03BC), and 192 kHz next to 0.192 MHz. A bare "2.8%" spread ended up in `conditions`, which created an FP.
5. **Comparison-table contamination.** OTA plain took 0.5 mm², 0.45 μW and 0.006 MHz from other works' columns.
6. **Reference numbers read as values.** LDO plain reported a "12 s" overshoot time, taken from "equation (12)".
7. **Capability labelled as a requirement.** LDO structured labelled the 5–48 V input as a `design_requirement`.

## v1 reproduction check: `pagewise_dev_condaenv_check`
- Files: `run_pagewise_split.py` (new runner), `slurm/02_pagewise_dev_repro.sbatch`.
- Purpose: check that the new conda env and runner reproduce v1. Same probe and settings, fresh generation. Unlike v1, OTA page 3 is regenerated, not reused.
- Result (job 12334455, 5 min 24 s, A100-80GB, conda env `/projects/eecs/ack_ml/envs/rocktnet-parta`): **all 26 raw responses are byte-identical to v1**, and so are the scores. The new env and runner reproduce the JupyterLab results exactly. The smoke job (12334346) loaded the model offline in 364 s, with 15.5 GiB peak GPU memory; 16 GB of system RAM was enough.

## v2: prompt and output-format revision (`part_a_grounded_probe_v2.py`)
- Addresses cases 1, 2, 3, 4 (statistics and restated duplicates), 5, 6 and 7, in the prompt only. The mechanical checks are v1's, reused unchanged.
- What changes:
  - The model must return `{"claims": [...]}`. A literal `{}` still counts as a failure, with no silent repair.
  - Abstract, title and conclusion statements count.
  - A fixed, cross-family name vocabulary, with qualifiers moved into `conditions`.
  - A separate `statistics` key. The fact schema has no such field, so it is kept in `all_claims_with_checks.json` only.
  - One claim per quantity per page.
  - Equation, figure and citation numbers are excluded.
  - `design_requirement` only for stated targets.
- Disclosure: the name vocabulary is general analog vocabulary, but it does include every name in the dev scope lists, and it was written after seeing dev errors. The fictional example uses invented numbers, not values from the dev papers.
- Run: job 12334456 (11 min 43 s, including about 6 min to load the model). Output: `results/pagewise_dev_v2/`.

## v3: extra mechanical post-checks (`part_a_grounded_probe_v3.py`)
- These follow your report's "Next work" items 1–2. Claims are rejected for:
  - a reference number read as a quantity (for example "(12)" after "equation");
  - a text quote that doesn't show the value next to a unit of the claimed dimension;
  - a Docling table value that isn't in the "This work" column of the quoted row, or a table with no such column;
  - a plain-text quote that looks like a numeric comparison-table row.
- A capability labelled as a requirement gets a review flag but is kept.
- Rejected claims stay in `all_claims_with_checks.json` with their reasons. No value, unit or role is edited.
- CPU only: saved raw responses are re-checked (`--reprocess-from`), with no new generation. Job 12334517, 1 min 10 s.
- `v1raw_v3checks` applies the v3 checks to the **v1** raw responses, which isolates the checks from the prompt change. That folder's `config.json` records the probe's prompt hash, which is v2's. The responses themselves are v1's, as `reprocess_from` shows.
- Hand check on the v1 retained candidates: v3 rejects all 8 plain-text OTA comparison-table values and the "12 s" equation reference, the 9 errors the original report found by hand. It keeps all 10 structured OTA candidates (the table values check out in the This-work column) and flags the 5–48 V "requirement". **These checks were written after seeing those cases.**

## v4: conservative duplicate merge (`merge_pagewise_candidates.py`)
- Merges candidates with the same canonical name, role, operator and unit-normalised value (relative tolerance 1e-6), where conditions are equal or one side is empty. Evidence is unioned and every merge is logged to `merge_log.json`.
- Applied to `pagewise_dev_v3` → `pagewise_dev_v4`: **0 merges**. The v2 prompt had already stopped the restated duplicates. Run against v1 outputs instead, it would merge pairs such as 1.65 µW / 1.65 μW. That run isn't done yet.

## Results so far (dev, 14 draft facts)

| version | method | TP | FP | FN | pooled F1 | mean per-paper F1 | failed pages | candidates |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| v1 baseline | plain | 1 | 3 | 13 | 0.111 | 0.077 | 1 | 11 |
| v1 baseline | structured | 4 | 2 | 10 | **0.400** | 0.267 | 2 | 13 |
| v1 repro (new env) | plain / structured | identical to v1 | | | | | | |
| v1 raw + v3 checks | plain | 1 | 0 | 13 | **0.133** | 0.100 | 1 | 2 |
| v1 raw + v3 checks | structured | 4 | 2 | 10 | **0.400** | 0.267 | 2 | 13 |
| v2 | plain | 0 | 5 | 14 | 0.000 | 0.000 | 1 | 10 |
| v2 | structured | 4 | 4 | 10 | 0.364 | **0.343** | 1 | 15 |
| v3 (v2 raw + v3 checks) | plain | 0 | 2 | 14 | 0.000 | 0.000 | 1 | 2 |
| v3 | structured | 4 | 4 | 10 | 0.364 | 0.343 | 1 | 15 |
| v4 (v3 + merge) | both | same as v3 (0 merges) | | | | | | |

**Reading:**
- **v3 checks:** they remove false positives without losing any true positive. On v1 responses, plain FP goes from 3 to 0. Structured is unchanged.
- **v2 prompt:** it's not a net improvement.
  - Structured gained its first LDO hit (process_node 0.25 µm, so mean per-paper F1 rose from 0.267 to 0.343), and failed pages dropped from 3 to 2.
  - But it added role errors:
    - The supply quoted as "tested at 0.6 V" became `test_definition`.
    - load_range_ratio became `reported_result_unspecified` or `design_requirement`.
    - The LDO PSRR became `reported_measurement`, even though the quote says "Cadence Spectre simulations".
    - Structured merged −75 and −30 dB into one wrong range.
  - In plain text, the model tidied its quotes, so they no longer match word for word (OTA page 3 lost every claim to `quote_not_found`), and it rewrote 0.6 V as 600 mV.
  - LDO page 9 still returns a literal `{}` under both methods.
- All differences are 1–3 facts out of 14. That is within the noise of a 2-paper draft set and supports no claim of improvement.

**Current recommendation:** of the versions tried, v1 prompt + v3 checks is the best candidate to freeze. It needs a small probe file, `v3b` (v1 INSTRUCTIONS + v3 checks), because `part_a_grounded_probe_v3` uses v2's prompt. A possible v5 would keep v1's prompt and add only targeted role rules: "tested at" supply → implementation, "simulation" in the quote → reported_simulation, never merge separate values into a range. Every extra round on the same 14 facts adds overfitting risk.

## v3b: v1 prompt + v3 checks (`part_a_grounded_probe_v3b.py`)
- The v1 INSTRUCTIONS, parser and seven-key claim format are unchanged, and v1's checks run as before. After them come v3's `extra_flags` and its rejection set, imported from v3 unchanged.
- Why: on dev, the v3 checks removed false positives without losing any true positive, while the v2 prompt was not a net improvement (see the v3 entry).
- Run: job 12346987, a fresh GPU generation (10 min 22 s), output in `results/pagewise_dev_v3b/`, using `slurm/05_pagewise_dev_v3b.sbatch`.
- Determinism check: **all 26 raw responses are byte-identical to `pagewise_development_v1`**, and all 4 `numeric_candidates.json` files are byte-identical to `pagewise_dev_v1raw_v3checks`.

| method | TP | FP | FN | precision | recall | pooled F1 | mean per-paper F1 | failed pages | candidates |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| plain (v1 → v3b) | 1 → 1 | 3 → 0 | 13 → 13 | 0.25 → 1.00 | 0.071 | 0.111 → **0.133** | 0.077 → 0.100 | 1 | 11 → 2 |
| structured (v1 → v3b) | 4 → 4 | 2 → 2 | 10 → 10 | 0.667 | 0.286 | 0.400 → 0.400 | 0.267 | 2 | 13 → 13 |

- **What changed:** v3b only removes plain-text false positives. Recall is unchanged: LDO is still 0/5 for both methods, and 3 pages still fail with a literal `{}`. The 2 structured FPs are restated duplicates (1.65 μW from the table, 0.192 MHz with "1.1%" as its conditions). The v3 checks deliberately keep those, because the values really are in the This-work column.
- **Status:** v3b is the current candidate for `freeze_pagewise.py --probe part_a_grounded_probe_v3b`. The 14-fact draft-dev caveat at the top of this log applies.

---
## 2026-12-03 — Part A v2 pipeline (design-task format), e1 baseline and e2 changes (dev only)

**What:** new `parta/` package (prepare_v2 with section/figure labels; Stage N = pagewise v3b numeric probe;
Stage D = descriptive fields with quote anchoring; Stage C = deterministic assembly into the course-brief
design-task format with objectives / constraints / test conditions / reported results / missing information;
JSON-schema validation; Markdown brief). Gold v2 drafted by the assistant from PDF text only for all 24
manifest_v2 papers (`data/gold_v2/`, status `draft_assistant_pending_user_review`). Evaluator `parta/evaluate_v2.py`,
freeze `parta/freeze_v2.py`.

**e1 (job 12354751, 7B, 2 original dev papers, Stage D v1):** Stage N raw responses byte-identical to
`results/pagewise_dev_v3b` on all 26 pages (reproduction check passed). All 4 design tasks schema-valid.
Provisional scores vs DRAFT gold v2 (`results/v2_eval/v2_dev_e1_7b__draftgold/`):

| method | numeric P/R/F1 | circuit family | missing-info acc. | lenient value recall | mech. unsupported |
|---|---|---|---|---|---|
| plain | 1.00 / 0.02 / 0.05 | 1/2 | 0.23 | 0.05 | 0.89 |
| structured | 0.67 / 0.14 / 0.23 | 2/2 | 0.62 | 0.21 | 0.51 |
| original RoCktNet key_specs | – | – | – | 0.14 | – |

Text fields (function, topology, test conditions, design variables, objectives): 0 automatic matches.

**Diagnosis:** (1) plain Stage D rejected verbatim quotes because PyMuPDF text keeps line-break hyphenation;
(2) plain Stage D context cut every page at 1500 chars; (3) the model returns about one item per field, so list
fields have almost no recall; (4) the all-keywords text rule rejected partially correct answers; (5) LDO
checklist used `input_voltage`, which part_a canonicalises to `supply_voltage`, so it was always "missing";
(6) numeric recall is limited by the 7B returning `[]` on many pages (known from v3b).

**e2 changes:** `parta/probe_descriptive_v2.py` (alphanumeric-only anchoring after de-hyphenation, min 20
chars; plain context 6000 chars/page; prompt asks for every test condition / design variable as separate
items); `run.py --d-probe v2`; assemble canonicalises checklist names; evaluator keyword rule = at least half the
keywords (declared in the evaluator docstring, which is hashed into the freeze). Stage N unchanged.
Runs: e2 7B (job 12355195) and e2 32B ablation (job 12355196, 80 GB A100 via `--constraint=a100@80g`) on the
4 manifest_v2 dev papers; original RoCktNet on all 24 papers (job 12355194, outputs only).

**e2 results (4 dev papers, 81 draft-gold quantities; provisional, DRAFT gold):**

| run | numeric P/R/F1 | circuit fam. | function | topology | test cond. F1 | design var. F1 | objectives P/R | missing-info acc. | lenient value recall |
|---|---|---|---|---|---|---|---|---|---|
| 7B plain | 0.50/0.02/0.05 | 0/4 | 0 | 0 | 0 | 0 | 0/0 | 0.22 | 0.07 |
| 7B structured | 0.53/0.10/0.17 | 3/4 | 0.86 | 0.29 | 0.21 | 0.36 | 0/0 (5 FP) | 0.51 | 0.23 |
| 32B plain | 0.54/0.09/0.15 | 1/4 | 0.67 | 0 | 0 | 0 | 0.07/0.20 | 0.33 | 0.33 |
| 32B structured | 0.44/0.14/0.21 | 4/4 | 1.00 | 0.57 | 0.28 | 0.48 | 0.10/0.60 (28 FP) | 0.61 | **0.57** |
| original RoCktNet key_specs | – | – | – | – | – | – | – | – | 0.15 |

Diagnosis of e2: (a) plain Stage D still 0 on most text fields — PyMuPDF layout text interleaves the two PDF
columns line by line, so a verbatim sentence is never contiguous in the plain evidence; (b) 32B numeric misses:
57 gold quantities have no prediction under the gold name, but 27 of those values ARE predicted under free-form
names (`power_supply_rejection_ratio`, `forward_gain`, return loss in +dB ...); (c) 32B objectives FP: design
procedure values (chosen W/L, bias, capacitor values) labelled design_requirement.

---
## 2026-12-03 — e3: Stage D v3 word-order anchoring (dev only)

**Change:** `parta/probe_descriptive_v3.py` — if the contiguous anchor fails, a quote of >= 6 words may be anchored
by an order-preserving word match inside a window of 2n+10 words in one source. Such items get flag
`anchored_word_order` and status `ambiguous`, never `supported`. Prompt, context and Stage N unchanged.
**Why:** fixes diagnosis (a) without loosening the structured path. Tests added (interleaved-column case).
**Runs:** e3 7B job 12356849 (12 min), e3 32B job 12356850 (46 min). Stage N responses identical to e2.

| run | circuit fam. e2→e3 | function | topology | test cond. F1 | design var. F1 | missing-info acc. |
|---|---|---|---|---|---|---|
| 7B plain | 0→3/4 | 0→0.29 | 0→0.33 | 0→0.12 | 0→0.18 | 0.22→0.31 |
| 32B plain | 1/4→3/4 | 0.67→0.67 | 0→0.33 | 0→0.10 | 0→0.24 | 0.33→0.47 |
| structured (7B and 32B) | unchanged | unchanged | unchanged | unchanged | unchanged | unchanged |

Numeric and lenient value recall unchanged (Stage N untouched). Plain-text mechanical unsupported rate drops
(7B 0.90→0.69, 32B 0.77→0.66). Structured still clearly ahead of plain, which is the proposal's hypothesis.

---
## 2026-12-03 — Stage C v2: deterministic normalisation (dev only, no model rerun)

**Change:** `parta/normalize.py`, applied in `assemble.assemble(..., stage_c='v2')` before merging:
(1) generic, per-quantity-type regex rules map free-form names to canonical names (psrr, gain, p1db,
power_added_efficiency, settling_time ...); a unit guard skips a rename if the unit does not fit (e.g. a PSRR
pole in MHz stays as is); the model's name is kept as `source_name`; (2) positive return loss in dB becomes
s11/s22 with the value negated and the operator mirrored (status `ambiguous`); (3) a `design_requirement` whose quote
contains no requirement wording is reassigned to `implementation` (status `ambiguous`). Every change is listed in
the item's `normalization` field. Schema v2 gains optional `source_name`, `normalization`, `provenance.stage_c`,
`provenance.reassembled_from`. `parta/reassemble.py` re-runs Stage C on saved model outputs (CPU, no model);
`run.py --stage-c v2` for future end-to-end runs. Tests: `tests/test_normalize.py` (17/17 pass).
Pre-change copies: `results/archive/code_pre_stagec_v2/`.
**Why:** e2 diagnosis (b) and (c): 27 of 57 missed 32B quantities were present under free-form names;
28 objective FPs were design-procedure values.
**Run:** job 12358097 (short partition) -> `results/v2_dev_{e3_7b,e3_32b,e2_32b}_c2/`, all schema-valid.

| run (structured) | numeric P/R/F1 | role-lenient F1 | objectives TP/FP | missing-info acc. | lenient value recall |
|---|---|---|---|---|---|
| 7B e3 → c2 | 0.53/0.10/0.17 → 0.58/0.14/**0.22** | 0.19 → 0.24 | 0/5 → 0/5 | 0.51 → 0.57 | 0.23 → 0.23 |
| 32B e3 → c2 | 0.44/0.14/0.21 → 0.47/0.30/**0.36** | 0.23 → 0.42 | 3/28 → 2/15 | 0.61 → **0.82** | 0.57 → **0.60** |
| original RoCktNet key_specs | – | – | – | – | 0.15 |

Plain: 7B numeric F1 0.05 → 0.07; 32B numeric F1 0.15 → 0.25, missing-info 0.47 → 0.59.
e2_32b_c2 gives the same numbers as e3_32b_c2 (Stage N is identical; Stage D only differs on plain).

**Caveats:** the objectives TP that was "lost" on 32B was a spurious match: the evaluator's keyword test
is substring-based, so the gold keyword "50" (ohm) matched "350 GHz" in a transistor-fT prediction. Before the
freeze, the evaluator should match keywords on word or number boundaries. That change will be logged and will
rescore all dev runs. The requirement-wording rule turned one LNA objective (an 8 dB return-loss spec quoted
without requirement words) into a constraint, so its design_objectives check reads `false_missing`.

---
## 2026-12-03 — Evaluator: boundary-aware keyword matching (dev only, before the freeze)

**Change:** `parta/evaluate_v2.py` `kw_in`: a gold keyword must start at a word or number boundary, and a keyword
ending in a digit may not run into more digits ("50" no longer matches "350"; "0.3" no longer matches "0.32").
Keywords without trailing digits can still be stems. The rule is declared in the evaluator docstring, which is hashed
into the freeze. Test `test_keyword_boundaries` added (18/18 pass). Pre-change copy:
`results/archive/code_pre_stagec_v2/evaluate_v2.py`.
**Why:** the Stage C v2 analysis found a spurious objective match from substring matching.
**Rescore:** job 12358212, all v2 dev runs -> `results/v2_eval/*__draftgold_kwb_12358212/`; earlier folders kept.
Only one family changes, 32B structured objectives (TP/FP/FN):

| run | before | after |
|---|---|---|
| e2_32b, e3_32b | 3/28/2 | 1/30/4 |
| e3_32b_c2 | 2/15/3 | 1/16/4 |

Both dropped matches were substring artefacts (a transistor fT of 350 GHz vs "50 ohm"; an 8 dB return-loss band
of 0.32–1.5 GHz vs the 0.3–1.5 GHz operating-band objective). The review sheet can still accept the second.
All other families and runs are unchanged. (e1 also differs on design_variables, but only because its earlier
evaluation predates the majority rule.) From now on, the `kwb` folders are the reference dev scores.

---
## 2026-12-04 — v3 corpus (IEEE JSSC / TCAS-I papers) and v3 circuit families

**Corpus (user decision 2026-12-03/04):** `data/manifest_v3.json` (built by `parta/build_manifest_v3.py`,
job 20) = 15 arXiv papers kept from manifest_v2 (entries unchanged) + 23 IEEE papers copied to
`data/papers_v3/` (JSSC / TCAS-I, one TVLSI). Split fixed at selection, before any pipeline output on the IEEE
papers: dev 11 (4 arXiv + 7 IEEE), test 27 (11 arXiv + 16 IEEE). The test IEEE papers include the 3 course-brief
examples and papers by Profs. Onabajo (2), Shrivastava (1), Zhang (1) and Nagulu (1); Shrivastava's boost
converter, Zhang's ring oscillator and Nagulu's 2019 circulator are dev. 9 arXiv papers dropped (listed with
reasons in the manifest: self-contradictory, design-space/ML-tuning studies, thin specs, incomplete text).
Not used: ldo_tcsi2024_3384764 (the DOI resolved to an NFC tag IC, not an LDO), a body-sensor SoC and a
full-duplex receiver (whole systems), a 2017 theory-heavy circulator and a 2007 method paper.
IEEE PDFs are copyrighted: not to be committed to the repo (manifest keeps DOI/URL and SHA-256).

**Evidence:** `prepare_v2 --max-pages 16` (new option; default 12 unchanged). IEEE papers run 9-17 pages and
put results/comparison tables near the end; all v3 arXiv papers are <= 12 pages, so their packs are unchanged.

**Families (parta/names.py):** + amplifier (chopper / instrumentation / biopotential), oscillator, circulator,
dc_dc, each with a generic datasheet checklist (written from standard specs, not from gold); detection
patterns ordered so 'low-noise amplifier' stays lna and 'operational transconductance amplifier' stays ota.
Aliases: oscillation/output frequency -> operating_frequency; peak/conversion efficiency -> efficiency;
input-referred noise -> input_noise; input offset -> offset_voltage. Schema family enum extended accordingly.
**Stage C v2 rules (parta/normalize.py):** + efficiency, insertion_loss, isolation, switching_frequency,
cold_start_voltage, offset_voltage, oscillation/clock frequency, each with a unit guard.
**Evaluator:** circuit_family treats ota / op_amp / amplifier as one family (declared in the docstring).
Tests: `test_v3_names_and_families` (19/19 pass). Pre-change copies: `results/archive/code_pre_v3/`.

**Gold v3:** `data/gold_v3/` = gold_v2 files of the 15 kept arXiv papers (unchanged) + 23 new IEEE drafts written
by the assistant from the PDFs (text and page images; IEEE PDFs drop math-typeset numbers from the text layer),
never from pipeline output; status `draft_assistant_pending_user_review`. Drafting spec: gold format of v2 plus
the v3 family checklists. Checker: `check_gold_v3.py`.

---
## 2026-12-04 — Evidence v3: table-image OCR + Stage N probe v3c (dev only)

**Finding (IEEE dev papers, before any model run):** the comparison / performance tables of the IEEE papers are
embedded images. Docling returns the caption with EMPTY cells (ota_tcsi2023, lna_tcsi2024) or classifies the
table as a picture (ldo_jssc2023 Table I). The table crop is saved but never given an image_path, so Stage N
neither sees nor can quote the "This work" column, which holds most headline numbers. The original RoCktNet
reads only the PDF text layer and cannot see these numbers either. The course brief asks for information
"across text, tables, and figures".
**Change:** `parta/prepare_v3.py`: EasyOCR (English, CPU, already in the env; weights downloaded once by job 24)
reads each table crop; boxes are grouped into rows (cells joined by " | ", x positions kept) and added as a NEW
`table_ocr` source with caption, section, table label and the crop as image (so Stage N also sees the table).
Plain-text control unchanged. `parta/probe_numeric_v3c.py`: v3b + (1) OCR-row anchoring: a quote not found in the
page text is replaced by the unique OCR row containing all its values as literal numbers and sharing a word with
it (model quote kept in the audit, fact anchor='ocr_row'); (2) a This-work column check on OCR rows (nearest
header cell by x); comparison tables without a This-work header are rejected as in v3. Prompt unchanged.
`run.py --evidence v3 --n-probe v3c` (defaults unchanged); `reassemble.py` reads the run's evidence folder.
Tests: `tests/test_probe_v3c.py` (22/22 pass). Runs: e4 (v2 evidence, v3b) and e5 (v3 evidence, v3c) on the 11
dev papers, 7B and 32B; everything else identical (Stage D v3, Stage C v2).

**Evidence v3b (2026-12-04, before any e5 model run).** First prepare_v3 job failed: EasyOCR box coordinates are
numpy ints (not JSON-serialisable) -> cast to float; a crop that fails OCR is now skipped with a log line instead
of stopping the job. Inspection of the dev OCR text (ota_tcsi2023 Tables III-V) showed decimal points read as commas
("70,3", "0,5", "0,096"), which would make the value non-literal in the OCR row and get good table values rejected.
`fix_decimal_comma`: a comma followed by 1-2 digits, or after a lone leading 0, becomes a point; thousands separators
("1,000", "10,000") are untouched (test `test_ocr_decimal_comma`). Output goes to a NEW folder `data/prepared_v3b`
(`run.py --evidence v3b`); `data/prepared_v3` (first run, no fix) is kept and not used. e5 now uses evidence v3b.
Remaining OCR noise (dropped cells, "05" for 0.5, garbled units) is left to the model, which also sees the table image;
the grounding check rejects any value not printed literally in the row.

---
## 2026-12-04 — Stage N probe v3d: typography-tolerant quote anchoring (dev only)

**Finding (dev e4 7B, scored against draft gold_v3):** on the 7 IEEE dev papers 86 of 232 numeric claims were
rejected as quote_not_found although the sentence was copied faithfully: the model tidies IEEE text-layer
artefacts (C ◦ -> °C, mm 2 -> mm^2, I LOAD -> I_LOAD, 308 Wduring -> 308 W during).
**Change:** `parta/probe_numeric_v3d.py` = v3c + if a quote is not found verbatim, its letters-and-digits skeleton is
searched on the page; a unique match (>= 16 chars, >= 1 letter) REPLACES the quote with the exact source span
(model quote kept as model_quote, anchor=text_span); all v1 checks then run on the real source text, so a value
the text layer garbled (-2 07 for -2.07) is still rejected. Re-anchored facts may pass the v3 value/unit adjacency
test on the model quote (same letters and digits, only symbols/spacing differ). Prompt unchanged.
`parta/recheck.py`: re-runs only the deterministic checks on SAVED responses of a run with the same prompt and
evidence (copies raw_response.txt only, writes REUSED_FROM.json, Runner.q raises if inference would be needed).
Tests: `tests/test_probe_v3d.py` (28/28 pass in total).
Stage D was checked for the same problem: v2 already anchors on the letters-and-digits skeleton; its 13/67
quote_not_found items are paraphrases, so Stage D is unchanged.

**Dev result, e4 7B -> e4d 7B (same model responses, v2 evidence, draft gold_v3, 11 dev papers):**
| structured | numeric P | R | F1 | role-lenient F1 | lenient value recall | mech. unsupported rate |
|---|---|---|---|---|---|---|
| e4 (v3b)  | 0.473 | 0.129 | 0.203 | 0.219 | 0.249 | 0.589 |
| e4d (v3d) | 0.484 | 0.149 | 0.228 | 0.243 | 0.284 | 0.525 |
Plain: numeric F1 0.072 -> 0.079, lenient value recall 0.080 -> 0.100. Original RoCktNet lenient value recall: 0.214.
Remaining rejections are mostly correct (garbled decimals, captions duplicated between picture and caption,
prior-work values). Main limit is recall: 146 of 201 gold quantities have no prediction under that name.
Kept. (Eval: results/v2_eval/v2_dev_e4d_7b__draftgold_v3_12391072.)

---
## 2026-12-04 — Dev e5 (table OCR) vs e4, and probe v3e (tried, rejected)

Note: `results/v2_eval/v2_dev_e5_7b__draftgold_v3_12391368` is INVALID (a job script error ran the evaluator with the
system Python before the project env was loaded; even the RoCktNet baseline score differed). Kept, not used.
Valid evaluation of e5 7B: tag draftgold_v3_12391419.

**7B, dev, structured, draft gold_v3** (e4d/e5d/e4e/e5e reuse the e4/e5 model responses; parta.recheck):
| run | evidence | Stage N probe | numeric P | R | F1 | lenient value recall | mech. unsupported |
|---|---|---|---|---|---|---|---|
| e4  | v2 | v3b | 0.473 | 0.129 | 0.203 | 0.249 | 0.589 |
| e5  | v3b (table OCR) | v3c | 0.429 | 0.119 | 0.187 | 0.259 | 0.610 |
| e4d | v2 | v3d | 0.484 | 0.149 | 0.228 | 0.284 | 0.525 |
| e5d | v3b (table OCR) | v3d | 0.443 | 0.134 | 0.206 | 0.289 | 0.554 |
| e4e | v2 | v3e | 0.484 | 0.149 | 0.228 | 0.284 | 0.556 |
| e5e | v3b (table OCR) | v3e | 0.443 | 0.134 | 0.206 | 0.289 | 0.628 |
Original RoCktNet lenient value recall on the same papers/gold: 0.214. Plain e4d/e5d: numeric F1 0.079, lenient 0.100.
* Quote anchoring (v3d) helps with and without OCR (+0.02 F1, +0.03 lenient recall).
* Table OCR with 7B is about neutral: lenient recall +0.005, F1 -0.02. It added correct table facts read from the
  "This work" column (ota_tcsi2023 settling times, slew rate); the other differences are run-to-run variation of
  the models output once the page context changes. The 32B comparison decides whether OCR stays.
* v3e (salvaging parser, `parta/probe_numeric_v3e.py`): recovered 96 claims from truncated / malformed responses,
  none survived the checks (truncated outputs are runaway enumerations of table cells); scores unchanged ->
  NOT adopted. v3d stays.

---
## 2026-12-04 — Name aliases (parta/names.py), Stage C re-run on e4d/e5d (dev)

**Finding:** in the e4d brief of ldo_jssc2023, 'load_transient_response_undershoot' (28/35 mV extracted) did not map to
the checklist name 'undershoot', so the brief listed undershoot as missing although it was extracted. A scan of the
134 predicted names outside the checklist vocabulary (dev runs e4d/e5d 7B, e3 32B) found a few plain synonyms.
**Change:** EXTRA_ALIASES += total_power / total_power_consumption / pdc / pd_dc / dc_power(_consumption) ->
power_consumption; v_dd / vdd -> supply_voltage; v_os / vos / offset_voltage_input_referred -> offset_voltage;
three_db_bandwidth / 3db_bandwidth -> bandwidth; figure_of_merit -> fom; cold_start_minimum_voltage /
minimum_cold_start_voltage -> cold_start_voltage; load_transient(_response)_overshoot/undershoot -> overshoot /
undershoot. Signed (positive/negative slew rate) and family-dependent names (reference_voltage) left alone.
Pre-change copy: results/archive/code_pre_aliases_v3/names.py. Applied by `parta.reassemble` (Stage C only).
**Dev (7B structured, draft gold_v3):** e4d -> e4d_c2: numeric P 0.484 -> 0.456, R 0.149 -> 0.154, F1 0.228 -> 0.230,
missing-info F1 0.670 -> 0.677; e5d -> e5d_c2: F1 0.206 -> 0.207, missing-info unchanged. Precision falls because
predictions that used to sit outside the scored vocabulary (e.g. total_power) are now scored. Kept: the briefs no
longer report extracted quantities as missing. Eval tag draftgold_v3_12391564.

---
## 2026-12-04 — Stage N probe v4: completeness + preferred names in the prompt (dev e6, 7B)

**Finding (e4d_c2 7B structured, draft gold_v3):** of the 144 gold quantities whose value was never emitted under
any name, 115 are printed literally in the text of their page (IEEE 65, arXiv 50), 7 only in table OCR, 22
neither. The model under-extracts; the v1 prompt says "There is no required list length" and suggests no names.
**Change:** `parta/probe_numeric_v4.py`: v1 prompt with exactly two edits (test `test_v4_prompt_edits_only`
checks that removing them gives the v1 prompt back): (1) report EVERY numerical specification of the proposed
circuit printed on the page, one claim per value, never other works / reference, figure, equation numbers / years;
(2) a list of preferred standard names (the family checklist names plus common specs). Checks = v3d.
`run.py --n-probe v4`. Run e6 = e5d setup (evidence v3b, Stage D v3, Stage C v2) with probe v4; 7B first.
**Dev result e6 7B (probe v4) vs e5d 7B (probe v3d), same evidence v3b, structured, draft gold_v3:**
numeric P 0.443 -> 0.323, R 0.134 -> 0.100, F1 0.206 -> 0.152; role-lenient F1 0.229 -> 0.205; lenient value recall
0.289 -> 0.274; mech. unsupported 0.554 -> 0.620. Plain: F1 0.079 -> 0.079, lenient 0.100 -> 0.114.
The completeness instruction produced more claims, but mostly rejected or wrong ones (other columns, conditions,
derived values); recall did not rise. NOT adopted; Stage N stays v3d. (Eval: draftgold_v3_12392456.)

---
## 2026-12-04 — 32B dev runs: OOM kills on node d1028, rerun with the same responses

e4 32B (12389604) and e5 32B (12390432) were both killed with signal 9 on node d1028 (cgroup memory; earlier 32B
jobs on d1029 reached 50-65 GB RSS with the same 16G request and completed). Fix without changing the job header:
`#SBATCH --exclude=d1028`. Their folders cannot be resumed (run.py changed since, so the config hash differs);
the finished pages' raw_response.txt files were copied into the new folders v2_dev_e4d_32b (3) and
v2_dev_e5d_32b (141) (REUSED_FROM.json); with greedy decoding and the same prompt and evidence these are the
responses the new job would produce, and run.py re-checks them with the current probe (v3d). Jobs
38_v3_dev_e4d_32b / 39_v3_dev_e5d_32b; final dev scoring: 40_eval_final_dev (one tag for all candidates).

**2026-12-04 05:06 — 32B reruns 12393449 / 12393451 cancelled externally** (not by me; sacct gives no reason) on d1029
after 64 min stuck loading checkpoint shards (8-9 min per shard, against 1-13 min for the whole load in earlier jobs).
The dependent eval 12393479 (tag final_draftgold_v3_12393479) therefore ran on INCOMPLETE 32B folders; it is kept,
but not used. Resubmitted the unchanged scripts (they resume from the 141 / 3 raw responses): 12394359 (e5d),
12394360 (e4d), and eval 12394361 (afterany both).

---
## 2026-12-04 — Final dev comparison and the chosen pipeline (eval tag final_draftgold_v3_12394361)

32B reruns 12394359 (e5d) and 12394360 (e4d) completed. All four candidates scored in one eval job against the
DRAFT dev gold v3 (11 papers; not yet reviewed, so the numbers are provisional). Structured method:

| run | evidence | numeric P / R / F1 | role-lenient F1 | lenient value recall | mech. unsupported |
|---|---|---|---|---|---|
| e4d 7B (c2) | v2 | 0.456 / 0.154 / 0.230 | 0.245 | 0.284 | 0.525 |
| e5d 7B (c2) | v3b (+table OCR) | 0.400 / 0.139 / 0.207 | 0.236 | 0.289 | 0.554 |
| e4d 32B | v2 | 0.368 / 0.318 / **0.341** | **0.421** | **0.637** | **0.353** |
| e5d 32B | v3b (+table OCR) | 0.369 / 0.294 / 0.327 | 0.410 | 0.622 | 0.389 |

Original RoCktNet key_specs lenient value recall on the same gold: 0.214. Plain-text 32B: numeric F1 0.202,
lenient 0.438 (identical for e4d and e5d, since table OCR only enters the structured packs). 32B structured descriptive
fields: circuit family F1 1.00, function 0.95, topology 0.76, missing-info 0.89.

**Decision:** table OCR (evidence v3b) does not help on either model (32B: F1 -0.014, recall -0.015, more unsupported
claims; 7B: F1 -0.023, recall +0.005). It adds EasyOCR as a dependency and a second evidence path, so it is
dropped. **Final pipeline = evidence v2 (Docling), Stage N probe v3d, Stage D v3, Stage C v2;** plain vs structured;
7B main, 32B ablation. `parta/freeze_v3.py` FINAL_CONFIG set to evidence v2 and uploaded (it did not exist on the
cluster before). Freeze guard verified (job 41): `freeze_v3 check` refuses (no frozen protocol), 54/54 held-out
evidence packs present, 27/27 held-out gold files present but unreviewed. Held-out scripts
`slurm/50_test_f1_7b.sbatch` and `slurm/51_test_f1_32b.sbatch` written and passed --test-only; NOT submitted
(they wait for the gold review and freeze).

---
## 2026-12-04 — Evaluator fix: typographic minus in RoCktNet key_specs (affects the baseline only)

**Found while preparing the worked example (ldo_2507_20522):** RoCktNet's key_specs contain "−75 dB" (U+2212),
but `evaluate_v2.pool_from_strings` did not map U+2212 to "-" (part_a.py does), so every negative RoCktNet value
was read as positive and never matched. This under-counted the ORIGINAL RoCktNet baseline. Fix: one replace() in
pool_from_strings (backup results/archive/code_pre_minusfix/evaluate_v2.py); regression test tests/test_eval_minus.py
(31 tests pass). Our pipeline's values are numbers, not strings, so our scores do not change.
Re-scored (tag final_draftgold_v3_12401296): original RoCktNet lenient value recall 0.214 -> **0.234** (47/201).
All earlier statements of "0.214" are superseded by 0.234. Our structured runs unchanged: 7B 0.284, 32B 0.637.

---
## 2026-12-06/07 — Held-out gold: assistant verification (NOT a human review), spot-check sample, protocol freeze

**Decision (user, 2026-12-06):** the team cannot review the gold; the AI assistant verifies the 27 held-out gold files,
labels them honestly, and prepares a human spot-check sample; then freeze and run. Dev gold stays a draft.
**Inputs used:** only the held-out PDFs (page text + rendered page images) and the gold files. No pipeline output
existed for held-out papers (never run before the freeze), so none could be seen.
**Pass 1** (`parta/verify_gold_v3.py`, job 43): every quote and value checked against the PDF text layer:
756/857 items auto-confirmed; 69 needed a page-image check, 3 value-not-in-quote, 29 semantic.
**Pass 2:** four parallel assistant reviewers (brief: data/gold_v3_verification/BRIEF.md) checked EVERY item
(quantities, text items, circuit type/function/topology, checklist) against page text and images, writing verdicts
to data/gold_v3_verification/findings/{A,B,C,D}.json; my own rulings on uncertain items and two corrections are in
findings/Z_adjudication.json (sign as printed for two added PSRR values, original in findings_orig/; unit spelling
MOhm -> Mohm; consistent role/checklist conventions). Verdicts (incl. checklist entries): confirmed 1144, fix 22,
add 6, delete 2, uncertain 9 (7 resolved by adjudication, 2 kept as drafted). 33 changes, every one with reason in
data/gold_v3_verification/changes.csv. Notable fixes: ldo_jssc2014_onabajo PSR sign (-40 dB, minus lost in the text
layer) and noise renamed output_noise; ota_1409_0171 inverted scaling factors (1/61, 1/900); dropout 300 mV and
Table-I PSR values added for ldo_2310_18998; keywords not present in the paper replaced.
**Applied** by `parta/apply_gold_verification.py` (job 45) starting from data/gold_v3_preverify/ (untouched copy).
Label: `annotation_status = reviewed_assistant_verification` + a `review` block ("Claude (AI assistant). NOT a human
review."). **Spot-check:** data/gold_v3_spotcheck/spot_check_sheet.csv: 135 random items (seed 7398: 4 quantities +
1 text item per paper) for an unbiased error estimate, plus 39 changed/uncertain items; to be filled by a person.
**Freeze** (job 46): check_gold_v3 (only name-alias notes left), 31 tests pass, `freeze_v3 freeze` with reviewer
"assistant_verification (Claude, AI assistant; not a human review). Human spot-check pending". A first freeze was
superseded within minutes, before any held-out run, to fix the MOhm unit (kept as
data/protocol_v3_frozen.superseded_20261207T0205.json). Final config: evidence v2, Stage N v3d, Stage D v3, Stage C v2.
**Held-out runs submitted:** 12458635 (7B, slurm/50) and 12458636 (32B, slurm/51); scoring: slurm/47_eval_test_f1.

## 2026-12-06 late: held-out run restarts (no change to anything scored or frozen)
- 7B held-out job 12458635 FAILED after 45 min in export_brief_v2._qty (IndexError): a quantity with a one-element
  list value ([-2.5], bgr_jssc2024_3294996 structured). design_task.json and validation.json were already saved; only
  design_brief.md (not scored) failed. export_brief_v2.py and run.py are hashed by the frozen protocol, so they were not
  edited. New entry point parta/run_heldout.py runs parta.run unchanged and replaces only the brief formatter at runtime
  (a list that is not [lo, hi] is printed comma-separated). Restart: slurm/53_test_f1_7b_r2 (job 12461066), resuming
  from saved raw responses.
- 32B held-out job 12458636 was cancelled by me after 35 min with the GPU at 0 %: loading weights from the /projects
  HF cache ran at ~255 s/shard (9/18 shards after 27 min) and triggered an idle-usage warning. Weights are now copied to
  /scratch/$USER/rocktnet_hf_cache in a CPU job (slurm/52_stage_weights_scratch_cpu, job 12461065, verified by file
  list and sizes; /projects cache untouched); slurm/54_test_f1_32b_r2 (job 12461067, afterok) loads from there and fails
  fast if the copy is missing. No 32B held-out output existed, so nothing was lost.

## 2026-12-07: HELD-OUT RESULTS (27 papers, frozen protocol v3, eval tag heldout_v3_12467684)
Gold: data/gold_v3, verified by an AI assistant (Claude), NOT a human review; human spot-check pending
(data/gold_v3_spotcheck/). freeze_v3 check passed ("protocol v3 unchanged since freeze"). Runs: 7B job 12458635 +
restart 12461066, 32B job 12461067 (weights from /scratch copy). All 54 design tasks per model present. Nothing was
tuned after seeing these numbers.

| run | numeric F1 (P/R) | role-lenient F1 | value recall | unsupported rate | circuit | function | topology | missing-info F1 |
|---|---|---|---|---|---|---|---|---|
| RoCktNet key_specs | - | - | 0.251 | - | - | - | - | - |
| 7B plain | 0.083 (0.442/0.046) | 0.098 | 0.146 | 0.705 | 0.727 | 0.390 | 0.222 | 0.508 |
| 7B structured | 0.183 (0.410/0.118) | 0.220 | 0.343 | 0.454 | 0.816 | 0.408 | 0.245 | 0.679 |
| 32B plain | 0.182 (0.375/0.120) | 0.275 | 0.409 | 0.617 | 0.783 | 0.489 | 0.300 | 0.728 |
| 32B structured | 0.288 (0.367/0.238) | 0.388 | 0.643 | 0.351 | 1.000 | 0.667 | 0.800 | 0.861 |

32B structured also: test conditions F1 0.311, design variables 0.520, objectives 0.418.
Held-out matches dev (dev 32B structured value recall 0.637, numeric F1 0.341; 7B 0.284 / 0.230): structured beats plain
for both models on every field family; 32B structured finds 2.6x the values RoCktNet finds (0.643 vs 0.251), 7B
structured 1.4x (0.343). Weakest: 7B recall and test-condition extraction; numeric precision ~0.37-0.44.

## 2026-12-07 evening: finalisation material (no change to the pipeline, gold or scores)
- parta/report_heldout.py (job 12482878): headline/subgroup tables, miss reasons, failure examples and the per-paper
  value-recall figure, read from the frozen evaluation. New: results without the 3 pilot-inspected papers (24 papers):
  32B structured value recall 0.635 vs RoCktNet 0.238, numeric F1 0.262; 7B structured 0.338. 32B structured beats
  RoCktNet value recall on 27/27 papers, 7B structured on 15/27.
- parta/fetch_pdfs_v3.py: download missing arXiv PDFs of manifest_v3 and verify all by SHA-256 (for a fresh clone).
  --check run (job 12482936): 38/38 verified.
- Docs: README_PARTA_V3_DRAFT.md (proposed README section, awaiting approval; README.md unchanged), VERIFICATION_v2.md,
  PARTA_PIPELINE_V3.md updated with held-out results (old copy in results/archive/).
- Slip, no effect: an unquoted shell heredoc while editing PARTA_PIPELINE_V3.md executed backtick text as commands on
  the login node; "python -m parta.gold_review sheet" stopped at its existing-folder guard before writing (data/
  gold_v3_review unchanged, Dec 4 timestamps); the other spans were "command not found". The doc was restored from the
  backup and re-edited locally.

## 2026-12-07: README section appended (approved by the user)
- README.md: the section "Part A final pipeline (v3, December 2026)" from README_PARTA_V3_DRAFT.md appended after the
  unchanged original text (183 lines), plus one line telling users to set --mail-user / --account in the Slurm scripts.
  Old README in results/archive/README.before_v3_section.md. README_PARTA_V3_DRAFT.md is kept as the record of the
  approved draft; PARTA_PIPELINE_V3.md now points to the README section.
- Release copy (local, not pushed): README updated the same way, the draft file left out, and the personal address in
  every Slurm --mail-user line replaced by YOUR_EMAIL@example.edu. Cluster scripts keep the real address so job
  notifications still arrive.

---
## 2026-12-12 — Gold v4 (human-verified) and v4 plan: additive image-table OCR (Stage T)

**Gold v4.** The user manually verified the full reference set against the papers (all 38 files, including values in
image-only tables and figures) and returned it as `gold_json_v4` (Final_Gold_Review_Package.zip). Installed unchanged
as `data/gold_v4/` (38 files, all `annotation_status: human_verified`, review.by "Vikram Verma"); the reviewer's
workbook is `data/gold_v4_review/gold_v4_final.xlsx`. Changes vs frozen gold v3 (`data/gold_v3`, untouched): 18 of
38 papers; quantities +3 / -4 / 8 edited (role 2, unit 1, name 1, notes 6); stated objectives +5; checklists 6
papers; design variables 1 edited. Gold was never written from model output. From now on every score is against gold
v4; v3 scores remain as recorded above (against the AI-verified gold v3).

**Motivation and its caveat.** Image-only tables: in the v3 held-out error analysis (worked example Zhang JSSC
2016) 4 of 6 missed values sit only in an image table. This idea therefore comes from looking at HELD-OUT errors;
the report must say so. All design and tuning below uses the 11 dev papers only; the held-out set is run once
after a new freeze (protocol v4).

**Why a new design.** Evidence v3b (Dec 4) pasted OCR rows into every page's evidence; on dev it was neutral/negative
(32B F1 -0.014, recall -0.015), partly because the changed context perturbed the model's other answers. v4 is
ADDITIVE: the frozen v3 Stage N/D outputs are reused byte-for-byte and only separately checked table facts can be
added; a run with Stage T off must reproduce the base scores exactly (sanity check, exp t0).
* `parta/table_ocr_v4.py` (CPU): EasyOCR on Docling tables and table-like pictures (caption TABLE / comparison /
  performance summary / summary of / specification); OCR digit repair (17.SmW -> 17.5mW, 18Onm -> 180nm, O.1V);
  column = header "This work / This design / Proposed / Ours", or own-design 2-column summary; else rejected;
  skipped if >= 60 % of the column's numbers are already in the page text layer. -> `data/table_ocr_v4/`.
* `parta/stage_t.py`: one model call per accepted table (crop + OCR'd This-work column as numbered rows). Code keeps
  a claim only if the row exists, every number is literally in that row's This-work cell, the unit is valid and
  present in the cell/label, and the role is not a requirement. Kept facts carry anchor `table_ocr_v4`.
* `parta/run_v4.py`: base run facts + Stage T facts (a table fact equal in SI value+unit to an existing fact is
  dropped), Stage C v2 unchanged. `parta/freeze_v4.py`, `parta/evaluate_v4.py` (gold v4, evaluate_v2 metrics).
* Tests: `tests/test_stage_t_v4.py` (real Zhang OCR rows as fixture).

**Decision rule, fixed before any v4 dev result is seen:** Stage T is adopted iff, on the 11 dev papers against gold
v4, 32B structured with Stage T (t1) vs without (t0) has (a) higher lenient value recall, (b) numeric F1 not lower
by more than 0.01, and (c) mechanical unsupported rate not higher by more than 0.05. 7B is reported either way.
If not adopted, the final model stays v3 and only the gold-v4 re-scoring is reported.
Jobs: slurm/60_table_ocr_v4_cpu, 61_v4_dev_t1_gpu, 62_v4_dev_eval_cpu.

## 2026-12-12/13 — Explorer outage: work moved to the laptop; Stage T developed on dev and ADOPTED

**Compute.** Explorer gpu and short partitions went down ~17:20 EST Dec 12 (back Dec 16, after the Dec 15 deadline).
The login node stayed up, so the frozen outputs, code, evidence and PDFs were copied (read only) to
`local_run/RoCktNet_PartA_Starter` on the team laptop (Intel Core Ultra 7 258V, Arc 140V iGPU, 32 GB; Python 3.12
venv with the cluster's package versions).

**Local reproduction check (before any new number).** The first local scoring gave 32B structured value recall .240
instead of .643: `pint` was missing and `evaluate_v2.base_values` swallows the ImportError, so every value with a
unit failed to match. With Pint 0.24.4 installed, local scoring of `results/v2_test_f1_32b` against gold v3
reproduces the cluster `per_paper.csv` byte for byte (summary.csv differs only in the 17th digit of means). The
invalid local outputs are kept in `results/archive/invalid_no_pint/`.

**Held-out, frozen v3 outputs re-scored against gold v4** (no inference; predictions unchanged, only the reference
set): value recall RoCktNet .248 | 7B plain .146 | 7B structured .343 | 32B plain .409 | 32B structured .637;
numeric F1 7B plain .083 | 7B structured .177 | 32B plain .182 | 32B structured .289.
(`results/v2_eval/v2_test_f1_{7b,32b}__heldout_goldv4/`.)

**Table OCR, dev papers only.**
* v4.2 bug (unit test): the "This work" header was matched on the pair "[15] JSSC 14" + "This Work", so the column
  started one cell early ("70% 65%"). Fixed: pair match only if the next cell does not match alone.
* v4.2 crashed writing an infinite right column bound to JSON (stored as null now).
* v4.2 result on dev: 2 accepted tables, both plots; the real comparison tables were missed because Docling
  attached their captions to neighbouring plots and one table (ldo_jssc2023_3279843) is vector-drawn (no image,
  not in the text layer).
* v4.3 (`parta/table_crops_v4.py`): find "TABLE N" / "Fig. N ... performance summary|comparison with" captions in
  the PDF text layer, crop the region between caption and nearest body text, render at 3x, EasyOCR; plots and
  schematics excluded by caption words. The text-layer skip is not applied (it dropped the LDO table because
  incidental numbers such as 1.2 and 0.1 occur in body text); Stage T's SI-value duplicate check handles overlap.
  Dev: 8 accepted tables. All 38 papers OCR'd once (`data/table_ocr_v4b/`).
* Stage T v1.1: a value counts as "in the This-work cell" also when numerically equal (0.047 vs "0.0470"); test added.

**Stage T runtime.** llama.cpp b13171 (Vulkan, Arc 140V) with GGUF weights of the same models: 7B Q8_0, 32B IQ3_XS
(3-bit; 32B Q4_K_M did not fit in memory). Greedy decoding. Base Stage N/D outputs remain the frozen bf16 cluster
runs; only Stage T uses the quantised local models. Sanity: `--no-stage-t` reproduces all 22 dev design tasks
exactly (excluding provenance).

**Dev results, gold v4 (structured):**

| | value recall | numeric F1 | mech. unsupported |
|---|---|---|---|
| 7B t0 (Stage T off) | .282 | .230 | .525 |
| 7B t1L (Stage T, Q8_0) | .356 | .268 | .532 |
| 32B t0 (Stage T off) | .634 | .340 | .353 |
| 32B t1L (Stage T, IQ3_XS) | .688 | .369 | .355 |

**Decision (rule logged before results):** 32B t1L vs t0: recall +.054 (> 0), F1 +.029 (≥ −.01), unsupported +.002
(≤ +.05) → **Stage T adopted**. FINAL_CONFIG in `parta/freeze_v4.py`: table_ocr_v4.3, stage_t_v1.1, ocr_dir
data/table_ocr_v4b, backend llamacpp, GGUF files hashed in the freeze.
Caveat for the report: the idea came from held-out errors (Zhang Fig. 18); all tuning above used dev papers only.

### 2026-12-13 overnight — held-out Stage T (protocol v4 frozen at ~01:00 EST)
* 32B (IQ3_XS, llama-server started by the user in their own window): 17 of 27 held-out papers finished (13 with
  no accepted table; ldo_2310_18998, opamp_2309_04863, bgr_2508_15729, lna_10398190 with tables).
* Claude Code stopped two background runs for low system memory (the freeze check re-hashes 23 GB of GGUF files
  while the 32B model occupies shared memory). Foreground shell calls are limited to 10 min, and by 02:00 the
  server ran at ~2 tok/s (vs ~5x faster on dev; likely Windows background throttling of the minimised window),
  so the 25–33-row tables no longer fit in one call. Nothing partial was used: a table's response is saved only
  when complete.
* `local_run/stage_t_calls.py` pre-computes the model calls (same stage_t.run_table, prompt, image and server)
  so that `parta.run_v4` (with freeze_v4.check) re-reads the saved responses; used by
  `local_run/finish_heldout_32b.ps1` (remaining 10 papers) and `finish_heldout_7b.ps1` (all 27, own 7B server),
  both to be run in the user's own PowerShell window.

## 2026-12-13 afternoon — held-out Stage T: 7B done, 32B server crash and retry

- `run_all_heldout.ps1` (my script) started the 32B server with `-c 8192` and the mmproj on GPU, not the protocol's
  `-c 6144 --no-mmproj-offload`. It finished one table (ldo_10596985 pdf_p8_t0, 15:25) and then crashed, most likely out of
  memory, on pa_10546477. The 11 remaining tables recorded `failed` (no response). The 32B assembly step did not run.
- The LDO response made with the wrong flags is archived in `results/archive/heldout_32b_wrong_server_flags_20261213/`
  and will be re-made. `retry_heldout_32b.ps1` re-runs the failed tables with the original flags (relative paths, same
  `LLAMA_GGUF` string), then runs `parta.run_v4` on all 27 papers so the config check compares against the first 17.
- 7B held-out finished 27/27, with server flags matching the 7B dev run (`-c 8192`, mmproj on GPU; dev used the default 4
  slots, held-out `-np 1`, one request at a time in both). One table (ldo_jssc2014_onabajo p15) gave unparseable JSON:
  0 claims, as the frozen protocol specifies.
- 7B held-out, gold v4, structured (`results/v2_eval/v4_test_t1L_7b__heldout_goldv4`):

  | | without Stage T (v2_test_f1_7b) | with Stage T (v4_test_t1L_7b) |
  |---|---|---|
  | numeric P / R / F1 | .396 / .114 / .177 | .375 / .120 / .182 |
  | lenient value recall | .343 | .377 |
  | mechanical unsupported rate | .454 | .496 |
- 32B retry (`retry_heldout_32b.ps1`): all 11 tables done with the original flags in one server start (no restarts).
  27/27 papers assembled, schema-valid, every config records n_ctx 6144 and the same model path as the first 17.
- 32B held-out, gold v4, structured (`results/v2_eval/v4_test_t1L_32b__heldout_goldv4`):

  | | without Stage T (v2_test_f1_32b) | with Stage T (v4_test_t1L_32b) |
  |---|---|---|
  | numeric P / R / F1 | .367 / .238 / .289 | .364 / .271 / .310 |
  | lenient value recall | .637 | .701 |
  | mechanical unsupported rate | .351 | .355 |

  Original RoCktNet lenient value recall on the same papers and gold: .248. Final held-out results are complete.

## 2026-12-15 evening: cluster back; bf16 replication (v4-H) and post-hoc table-OCR fixes (v5)

Context: Explorer GPUs are available again (deadline Dec 16 EOD). The frozen v4 held-out result (local llama.cpp,
32B IQ3_XS / 7B Q8_0 Stage T) stays the headline. Two additional runs, both in new folders on the cluster copy
~/Final_Project_DL/parta_v4h (the original cluster project is untouched):

1. **Protocol v4-H (replication, pre-declared).** New files `parta/freeze_v4h.py`, `parta/run_v4h.py`. Stage T is
   repeated with the bf16 transformers weights that produced the frozen Stage N/D base runs. `freeze_v4h.check`
   recomputes the full v4 snapshot and requires every frozen hash unchanged except the (unused) GGUF hashes;
   backend must be 'hf'. Cluster check job 12644843: 39 passed, 1 skipped; "protocol v4 unchanged since freeze".
   GPU job 12644844: dev (7B, 32B) then held-out (7B, 32B), exp `t1H`.
   Why: removes the quantisation confound named in the report's limitations; the comparison IQ3_XS vs bf16 was
   declared before the run.

2. **Table OCR v5 (POST-HOC, from held-out error analysis).** New files `parta/table_ocr_v5.py`, `parta/run_v5x.py`,
   data `data/table_ocr_v5/`. Two fixes: (a) a "This work" header split over two OCR rows is joined vertically;
   (b) a crop is widened to an embedded table image that lies inside its vertical span (Zhang Fig. 18: caption
   left-aligned under a full-width image). Effect on table selection: dev 0 tables changed; held-out 4 tables
   rejected -> accepted (amp_jssc2023_3225950, bgr_jssc2024_3294996, bgr_tcsi2023_segmented, dcdc_jssc2016_zhang).
   Zhang's own column now reads 40nm, MOS, 4.5nF, 3.6V, 0.8V-1V, 4-Way, 65%, 4:1, 17.5mW, 21.1.
   GPU job 12645117 (after 12644844): held-out 7B and 32B, exp `t2H`. Reported separately as post-hoc; it does not
   replace the frozen result, because the fixes were chosen after seeing held-out errors.

Also (no inference): `report_partA/stats_extra.py` — paper-level bootstrap 95% CIs (10,000 resamples), paired
bootstrap and sign tests, per-family and per-role value recall, on the frozen held-out evaluations.

### Result: protocol v4-H (bf16 Stage T), job 12644844, 22 min on one A100 80GB
Scored locally with parta.evaluate_v4 (tag goldv4). Structured method, value recall / strict F1 / unsupported:

| Run | dev 7B | dev 32B | held-out 7B | held-out 32B |
|---|---|---|---|---|
| t1L (frozen, llama.cpp Q8_0 / IQ3_XS) | .356/.268/.532 | .688/.369/.355 | .377/.182/.496 | .701/.310/.355 |
| t1H (bf16, transformers) | .347/.270/.515 | .688/.348/.355 | .379/.184/.502 | .689/.293/.353 |

Held-out 32B paired (paper bootstrap): recall -0.012 [-0.025, 0.000], 1 better / 5 worse / 21 tied; strict F1 -0.017
[-0.041, 0.007]. Not significant. 10 of 499 values change status (8 only t1L, 2 only t1H). Stage T 32B: 176 claims,
62 new facts, 48 duplicates (t1L: 189 / 64 / 49). Conclusion: Stage T is robust to the quantisation used; the frozen
result stands; the earlier expectation that bf16 would be better was not confirmed.

### Result: post-hoc table OCR v5 (bf16), job 12645117, 14 min
Held-out 32B structured: value recall .701 [.64,.76], strict F1 .294 (P .341 R .259), unsupported .353; Stage T 212
claims, 75 new facts, 58 duplicates. vs v4-H (bf16): +6 values, 0 lost (recall +0.012 [0.000, 0.028]; 3 papers better,
0 worse): dcdc_jssc2016_zhang +3 (0.8-1 V range, 65 %, 17.5 mW; 15/18), amp_jssc2023_3225950 +2, bgr_tcsi2023_segmented
+1. 7B: recall .391, F1 .189, unsupported .511. Still missed on Zhang: 21.1 mW/mm^2 (unit cut in OCR cell), 4:1, 0.829 mm^2.
Reported as post-hoc; frozen v4 result remains the headline.
