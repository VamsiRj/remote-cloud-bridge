import pandas as pd

def sod_checks(txns: pd.DataFrame, users: pd.DataFrame):
    role_map = users.set_index("user_id")["role"].to_dict()
    alerts = []
    for _, r in txns.iterrows():
        init_role = role_map.get(r["initiator_id"])
        appr_role = role_map.get(r["approver_id"])
        if r["initiator_id"] == r["approver_id"]:
            alerts.append({
                "txn_id": r["txn_id"], "timestamp": r["timestamp"], "type": "SOD",
                "policy_id": "POL-SOD-001", "severity": "Critical", "confidence": 0.95,
                "explanation": f"Self-approval: {r['initiator_id']} with role {init_role} initiated and approved."
            })
        # example forbidden combo
        if init_role == "AP_Clerk" and appr_role == "AP_Clerk":
            alerts.append({
                "txn_id": r["txn_id"], "timestamp": r["timestamp"], "type": "SOD",
                "policy_id": "POL-SOD-002", "severity": "High", "confidence": 0.85,
                "explanation": "SoD conflict: AP_Clerk cannot approve AP_Clerk."
            })
    return pd.DataFrame(alerts)
