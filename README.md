# ClearFlow

Multiclass intrusion detection on CICIDS-2017: feature selection, cost and SHAP.

Arhat (BL.SC.U4CSE24203), Saketh Aryan Amineni (BL.SC.U4CSE24245), Cherukuri Sri Nithya (BL.SC.U4CSE24210)

## Setup

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Start Jupyter (use this instead of `jupyter.exe`, which Windows blocks on this laptop):

```
.venv\Scripts\python -m notebook
```

## Data

Download https://www.kaggle.com/datasets/chethuhn/network-intrusion-dataset and put the 8 CSV files in `data/raw/`.
Original dataset: Sharafaldin et al., 2018.

## Notebooks

| Notebook | What it does | Output |
|---|---|---|
| 01_raw_data_analysis | EDA on the raw data | exports/phase1_raw |
| 02_preprocessing | cleaning, before/after charts | exports/phase2_clean |
| 03_split | 80/20 stratified split | exports/phase3_split |
| 04_feature_selection | RF importance, ANOVA, DT-RFE at 10/20/40 + all | exports/phase4_selection |
| 05_training | 4 models x 10 feature sets x 5 seeds, plus ablation, class weights and timing repeats (each run via `scripts/train_one.py`) | exports/phase5_training |
| 06_evaluation | scores, per-class results, cost, base rate, bootstrap intervals | exports/phase6_eval |
| 07_shap | SHAP for the 220 main and ablation models | exports/phase7_shap |

Run the notebooks in order. `data/` and the trained model files in `models/trained/` (1.2 GB) are not in the repository because they are too large; running the notebooks recreates them. The rest of `models/` is included: every model's test predictions, the per-run measurements, the SHAP results and the run plan.

Settings and seeds are in `config.yaml`.
Class balancing and scaling are done only on the training data, after the split.

## Dashboard

`dashboard/ClearFlow.twbx` is the Tableau workbook. Open it in Tableau Desktop and start with the **ClearFlow** story, which goes through the dashboards in order.

| Dashboard | What it shows |
|---|---|
| 1. Data | class sizes and the cleaning steps |
| 2. RQ1 Feature selection | F1 by number of features, and cost against F1 |
| 3. RQ2 Attack classes | F1 per attack class, accuracy against F1, and the base rate effect |
| 4. RQ3 Explanations | how consistent SHAP is, and how much the models rely on the destination port |
| 4b. Explore | SHAP explorer |
| 5. Summary | the answers to the three research questions |
