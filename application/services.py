# application/services.py
"""
Compliance service façade - main entry point for the application layer.
"""
import pandas as pd
from typing import Dict, Tuple

from core.rules_engine import load_policies
from core.config import DetectionConfig
from adapters.rag.keyword_retriever import PolicyRAG
from application.detect_usecase import detect_compliance_issues
from application.explain_usecase import explain_alert


class ComplianceService:
    """
    Main service façade for compliance monitoring.
    Wires together all dependencies and exposes high-level operations.
    """
    
    def __init__(
        self,
        policies_path: str = "policies.yaml",
        config: DetectionConfig = None
    ):
        """
        Initialize the compliance service.
        
        Args:
            policies_path: Path to policies YAML file
            config: Detection configuration
        """
        self.policies_path = policies_path
        self.config = config or DetectionConfig()
        
        # Load policies
        self.policies, self.policy_version = load_policies(policies_path)
        
        # Initialize RAG
        self.rag = PolicyRAG(policies_path)
    
    def detect(
        self,
        txns: pd.DataFrame,
        users: pd.DataFrame
    ) -> Tuple[pd.DataFrame, pd.Series]:
        """
        Detect compliance issues in transactions.
        
        Args:
            txns: Transaction dataframe
            users: User dataframe
            
        Returns:
            Tuple of (alerts_df, anomaly_scores)
        """
        return detect_compliance_issues(txns, users, self.policies, self.config)
    
    def explain(
        self,
        alert_row: Dict,
        txn_row: Dict
    ) -> str:
        """
        Generate explanation for an alert.
        
        Args:
            alert_row: Alert dictionary
            txn_row: Transaction dictionary
            
        Returns:
            Explanation text in markdown format
        """
        return explain_alert(alert_row, txn_row, self.rag, self.policy_version)
