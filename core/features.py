# core/features.py
"""
Feature engineering for anomaly detection.
"""
import numpy as np
import pandas as pd


def build(txns: pd.DataFrame) -> pd.DataFrame:
    """
    Engineer features for anomaly detection from transaction data.
    
    Args:
        txns: Raw transaction dataframe
        
    Returns:
        DataFrame with engineered features
    """
    df = txns.copy()
    
    # Temporal features
    df["hour"] = df["timestamp"].dt.hour
    df["dow"] = df["timestamp"].dt.dayofweek
    
    # Vendor-relative amount features
    vendor_mean = df.groupby("vendor_id")["amount"].transform("mean")
    vendor_std = df.groupby("vendor_id")["amount"].transform("std").fillna(1.0)
    df["amount_z_vendor"] = (df["amount"] - vendor_mean) / vendor_std
    
    # Approval limit ratio
    df["amount_over_limit"] = df["amount"] / (df["approval_limit"].replace(0, np.nan)).fillna(df["amount"].max())
    
    return df
