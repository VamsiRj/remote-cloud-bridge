# application/explain_usecase.py
"""
Explanation use-case - generating natural language explanations for alerts.
"""
from typing import Dict, List

from adapters.rag.keyword_retriever import PolicyRAG
from adapters.llm.gemini_client import explain_alert_with_policy


def explain_alert(
    alert: Dict,
    txn: Dict,
    rag: PolicyRAG,
    policy_version: str
) -> str:
    """
    Generate a natural language explanation for an alert.
    
    Args:
        alert: Alert dictionary
        txn: Transaction dictionary
        rag: PolicyRAG instance for retrieving relevant policies
        policy_version: Version of policies
        
    Returns:
        Explanation text in markdown format
    """
    # Construct query from alert details
    query = f"{alert['type']} {alert['policy_id']} {alert['explanation']}"
    
    # Retrieve best policy chunks using RAG
    chunks, metas = rag.search(query, top_k=3)
    
    # Get policy metadata
    policy_meta = metas[0] if metas else {
        "policy_id": alert.get("policy_id", "N/A"),
        "name": "N/A",
        "version": policy_version
    }
    
    # Generate explanation using Gemini
    narrative = explain_alert_with_policy(alert, chunks, txn, policy_meta)
    
    return narrative
