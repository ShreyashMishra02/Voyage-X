# SIH-26006 — Project Map

This file is the **"where do I look?" guide** for the team.

## 1. Start here

| If you want to... | Open this file |
|---|---|
| Run the complete system | `run_recommendation.py` |
| Understand the end-to-end flow | `pipeline/orchestrator.py` |
| Validate the 5 user inputs | `pipeline/validation.py` |
| Build ML input features during training | `pipeline/features.py` |
| Build ML input features for a new user request | `pipeline/enrichment.py` |
| Load the trained model and predict freight | `models/forecasting/inference.py` |
| Train/retrain the ML model | `models/forecasting/train_model.py` |
| Decide which vessel can physically carry the cargo | `engines/feasibility.py` |
| Calculate market/port/weather/operational risk | `engines/risk.py` |
| Calculate idle/deadheading exposure | `engines/idle_deadheading.py` |
| Rank feasible vessel + month combinations | `engines/optimisation.py` |
| Turn the ranking into a human-readable recommendation | `engines/recommendation.py` |
| Understand where CSV data comes from | `data/repository.py` |
| Change weights, thresholds, model paths or assumptions | `config.py` |
| Generate/update synthetic datasets | `data_generation/` |
| Check whether a change broke anything | `tests/test_pipeline.py` |

## 2. Data flow

```text
5 USER INPUTS
    |
    v
pipeline/validation.py
    |  validates + normalises
    v
pipeline/enrichment.py
    |  creates one feature row per candidate month
    v
models/forecasting/inference.py
    |  predicts freight rate + uncertainty
    v
engines/feasibility.py
    |  removes physically impossible vessels
    v
engines/optimisation.py
    |  combines cost + transit + risk + emissions
    |----> engines/risk.py
    |----> engines/idle_deadheading.py
    v
engines/recommendation.py
    |
    v
FINAL RECOMMENDATION
```

## 3. One place for data loading

`data/repository.py` is deliberately separate from the business logic.

Before this cleanup, several modules independently called `pd.read_csv()`.
That made the project harder to understand and caused repeated disk reads.
Now the runtime tables are loaded once and reused through `get_data()`.

This is also the intended future integration point:

```text
Current:   CSV -> data/repository.py -> engines/pipeline
Future:    DB/Supabase -> data/repository.py -> engines/pipeline
```

The decision-making code should not care whether the data came from CSV,
Supabase or another database.

## 4. Why `pipeline/` and `engines/` are still separate

Do **not** merge every Python file into one giant file. The separation has a
useful meaning:

- `pipeline/` = prepare and transform data.
- `models/` = machine-learning model training/inference.
- `engines/` = business decisions after prediction.
- `data/` = data access.
- `data_generation/` = development/synthetic-data scripts.
- `tests/` = verification.

The cleanup removes unnecessary duplication without destroying this logical
separation.

## 5. Important rule for the team

If you are adding a feature:

1. **New user input?** Start in `pipeline/validation.py`.
2. **New ML feature?** Add it consistently to `pipeline/features.py` and
   `pipeline/enrichment.py`, then update the model training/inference flow.
3. **New physical vessel rule?** `engines/feasibility.py`.
4. **New risk factor?** `engines/risk.py`.
5. **New ranking criterion?** `engines/optimisation.py` + `config.py` weight.
6. **New explanation shown to the user?** `engines/recommendation.py`.
7. **New data source?** Change `data/repository.py`, not every engine.

## 6. Commands

From the project root:

```bash
pip install -r requirements.txt
python run_recommendation.py
python -m unittest discover -s tests -v
```

Retrain the model only when the training data/features change:

```bash
python -m models.forecasting.train_model
```

## 7. Model artifact

The trained model is kept at:

```text
models/forecasting/model_artifact/
├── best_model.joblib
└── training_summary.json
```

`best_model.joblib` is the complete sklearn preprocessing + model pipeline,
so inference does not need to recreate preprocessing manually.
