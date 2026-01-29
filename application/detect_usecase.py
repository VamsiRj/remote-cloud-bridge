# application/detect_usecase.py
"""
Detection use-case orchestration - combining all detection engines.
"""
import pandas as pd
from typing import Tuple

from core.features import build as build_features
from core.anomaly_detector import IsolationForestDetector
from core.rules_engine import evaluate_rules
from core.sod_engine import evaluate_sod
from core.fuse import fuse_alerts
from core.config import DetectionConfig


def detect_compliance_issues(
    txns: pd.DataFrame,
    users: pd.DataFrame,
    policies: list,
    config: DetectionConfig = None
) -> Tuple[pd.DataFrame, pd.Series]:
    """
    Orchestrate the full detection pipeline.
    
    Args:
        txns: Transaction dataframe
        users: User dataframe
        policies: List of policy dictionaries
        config: Detection configuration
        
    Returns:
        Tuple of (alerts_df, anomaly_scores)
    """
    if config is None:
        config = DetectionConfig()
    
    # Feature engineering
    feat_df = build_features(txns)
    
    # Anomaly detection
    detector = IsolationForestDetector(
        contamination=config.iforest_contamination,
        n_estimators=config.iforest_n_estimators,
        random_state=config.iforest_random_state
    )
    detector.fit(feat_df)
    scores = detector.score(feat_df)
    
    # Generate alerts from each engine
    rule_alerts = evaluate_rules(txns, policies) if config.enable_rules else pd.DataFrame()
    sod_alerts = evaluate_sod(txns, users) if config.enable_sod else pd.DataFrame()
    anomaly_alerts = detector.alerts(
        txns, feat_df, scores, percentile=config.ml_percentile
    ) if config.enable_anomaly else pd.DataFrame()
    
    # Fuse all alerts
    fused_alerts = fuse_alerts(rule_alerts, sod_alerts, anomaly_alerts)
    
    return fused_alerts, pd.Series(scores)
