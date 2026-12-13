# ClearFlow

**Multiclass intrusion detection and explainable AI on CICIDS-2017**

ClearFlow trains machine learning models to recognise different types of network attacks, and then checks whether the results can be trusted. We compare feature selection methods, look at every attack class separately, explain the models with SHAP, and show everything in an interactive Tableau story.

![The ClearFlow Tableau story](dashboard/images/story.png)

**Contents:**
[The problem](#the-problem) ·
[Research questions](#research-questions) ·
[Dataset](#dataset) ·
[Method](#method) ·
[Results](#results) ·
[Dashboard](#dashboard) ·
[Run it yourself](#run-it-yourself) ·
[Project structure](#project-structure) ·
[Limitations](#limitations) ·
[Team](#team)

## The problem

An intrusion detection system watches network traffic and raises an alarm when something looks like an attack. Machine learning models often score above 99% accuracy at this, but that number can be misleading:

- **Most traffic is normal.** A model can miss a rare attack completely and still have very high accuracy.
- **Using every feature costs time.** It is not always clear which features are needed, or how to choose them.
- **Models can take shortcuts.** A model may learn which port an attack used in this dataset, instead of how the attack behaves.

## Research questions

| | Question | Short answer |
|---|---|---|
| **RQ1** | How do different feature selection methods affect Macro-F1 and the computational cost of the models? | 20 well-chosen features are enough for Random Forest and XGBoost. The choice of method matters most when few features are kept. |
| **RQ2** | How do the models perform on individual attack classes? Are any metrics hiding poor performance on minority attack classes? | Yes. Accuracy hides weak results on the two smallest classes, Bot and Web Attack. |
| **RQ3** | How consistent are the SHAP rankings across all configurations? To what extent do models rely on environment-specific features rather than actual traffic behaviour? | Rankings are stable when only the seed changes, but different models explain the same attack differently. Three attack classes are explained mainly by the destination port in some models. |

## Dataset

We use [CICIDS-2017](https://www.kaggle.com/datasets/chethuhn/network-intrusion-dataset). Each row is one network **flow**, a conversation between two computers, described by numbers such as its duration, packet sizes and timing.

| | Raw | After cleaning |
|---|---|---|
| Flows | 2,830,743 | 2,493,587 |
| Features | 78 | 63 |
| Classes | 15 | 11 |

**What the cleaning did**

1. Merged the three web attacks into one class, because each was too small alone.
2. Removed Infiltration and Heartbleed (47 flows in total).
3. Removed rows with missing, infinite or impossible negative values.
4. Removed 329,886 duplicate flows. This is 98% of all the rows removed.
5. Removed rows with the same features but different labels.
6. Dropped 15 columns that had only one value or were copies of another column.

**The classes**

| Class | What it is |
|---|---|
| Benign | normal traffic |
| DoS Hulk, DoS GoldenEye, DoS slowloris, DoS Slowhttptest | one computer overloads a server so that others cannot use it |
| DDoS | the same idea, from many computers at once |
| PortScan | checks which ports on a computer are open |
| FTP-Patator, SSH-Patator | guess login passwords again and again |
| Web Attack | brute force, XSS and SQL injection on websites |
| Bot | an infected computer controlled by an attacker |

The classes are very unequal. Benign is 83% of the data and Bot is only 0.08%.

![Number of flows in each class after cleaning](dashboard/images/class_sizes.png)

## Method

```mermaid
flowchart LR
    A[Raw data] --> B[Cleaning]
    B --> C[80/20 split]
    C --> D[Feature selection]
    D --> E[Training]
    E --> F[Evaluation]
    F --> G[SHAP]
    G --> H[Dashboard]
```

**Split.** 80% for training and 20% for testing, with the same class proportions in both.

**Feature selection.** Three methods, each keeping 10, 20 or 40 features, plus all 63 features. This gives 10 feature sets.

| Method | How it chooses |
|---|---|
| ANOVA F | tests each feature on its own |
| RF importance | uses the features a Random Forest found most useful |
| DT-RFE | trains a Decision Tree, drops the weakest features, and repeats |

**Models.** Decision Tree, Random Forest, XGBoost and Logistic Regression, all with fixed settings so that the comparison is about the features and not the tuning.

**Runs.** 4 models × 10 feature sets × 5 random seeds = 200 main runs. We added 20 runs without the destination port, 4 with class weights and 80 to measure timing noise, so 304 runs in total.

**Keeping the comparison fair**

- Feature selection, class balancing and scaling use only the training data, after the split.
- The test set keeps the real, unequal class mix.
- Every run starts in its own process, so its time and memory are measured separately.

**How we measure**

| Term | Meaning |
|---|---|
| Accuracy | share of all flows labelled correctly |
| Precision | of the alarms raised for a class, how many were right |
| Recall | of the real attacks in a class, how many were found |
| F1 | one score combining precision and recall |
| Macro-F1 | average F1 over all classes, so small classes count as much as large ones |
| SHAP | how much each feature pushed the model towards its decision |

## Results

All scores are the mean of 5 seeds on 498,718 test flows.

| Model | Best feature set | Accuracy | Macro-F1 |
|---|---|---|---|
| XGBoost | ANOVA F, top 40 | 0.998 | **0.950** |
| Random Forest | DT-RFE, top 20 | 0.998 | **0.950** |
| Decision Tree | all 63 | 0.992 | 0.873 |
| Logistic Regression | all 63 | 0.907 | 0.618 |

### RQ1: Feature selection and cost

![Macro-F1 by number of features for each model and selection method](dashboard/images/rq1_features.png)

- With 20 features chosen by DT-RFE, Random Forest and XGBoost do about as well as, or better than, with all 63.
- ANOVA falls 15 to 20 points behind at 10 features for the tree models, because it looks at features one at a time.
- Logistic Regression needs all the features.

![Macro-F1 against training time](dashboard/images/rq1_cost.png)

**Best trade-off:** Random Forest with 20 DT-RFE features matches the best Macro-F1 and trains about 7 times faster than the best XGBoost model (4.4 s against 32.8 s).

### RQ2: Performance on each attack

![Accuracy compared with Macro-F1 for each model](dashboard/images/rq2_accuracy.png)

Grey is accuracy and blue is Macro-F1. The longer the line between them, the more accuracy hides. The table below shows where the problem is.

![F1 score for each class and model](dashboard/images/rq2_per_class.png)

Bot is the weakest class for every model. The best model does find almost every Bot flow (recall 0.996), but only about half of its Bot alarms are real (precision 0.49). Normal traffic outnumbers Bot by more than 1,000 to 1, so even a few mistakes on normal traffic add up to many false alarms. If all classes were the same size, precision would be 0.999. In the chart below, orange is the real class mix and blue is equal class sizes.

![Precision with the real class mix and with a balanced mix](dashboard/images/rq2_base_rate.png)

### RQ3: Can we trust the explanations?

We compared how SHAP ranks the features. A value of 1 means exactly the same order.

| What changes | Median agreement |
|---|---|
| Only the random seed | 0.78 to 0.93 |
| The feature set | 0.56 to 0.79 |
| The type of model | 0.17 to 0.45 |

![Agreement between SHAP rankings](dashboard/images/rq3_consistency.png)

So a SHAP ranking describes the model, not the attack itself.

![Share of each explanation that comes from the destination port](dashboard/images/rq3_port.png)

XGBoost explains FTP-Patator, SSH-Patator and Bot mostly by the **destination port**. That is a shortcut: an attacker can change the port, and other networks may use different ones.

We then retrained the models without the port:

| Model | Change in Macro-F1 (points) |
|---|---|
| Decision Tree | −5.2 |
| Random Forest | −3.6 |
| XGBoost | −1.8 |
| Logistic Regression | +0.3 |

XGBoost leaned on the port the most for these attacks, yet lost the least of the three tree models, because it could use other features instead. A large SHAP share does not always mean the model depends on that feature.

## Dashboard

Open [`dashboard/ClearFlow.twbx`](dashboard/ClearFlow.twbx) in Tableau and start with the **ClearFlow** story.

| Page | What it shows |
|---|---|
| 1. The data | class sizes and cleaning steps |
| 2. Feature Selection | Macro-F1 by number of features, and Macro-F1 against a cost you choose |
| 3. Attack classes | accuracy against Macro-F1, F1 for each class, and the effect of class sizes on precision |
| 4a. Explanations | SHAP consistency and reliance on the destination port |
| 4b. Explore | pick a model, class, seed and feature set to see what drives the decision |
| 5. Summary | answers to the three research questions |

Blue marks what matters, grey is context, and orange marks problems or shortcuts. On the Feature Selection page, colour shows the selection method.

## Run it yourself

You need Python 3.12. The commands are for Windows.

**1. Install**

```
git clone https://github.com/Nithya2512/ClearFloww.git
cd ClearFloww
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

**2. Get the data**

Download the [dataset from Kaggle](https://www.kaggle.com/datasets/chethuhn/network-intrusion-dataset) and put the 8 CSV files in `data/raw/`.

**3. Open Jupyter and run the notebooks in order**

```
.venv\Scripts\python -m notebook
```

| Notebook | What it does | Results saved in |
|---|---|---|
| [01_raw_data_analysis](notebooks/01_raw_data_analysis.ipynb) | explores the raw data | `exports/phase1_raw` |
| [02_preprocessing](notebooks/02_preprocessing.ipynb) | cleans the data | `exports/phase2_clean` |
| [03_split](notebooks/03_split.ipynb) | makes the 80/20 split | `exports/phase3_split` |
| [04_feature_selection](notebooks/04_feature_selection.ipynb) | builds the 10 feature sets | `exports/phase4_selection` |
| [05_training](notebooks/05_training.ipynb) | trains and times all 304 runs | `exports/phase5_training` |
| [06_evaluation](notebooks/06_evaluation.ipynb) | scores the models (RQ1 and RQ2) | `exports/phase6_eval` |
| [07_shap](notebooks/07_shap.ipynb) | explains the models (RQ3) | `exports/phase7_shap` |

You don't have to run anything to see the results. The notebooks are saved with their outputs, and all result tables and charts are in `exports/`.

## Project structure

```
ClearFlow/
├── config.yaml         all settings and seeds
├── requirements.txt    Python packages
├── notebooks/          the 7 notebooks
├── scripts/
│   └── train_one.py    trains and times one model (used by notebook 05)
├── exports/            result tables and charts from each phase
├── models/             feature sets, run plan, predictions, measurements, SHAP values
└── dashboard/          Tableau workbook and the images on this page
```

`data/` (2.1 GB) and `models/trained/` (1.2 GB) are too large for GitHub. Once the Kaggle files are in `data/raw/`, the notebooks create the rest.

## Limitations

- All results come from one dataset, recorded on one test network.
- The train/test split is random, which may make the scores a little optimistic. Each attack happens on only one day, so a split by time was not possible.
- Bot and Web Attack have only about 400 test flows each, so their scores are less certain.
- The models were not tuned.
- SHAP was run on a sample of 1,100 flows, 100 from each class.
- Times were measured on one laptop and will be different on other machines.

## Team

| Name | Roll number |
|---|---|
| Cherukuri Sri Nithya | BL.SC.U4CSE24210 |
| Saketh Aryan Amineni | BL.SC.U4CSE24245 |
| Arhat | BL.SC.U4CSE24203 |

Data Visualization (23CSE353), Amrita School of Computing, Bengaluru

## References

- I. Sharafaldin, A. H. Lashkari and A. A. Ghorbani, "Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization", ICISSP 2018.
- S. M. Lundberg and S.-I. Lee, "A Unified Approach to Interpreting Model Predictions", NeurIPS 2017.
