# adapters/rag/keyword_retriever.py
"""
Simple, embedding-free RAG for policies.
This avoids the embed_content quota on free-tier keys.

Approach:
- Load policy entries from policies.yaml
- On search(query): score chunks by keyword overlap (very simple heuristic)
- Return top_k chunks + metadata
"""
import yaml
from typing import List, Tuple, Dict


def load_policy_chunks(yaml_path: str) -> Tuple[List[str], List[Dict]]:
    """Load policy text chunks and metadata from YAML."""
    with open(yaml_path, "r") as f:
        data = yaml.safe_load(f)

    chunks, metas = [], []
    version = data.get("version", "1.0")

    for p in data["policies"]:
        text = f"{p['name']} ({p['policy_id']} v{version}): {p['policy_text']}"
        chunks.append(text)
        metas.append({
            "policy_id": p["policy_id"],
            "name": p["name"],
            "version": version
        })

    return chunks, metas


class PolicyRAG:
    """
    Simplified RAG without embeddings.
    Uses keyword matching instead of cosine similarity.
    Works well for hackathon demos and free-tier Gemini API keys.
    """

    def __init__(self, yaml_path: str = "policies.yaml"):
        """Initialize the RAG with policy data."""
        self.chunks, self.metas = load_policy_chunks(yaml_path)

    def search(self, query: str, top_k: int = 3) -> Tuple[List[str], List[Dict]]:
        """
        Keyword-matching fallback (no embeddings needed).
        Scores chunks by count of overlapping words from the query.
        
        Args:
            query: Search query string
            top_k: Number of top results to return
            
        Returns:
            Tuple of (chunks, metadata) lists
        """
        query_tokens = [t.strip().lower() for t in query.split() if t.strip()]
        ranked = []
        
        for chunk, meta in zip(self.chunks, self.metas):
            score = 0
            c_lower = chunk.lower()
            for word in query_tokens:
                if word in c_lower:
                    score += 1
            ranked.append((score, chunk, meta))

        ranked.sort(key=lambda x: x[0], reverse=True)
        top = ranked[:max(1, top_k)]
        return [t[1] for t in top], [t[2] for t in top]
