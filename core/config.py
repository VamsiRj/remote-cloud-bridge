# core/config.py
"""
Configuration settings for detection engines.
"""
from dataclasses import dataclass


@dataclass
class DetectionConfig:
    """Configuration for the compliance detection pipeline."""
    
    # IsolationForest parameters
    iforest_contamination: float = 0.03
    iforest_n_estimators: int = 200
    iforest_random_state: int = 42
    
    # ML anomaly thresholds
    ml_percentile: int = 97
    
    # Feature toggles
    enable_rules: bool = True
    enable_sod: bool = True
    enable_anomaly: bool = True
