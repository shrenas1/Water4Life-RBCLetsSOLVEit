<p align="center"><img src="docs/assets/band.png" alt="" width="100%"></p>

# Water4Life

*ML-based early warning for long-term drinking water advisories in Ontario First Nations water systems*

[![tests](../../actions/workflows/tests.yml/badge.svg)](../../actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

Built by **Shrena Sribalan, Prerana Manoj and Arleen Walia** for the RBC Borealis *Let's SOLVE It* program, Fall 2026.

📄 [One-page summary](docs/Water4Life_one_page_summary.pdf) · 🖥️ [Demo Day slides](docs/Water4Life_DemoDay_slides.pdf) · 📝 [Original proposal](docs/Water4Life_project_proposal.pdf)

---

## What is the problem

Access to safe drinking water is a **fundamental human right**, yet dozens of First Nations communities live under long-term drinking water advisories, some lasting decades. These advisories are **only recorded once they start**, so there is no early warning. In our Ontario data, **44 of 133 water systems had a long-term advisory begin after they were built**.

## What we built

A **risk check for a new water system**. Give it the location, water source, treatment level and build year, and it returns the **chance of a long-term advisory within 8 years** and the main reasons behind it. It only uses what is known on the day a system opens, so the answer can still change how the system is built.

```console
$ python -m water4life.risk_check --source surface --treatment level1 --km-city 500 --lat 52.5 --lon -94.3 --far-north

8-year advisory risk: 71%   [############################            ]
Main reasons:         western location, basic treatment, far north region

$ python -m water4life.risk_check --source ground --treatment level2 --km-city 30 --lat 44.5 --lon -78

8-year advisory risk: 1%    [                                        ]
Main reasons:         eastern location, not surface water, stronger treatment
```

## Results

| | ROC AUC (95% CI) | PR AUC |
|---|---|---|
| Original yes/no logistic regression | 0.78 (0.62–0.94) | 0.40 |
| **Survival model (Cox), final** | **0.84 (0.70–0.97)** | **0.56** |

- **Calibrated.** It predicts an average 8-year risk of 7.6%, and 7.6% actually happened.
- **Ranks the right systems.** The riskiest third of systems holds **7 of the 9** advisories.
- **Beats the baseline** in 98% of bootstrap resamples.

Scored on the 118 systems built in 1987 or later, the ones our advisory records can label. Reproduce everything with `python -m water4life.evaluate`.

## How it works

1. **One database from four public datasets.** ISC advisories, the 2011 national water system assessment, First Nations locations, and Indigenous Community Infrastructure projects, joined on water system number in [`data/water4life.duckdb`](data/).
2. **9 examples into 44.** As a yes/no question about each system's first 8 years we had only 9 positive cases. We reframed it as **time until the first advisory**, a Cox survival model that learns from all 44 systems that had one and the 89 that haven't yet. The Cox model is written from scratch in [`cox.py`](src/water4life/cox.py), so every step is visible and tested.
3. **Tested the honest way.** A community is never in both training and testing (grouped 5-fold CV, repeated 5 times), scaling is fit on training data only, and we only score systems our records can label.
4. **No shortcuts.** The 2011 risk scores would lift the score to 0.90, but a brand-new system would never have them, so they are left out ([`poc/04_leakage_check.py`](poc/04_leakage_check.py)).
5. **Reasons, not just a number.** Each answer comes with the three features pushing hardest toward it, read straight off the model.

## What we learned

- **Temperature added nothing.** We pulled 65 years of daily weather for 206 stations ([`weather.py`](src/water4life/weather.py)), but freezing days track latitude almost exactly (r = 0.96), which the model already uses.
- **Simple models beat XGBoost** on data this small: Cox 0.84, logistic regression 0.78, random forest 0.75, XGBoost 0.70 ([`poc/01_model_comparison.py`](poc/01_model_comparison.py)).
- **A new plant is a fresh start, not a clean slate.** 3 of 11 rebuilt systems had a new advisory within 2 years ([`poc/03_rebuilds.py`](poc/03_rebuilds.py)).

## Where it falls short

- Only **9 positive cases** inside the 8-year window, so the confidence interval is wide.
- Advisory records are complete only from **late 2015**, so some systems we count as "no" may have had advisories that were never recorded.
- **Ontario only**, so far.

## Quickstart

```bash
git clone https://github.com/shrenas1/Water4Life-RBCLetsSOLVEit.git
cd Water4Life-RBCLetsSOLVEit
pip install -e ".[dev]"

pytest -q                          # 16 tests
python -m water4life.evaluate      # headline results
python -m water4life.risk_check --help
```

The database needs **DuckDB 2.0 or newer**. On Google Colab, run `!pip install -U "duckdb>=2.0"` and restart the session first.

## Repository map

```
data/            water4life.duckdb (all four sources, joined), schema, example queries
src/water4life/
  features.py    builds the model table; only day-one features allowed
  cox.py         Cox model with L2 penalty and Breslow baseline, from scratch
  evaluate.py    grouped cross-validation, bootstrap CIs, calibration
  risk_check.py  the tool: score a new system and explain it
  weather.py     paged, retrying, cached, parallel downloader for ECCC daily weather
poc/             proofs of concept: model comparison, yearly-rows model, rebuilds, leakage check
tests/           model math, data integrity, no-leakage CV, regression tests on the results, downloader
docs/            one-page summary, Demo Day slides, proposal, data dictionary
```

## What changed since our proposal

We proposed **XGBoost and SHAP** on advisories that had already started. As we built the data, we moved the question **earlier, to design time**, where a flag can still change how a system is built. We kept the survival-analysis idea from the proposal and made it the main model, and we replaced SHAP with the model's own per-feature reasons, which are exact for a linear model like Cox.

## Changelog

- **v1.0.0 (after Demo Day).** The Cox fit now treats systems with the same event year as one risk set (Breslow ties), so results no longer depend on row order. The headline results are unchanged. The far-north example moved from 73% (shown in the slides) to 71%.

## Where this goes next

- **Beyond Ontario**, using the other regions of the same 2011 assessment.
- **Older records**, recovering advisories before 2015 for more examples and cleaner labels.
- **A working tool** in planners' hands, with the reasons behind every flag.

## Team and thanks

Shrena Sribalan, Prerana Manoj and Arleen Walia, University of Toronto. Thanks to our RBC Borealis mentors for their guidance throughout *Let's SOLVE It*.

## Data sources and work cited

- Indigenous Services Canada. [Indigenous Community Infrastructure](https://open.canada.ca/data/en/dataset/62155d6f-9167-4972-b77c-b90734b628dc), Open Government Portal.
- Indigenous Services Canada. [Long-term drinking water advisories](https://open.canada.ca/data/en/dataset/57b86ac5-e127-41bc-94b8-14b2d89aed0b), Open Government Portal.
- Indigenous Services Canada. [First Nations Locations](https://open.canada.ca/data/en/dataset/b6567c5c-8339-4055-99fa-63f92114d9e4), Open Government Portal.
- Environment and Climate Change Canada. [GeoMet climate-daily API](https://api.weather.gc.ca/collections/climate-daily).
- Galway, L. P. (2016). Boiling over: A descriptive analysis of drinking water advisories in First Nations communities in Ontario, Canada. *IJERPH*.
- Train, J., et al. (2024). [Key factors influencing drinking water advisories on Indigenous reserves in Canada: An XGBoost analysis](https://www.mdpi.com/2073-4441/16/24/3647). *Water*, 16(24), 3647.
- Weldon, F. (2016). [Make it Safe: Canada's obligation to end the First Nations water crisis](https://www.hrw.org/report/2016/06/07/make-it-safe/canadas-obligation-end-first-nations-water-crisis). Human Rights Watch.

## License

Code is released under the [MIT License](LICENSE). The data comes from Government of Canada open data, used under the Open Government Licence – Canada.

<p align="center"><img src="docs/assets/band.png" alt="" width="100%"></p>
