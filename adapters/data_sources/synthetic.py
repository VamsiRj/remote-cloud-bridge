# adapters/data_sources/synthetic.py
"""
Synthetic transaction and user data generator for demos.
"""
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Tuple

np.random.seed(42)


def generate_synthetic_data(n: int = 3000, start_days_ago: int = 7) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Generate synthetic transaction and user data for demonstration.
    
    Args:
        n: Number of transactions to generate
        start_days_ago: How many days back to start generating data
        
    Returns:
        Tuple of (transactions_df, users_df)
    """
    start = datetime.now() - timedelta(days=start_days_ago)
    vendors = [f"V{i:03d}" for i in range(40)]
    users = [f"U{i:03d}" for i in range(80)]
    roles = np.random.choice(
        ["Analyst", "Manager", "Director", "AP_Clerk", "AP_Approver"],
        size=len(users)
    )
    user_df = pd.DataFrame({
        "user_id": users,
        "role": roles,
        "department": "Ops",
        "location": "IN",
        "manager_id": None
    })

    records = []
    for i in range(n):
        ts = start + timedelta(minutes=np.random.randint(0, start_days_ago * 24 * 60))
        vendor = np.random.choice(vendors, p=np.random.dirichlet(np.ones(len(vendors))))
        initiator = np.random.choice(users)
        approver = np.random.choice(users)
        base = np.random.gamma(2, 2500)
        amount = np.round(base + np.random.normal(0, 300), 2)
        txn_type = np.random.choice(
            ["PO", "NONPO", "TRAVEL", "CAPEX"],
            p=[0.5, 0.3, 0.15, 0.05]
        )
        control_bypassed = np.random.rand() < 0.01
        country = np.random.choice(["IN", "US", "GB", "SG"], p=[0.5, 0.25, 0.15, 0.1])
        channel = np.random.choice(["Portal", "Email", "API"], p=[0.7, 0.2, 0.1])
        item_count = np.random.randint(1, 7)
        urgent = np.random.rand() < 0.05
        
        # Role approval limits
        approval_limit_by_role = {
            "Analyst": 5000,
            "Manager": 20000,
            "Director": 50000,
            "AP_Clerk": 0,
            "AP_Approver": 75000
        }
        initiator_role = user_df.loc[user_df.user_id == initiator, "role"].values[0]
        approval_limit = approval_limit_by_role.get(initiator_role, 5000)
        
        # Inject violations occasionally
        if np.random.rand() < 0.02:
            approver = initiator  # self-approval
        if np.random.rand() < 0.03:
            amount = approval_limit * (1.2 + np.random.rand())  # over limit

        records.append([
            f"T{i:06d}",
            ts,
            amount,
            "INR",
            vendor,
            "CC100",
            initiator,
            approver,
            txn_type,
            country,
            channel,
            control_bypassed,
            approval_limit,
            item_count,
            urgent
        ])

    txns = pd.DataFrame(records, columns=[
        "txn_id", "timestamp", "amount", "currency", "vendor_id", "cost_center",
        "initiator_id", "approver_id", "txn_type", "country", "channel",
        "control_bypassed", "approval_limit", "item_count", "is_urgent_flag"
    ])
    txns.sort_values("timestamp", inplace=True)
    return txns, user_df
