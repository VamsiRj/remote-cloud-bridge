import pandas as pd
from .anomaly import engineer_features

def top_signals_simple(row, vendor_series):
    expl = []
    z = ((row["amount"] - vendor_series.mean()) / (vendor_series.std() if vendor_series.std()>0 else 1.0))
    if abs(z) > 2: expl.append(f"vendor_z≈{z:.1f}")
    if row["amount_over_limit"] > 1: expl.append(f"over_limit={row['amount_over_limit']:.2f}")
    if row["hour"] in [0,1,2,3,4]: expl.append(f"odd_hour={row['hour']}")
    return expl[:3]

def fuse(rule_df, sod_df, ml_scores, base_df, ml_percentile=97):
    alerts = []
    if rule_df is not None and not rule_df.empty:
        alerts.extend(rule_df.to_dict("records"))
    if sod_df is not None and not sod_df.empty:
        alerts.extend(sod_df.to_dict("records"))

    feats = engineer_features(base_df)
    feats = feats.assign(anomaly_score=ml_scores)
    thr = float(pd.Series(ml_scores).quantile(ml_percentile/100.0))

    for _, r in feats.iterrows():
        if r["anomaly_score"] >= thr:
            vendor_grp = base_df[base_df["vendor_id"]==r["vendor_id"]]["amount"]
            sig = top_signals_simple(r, vendor_grp)
            alerts.append({
                "txn_id": r["txn_id"], "timestamp": r["timestamp"], "type": "ANOMALY",
                "policy_id": "ML-IFOREST-001", "severity": "Medium",
                "confidence": float(min(0.99, 0.6 + (r["anomaly_score"] - thr))),
                "explanation": f"Anomaly: score={r['anomaly_score']:.3f}; signals: {', '.join(sig) if sig else 'isolation score high'}"
            })

    out = pd.DataFrame(alerts)
    if not out.empty:
        out = out.sort_values(["timestamp","type"])
        out["alert_id"] = [f"A{idx:07d}" for idx in range(len(out))]
        out["status"] = "Open"; out["assignee"] = None; out["resolution"] = None; out["resolved_at"] = None
    return out
