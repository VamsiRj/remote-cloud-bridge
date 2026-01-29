# core/fuse.py
"""
Alert fusion - combining multiple detection sources.
"""
import pandas as pd
from typing import Optional


def fuse_alerts(
    rule_alerts: Optional[pd.DataFrame],
    sod_alerts: Optional[pd.DataFrame],
    anomaly_alerts: Optional[pd.DataFrame]
) -> pd.DataFrame:
    """
    Fuse alerts from multiple detection engines.
    
    Args:
        rule_alerts: Alerts from rules engine
        sod_alerts: Alerts from SoD checks
        anomaly_alerts: Alerts from anomaly detection
        
    Returns:
        Unified DataFrame of all alerts with IDs and metadata
    """
    all_alerts = []
    
    if rule_alerts is not None and not rule_alerts.empty:
        all_alerts.extend(rule_alerts.to_dict("records"))
    
    if sod_alerts is not None and not sod_alerts.empty:
        all_alerts.extend(sod_alerts.to_dict("records"))
    
    if anomaly_alerts is not None and not anomaly_alerts.empty:
        all_alerts.extend(anomaly_alerts.to_dict("records"))
    
    if not all_alerts:
        return pd.DataFrame()
    
    out = pd.DataFrame(all_alerts)
    out = out.sort_values(["timestamp", "type"])
    
    # Add alert IDs and status fields
    out["alert_id"] = [f"A{idx:07d}" for idx in range(len(out))]
    out["status"] = "Open"
    out["assignee"] = None
    out["resolution"] = None
    out["resolved_at"] = None
    
    return out
