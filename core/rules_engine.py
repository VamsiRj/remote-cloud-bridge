# core/rules_engine.py
"""
Rules-based compliance detection engine.
"""
import yaml
import pandas as pd
from typing import Tuple, List, Dict


def load_policies(path: str = "policies.yaml") -> Tuple[List[Dict], str]:
    """Load policies from YAML file."""
    with open(path, "r") as f:
        data = yaml.safe_load(f)
    return data["policies"], data.get("version", "1.0")


def evaluate_rules(txns: pd.DataFrame, policies: List[Dict]) -> pd.DataFrame:
    """
    Evaluate rule-based policies against transactions.
    
    Args:
        txns: Transaction dataframe
        policies: List of policy dictionaries
        
    Returns:
        DataFrame of rule-based alerts
    """
    alerts = []
    txns = txns.copy()
    txns["date"] = txns["timestamp"].dt.date
    daily_sums = txns.groupby(["vendor_id", "date"])["amount"].transform("sum")

    for idx, row in txns.iterrows():
        ctx = row.to_dict()
        ctx["rolling_sum_vendor_day"] = float(daily_sums.loc[idx])
        for p in policies:
            expr = p["rule_expression"]
            triggered = False
            try:
                if "rolling_sum" in expr:
                    triggered = ctx["rolling_sum_vendor_day"] > ctx["approval_limit"]
                else:
                    triggered = eval(expr, {}, ctx)  # safe-ish: context-only
            except Exception:
                triggered = False

            if triggered:
                alerts.append({
                    "txn_id": ctx["txn_id"],
                    "timestamp": ctx["timestamp"],
                    "type": "RULE",
                    "policy_id": p["policy_id"],
                    "severity": p["severity"],
                    "confidence": 0.9,
                    "explanation": f"{p['name']} violated: {expr} | values: amount={ctx['amount']}, approval_limit={ctx['approval_limit']}, initiator={ctx['initiator_id']}, approver={ctx['approver_id']}, vendor={ctx['vendor_id']}, rolling_sum_vendor_day={ctx['rolling_sum_vendor_day']}"
                })
    return pd.DataFrame(alerts)
