# modules/anomaly.py
import numpy as np, pandas as pd
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import IsolationForest

def engineer_features(txns: pd.DataFrame):
    df = txns.copy()
    df["hour"] = df["timestamp"].dt.hour
    df["dow"] = df["timestamp"].dt.dayofweek
    vendor_mean = df.groupby("vendor_id")["amount"].transform("mean")
    vendor_std = df.groupby("vendor_id")["amount"].transform("std").fillna(1.0)
    df["amount_z_vendor"] = (df["amount"] - vendor_mean) / vendor_std
    df["amount_over_limit"] = df["amount"] / (df["approval_limit"].replace(0, np.nan)).fillna(df["amount"].max())
    return df

def build_iforest():
    num_cols = ["amount","item_count","hour","dow","amount_z_vendor","amount_over_limit"]
    cat_cols = ["vendor_id","txn_type","country","channel"]
    pre = ColumnTransformer(
        [("num", StandardScaler(), num_cols),
         ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols)]
    )
    model = IsolationForest(n_estimators=200, contamination=0.03, random_state=42)
    pipe = Pipeline([("pre", pre), ("clf", model)])
    # Return the column lists so the caller can select them explicitly
    return pipe, num_cols, cat_cols

def train_iforest(pipe: Pipeline, df: pd.DataFrame, num_cols, cat_cols):
    X = df[num_cols + cat_cols]
    pipe.fit(X)
    return pipe

def infer_scores(pipe: Pipeline, df: pd.DataFrame, num_cols, cat_cols):
    X = df[num_cols + cat_cols]
    # transform once to avoid duplicate preprocessing work
    Xt = pipe.named_steps["pre"].transform(X)
    scores = -pipe.named_steps["clf"].score_samples(Xt)
    return scores  # higher = more anomalous