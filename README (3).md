# Proofs of concept

Each script is a self-contained experiment we ran on the way to the final model. Run them from the repo root after `pip install -e .`.

| Script | Question it answers | What we found |
|---|---|---|
| `01_model_comparison.py` | Do bigger models beat simple ones on 133 systems? | No. Logistic regression and the survival model beat the decision tree, random forest and XGBoost. |
| `02_yearly_rows.py` | Option 2: one row per system per year instead of a survival model | Similar ranking to the Cox model (about 0.84), but harder to explain, so we kept Cox. |
| `03_rebuilds.py` | Does a new treatment plant reset the clock? | Not fully. Some rebuilt systems had a new advisory within 2 years. |
| `04_leakage_check.py` | How much did the 2011 risk scores inflate results? | They look strong, but a new system would never have them, so we dropped them. |
