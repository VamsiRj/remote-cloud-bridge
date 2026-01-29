# core/anomaly_detector.py
"""
Anomaly detection using Isolation Forest.
"""
import numpy as np
import pandas as pd
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import IsolationForest
from typing import Tuple


class IsolationForestDetector:
    """
    Wrapper for Isolation Forest anomaly detection.
    """
    
    def __init__(self, contamination: float = 0.03, n_estimators: int = 200, random_state: int = 42):
        """
        Initialize the detector.
        
        Args:
            contamination: Expected proportion of outliers
            n_estimators: Number of trees in the forest
            random_state: Random seed for reproducibility
        """
        self.contamination = contamination
        self.n_estimators = n_estimators
        self.random_state = random_state
        
        # Define feature columns
        self.num_cols = ["amount", "item_count", "hour", "dow", "amount_z_vendor", "amount_over_limit"]
        self.cat_cols = ["vendor_id", "txn_type", "country", "channel"]
        
        # Build pipeline
        self.pipeline = self._build_pipeline()
    
    def _build_pipeline(self) -> Pipeline:
        """Build the preprocessing and model pipeline."""
        preprocessor = ColumnTransformer([
            ("num", StandardScaler(), self.num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), self.cat_cols)
        ])
        
        model = IsolationForest(
            n_estimators=self.n_estimators,
            contamination=self.contamination,
            random_state=self.random_state
        )
        
        return Pipeline([("pre", preprocessor), ("clf", model)])
    
    def fit(self, feat_df: pd.DataFrame) -> "IsolationForestDetector":
        """
        Fit the model on feature data.
        
        Args:
            feat_df: DataFrame with engineered features
            
        Returns:
            self
        """
        X = feat_df[self.num_cols + self.cat_cols]
        self.pipeline.fit(X)
        return self
    
    def score(self, feat_df: pd.DataFrame) -> np.ndarray:
        """
        Compute anomaly scores for transactions.
        
        Args:
            feat_df: DataFrame with engineered features
            
        Returns:
            Array of anomaly scores (higher = more anomalous)
        """
        X = feat_df[self.num_cols + self.cat_cols]
        # Transform once to avoid duplicate preprocessing
        Xt = self.pipeline.named_steps["pre"].transform(X)
        scores = -self.pipeline.named_steps["clf"].score_samples(Xt)
        return scores
    
    def alerts(
        self,
        base_txns_df: pd.DataFrame,
        feat_df: pd.DataFrame,
        scores: np.ndarray,
        percentile: int = 97
    ) -> pd.DataFrame:
        """
        Generate alerts for high-scoring anomalies.
        
        Args:
            base_txns_df: Original transaction dataframe
            feat_df: Feature dataframe
            scores: Anomaly scores
            percentile: Percentile threshold for alerts
            
        Returns:
            DataFrame of anomaly alerts
        """
        alerts = []
        feat_df = feat_df.assign(anomaly_score=scores)
        threshold = float(pd.Series(scores).quantile(percentile / 100.0))
        
        for _, r in feat_df.iterrows():
            if r["anomaly_score"] >= threshold:
                vendor_grp = base_txns_df[base_txns_df["vendor_id"] == r["vendor_id"]]["amount"]
                signals = self._top_signals(r, vendor_grp)
                
                alerts.append({
                    "txn_id": r["txn_id"],
                    "timestamp": r["timestamp"],
                    "type": "ANOMALY",
                    "policy_id": "ML-IFOREST-001",
                    "severity": "Medium",
                    "confidence": float(min(0.99, 0.6 + (r["anomaly_score"] - threshold))),
                    "explanation": f"Anomaly: score={r['anomaly_score']:.3f}; signals: {', '.join(signals) if signals else 'isolation score high'}"
                })
        
        return pd.DataFrame(alerts)
    
    def _top_signals(self, row: pd.Series, vendor_series: pd.Series) -> list:
        """Identify top anomaly signals for a transaction."""
        signals = []
        
        # Vendor z-score
        z = ((row["amount"] - vendor_series.mean()) / (vendor_series.std() if vendor_series.std() > 0 else 1.0))
        if abs(z) > 2:
            signals.append(f"vendor_z≈{z:.1f}")
        
        # Over limit
        if row["amount_over_limit"] > 1:
            signals.append(f"over_limit={row['amount_over_limit']:.2f}")
        
        # Odd hours
        if row["hour"] in [0, 1, 2, 3, 4]:
            signals.append(f"odd_hour={row['hour']}")
        
        return signals[:3]
