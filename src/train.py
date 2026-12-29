import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from features import FEATURES, make_features
from ingest import load_hourly

data = make_features(load_hourly()).dropna(subset=FEATURES + ["target"])

cut = data["ts"].quantile(0.8)
train = data[data["ts"] <= cut - pd.Timedelta(hours=24)].reset_index(drop=True)
test = data[data["ts"] > cut]

# Each fold trains on the past and validates on the following period
times = np.sort(train["ts"].unique())
folds = [
    (np.flatnonzero(train["ts"].isin(times[past])),
     np.flatnonzero(train["ts"].isin(times[future])))
    for past, future in TimeSeriesSplit(n_splits=4, gap=24).split(times)
]
 # Make 4 rounds: train on the past, skip 24 hours, check on later data
 
grid = GridSearchCV(
    RandomForestRegressor(n_estimators=200, random_state=42),
    param_grid={
        "max_depth": [5, 10, None],
        "min_samples_leaf": [5, 20, 50],
        "max_features": [0.5, 1.0],
    },
    cv=folds,
    scoring="neg_mean_absolute_error",
    n_jobs=-1,
    verbose=1,
)
grid.fit(train[FEATURES], train["target"])

print("Best settings:", grid.best_params_)
print("CV MAE:", -grid.best_score_)
print("Baseline MAE:", mean_absolute_error(test["target"], test["pm2_5"]))
print("Model MAE:", mean_absolute_error(test["target"],
                                        grid.predict(test[FEATURES])))
joblib.dump(grid.best_estimator_, "model.joblib")