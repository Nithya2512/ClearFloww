"""Train and time ONE model in its own fresh Python process.

The Phase 5 notebook starts this script once per run:  python scripts/train_one.py <run_id>
Running every model in a new process means the memory and time we measure belong to
that model only, not to whatever ran before it.
"""
import gc
import json
import pickle
import sys
import threading
import time
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import psutil
import yaml
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "models"

run_id = sys.argv[1]
cfg = yaml.safe_load(open(ROOT / "config.yaml"))
run = pd.read_csv(RUNS / "run_plan.csv").set_index("run_id").loc[run_id]
feature_sets = json.load(open(RUNS / "feature_sets.json"))
classes = json.load(open(RUNS / "classes.json"))
code = {c: i for i, c in enumerate(classes)}

# ---- data: this seed's training sample and the full test split ----
features = feature_sets[run["feature_set"]]
sample = pd.read_pickle(ROOT / f"data/processed/samples/seed_{run['seed']}.pkl")
test = pd.read_pickle(ROOT / "data/processed/test.pkl")
X_train = sample[features].to_numpy()
y_train = sample["Label"].astype(str).map(code).to_numpy()
X_test = test[features].to_numpy()
del sample, test

# ---- the model, with the fixed settings from config.yaml ----
seed = int(run["seed"])
n_jobs = cfg["training"]["n_jobs"]
weighted = run["class_weight"] == "balanced"
m = cfg["models"]
fit_args = {}

if run["model"] == "Decision Tree":
    model = DecisionTreeClassifier(random_state=seed, class_weight="balanced" if weighted else None,
                                   **m["decision_tree"])
elif run["model"] == "Random Forest":
    model = RandomForestClassifier(random_state=seed, n_jobs=n_jobs, class_weight="balanced" if weighted else None,
                                   **m["random_forest"])
elif run["model"] == "XGBoost":
    model = XGBClassifier(random_state=seed, n_jobs=n_jobs, **m["xgboost"])
    if weighted:
        fit_args["sample_weight"] = compute_sample_weight("balanced", y_train)
elif run["model"] == "Logistic Regression":
    # scaling is fitted inside the pipeline on the training data only
    model = make_pipeline(StandardScaler(), LogisticRegression(random_state=seed,
                          class_weight="balanced" if weighted else None, **m["logistic_regression"]))
else:
    raise ValueError(run["model"])

# ---- train, while a background thread records the highest memory use ----
process = psutil.Process()
gc.collect()
baseline = process.memory_info().rss
peak = [baseline]
stop = threading.Event()

def watch_memory():
    while not stop.is_set():
        peak[0] = max(peak[0], process.memory_info().rss)
        time.sleep(0.005)

watcher = threading.Thread(target=watch_memory, daemon=True)
watcher.start()
with warnings.catch_warnings(record=True) as caught:
    warnings.simplefilter("always", ConvergenceWarning)
    start = time.perf_counter()
    model.fit(X_train, y_train, **fit_args)
    fit_seconds = time.perf_counter() - start
stop.set()
watcher.join()
peak_rss = max(peak[0], process.memory_info().rss)
converged = not any(issubclass(w.category, ConvergenceWarning) for w in caught)

# ---- size of the trained model and prediction time on the full test set ----
model_size_mb = len(pickle.dumps(model)) / 1e6
times = []
for _ in range(cfg["training"]["inference_repeats"]):
    start = time.perf_counter()
    pred = model.predict(X_test)
    times.append(time.perf_counter() - start)

# ---- save model, predictions and the measurements ----
if bool(run["save_outputs"]):
    joblib.dump(model, RUNS / "trained" / f"{run_id}.joblib")
    np.save(RUNS / "predictions" / f"{run_id}.npy", pred.astype(np.int8))

result = {
    "run_id": run_id,
    "block": run["block"],
    "model": run["model"],
    "feature_set": run["feature_set"],
    "method": run["method"],
    "n_features": len(features),
    "seed": seed,
    "class_weight": run["class_weight"],
    "repeat": int(run["repeat"]),
    "train_rows": len(X_train),
    "fit_seconds": round(fit_seconds, 4),
    "memory_increase_mb": round((peak_rss - baseline) / 1e6, 2),
    "model_size_mb": round(model_size_mb, 4),
    "inference_ms_per_flow": round(float(np.median(times)) * 1000 / len(X_test), 6),
    "converged": converged,
}
json.dump(result, open(RUNS / "results" / f"{run_id}.json", "w"), indent=1)
print(json.dumps(result))
