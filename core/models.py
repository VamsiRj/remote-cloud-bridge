# core/models.py
"""
Core domain models for the AI Compliance Monitoring system.
"""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


class AlertType(Enum):
    """Types of alerts that can be generated."""
    RULE = "RULE"
    SOD = "SOD"
    ANOMALY = "ANOMALY"


@dataclass
class Policy:
    """Represents a compliance policy."""
    policy_id: str
    name: str
    severity: str
    rule_expression: str
    policy_text: str


@dataclass
class Alert:
    """Represents a compliance alert."""
    txn_id: str
    timestamp: datetime
    type: str  # AlertType as string
    policy_id: str
    severity: str
    confidence: float
    explanation: str
    alert_id: Optional[str] = None
    status: str = "Open"
    assignee: Optional[str] = None
    resolution: Optional[str] = None
    resolved_at: Optional[datetime] = None


@dataclass
class Transaction:
    """Represents a financial transaction."""
    txn_id: str
    timestamp: datetime
    amount: float
    currency: str
    vendor_id: str
    cost_center: str
    initiator_id: str
    approver_id: str
    txn_type: str
    country: str
    channel: str
    control_bypassed: bool
    approval_limit: float
    item_count: int
    is_urgent_flag: bool
