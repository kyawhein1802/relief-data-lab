# Technical notes

## Data dictionary

| Column | Type / domain | Meaning |
|---|---|---|
| record_id | synthetic string | Generated record key |
| area | North/East/South/West/Central | Fictional grouping, not geographic boundaries |
| round | integer 1–3 | Simulated survey round |
| household_size | integer 1–15 | Simulated household members |
| displaced | 0/1 | Synthetic displacement indicator |
| food_gap_days | integer 0–7 | Simulated days with food gaps |
| water_minutes | integer 0–180 | Simulated water access time |
| income_loss | 0/1 | Simulated income loss |
| needs_followup | 0/1 | Artificial training target sampled from a probability mechanism |

## Quality and SQL

The ETL rejects malformed or missing required fields, invalid ranges, unknown area values and duplicate accepted IDs. Full replacement of the SQLite tables occurs inside a transaction after validation. The index supports area/round filters. Aggregates use sums and counts so dashboard filters calculate weighted-by-count sample means, not averages of group percentages. The dataset is synthetic and no sampling weights are implied.

## Model card

- Intended use: demonstrate training and held-out evaluation without a cloud AI service.
- Model: logistic regression with standard scaling in a pipeline; no model persistence or per-household scoring service.
- Training data: synthetic survey rows, split 75/25 with fixed seed and stratification. Only five simulated predictors are used; the target is excluded from features.
- Metrics: ROC AUC, balanced accuracy at a fixed 0.5 threshold, and Brier score relative to a prevalence-only baseline.
- Limitations: synthetic outcomes are derived from the simulated features; apparent performance does not establish validity in real settings. No external validation, fairness audit, drift analysis, calibration study or deployment benchmark is performed.
- Prohibited use: operational decisions, ranking real households, aid eligibility, real population surveillance, or deployment with personally identifiable data.

## Portfolio extension tasks

To demonstrate your own work, choose and implement at least one meaningful extension, record your own commits and explain the design tradeoffs in the README. Examples: add versioned input schemas and tests; design an incremental upsert strategy with a duplicate-resolution audit; add a locally run inference demo for a fictional input with explicit limitations; build a small R report from aggregate JSON; or add CI-generated artifacts. Do not claim these extensions have been implemented until they actually are.

## Interview preparation

Be prepared to explain: why ETL validation precedes modeling; how the SQL transaction ensures repeatable refreshes; why the dashboard aggregates sums and denominators; how train/test separation prevents fitting preprocessing on holdout data; what the model metrics mean; how the system works offline; and what would be necessary to deploy responsibly with real data. Distinguish your original professional projects from this AI-assisted prototype and your own subsequent modifications.
