import os
import streamlit as st
import pandas as pd
from dotenv import load_dotenv
load_dotenv(override=True)  # Loads GEMINI_API_KEY from .env if present

from adapters.data_sources.synthetic import generate_synthetic_data
from application.services import ComplianceService

# ---------- Streamlit page config ----------
st.set_page_config(page_title="AI Compliance Monitor (Gemini)", layout="wide")

# ---------- Data loading ----------
@st.cache_data
def load_data():
    # Synthetic data for demo; adjust n/start_days as you like
    txns, users = generate_synthetic_data(n=2500, start_days_ago=5)
    return txns, users

# ---------- Service initialization ----------
@st.cache_resource
def build_service():
    service = ComplianceService("policies.yaml")
    return service

# ---------- Detection pipeline ----------
def run_detection(txns, users, service):
    alerts, scores = service.detect(txns, users)
    return alerts, scores

# ---------- UI ----------
def main():
    st.title("AI‑Powered Compliance Monitoring")
    st.caption("Hybrid detection (Rules + SoD + IsolationForest) + Explanations & policy RAG")

    # Load data & build artifacts
    txns, users = load_data()
    service = build_service()
    alerts, scores = run_detection(txns, users, service)

    # KPIs
    colA, colB, colC = st.columns(3)
    colA.metric("Transactions", len(txns))
    colB.metric("Alerts", 0 if alerts is None or alerts.empty else len(alerts))
    colC.metric("Policy Version", service.policy_version)

    # Transactions
    st.subheader("Transactions (latest 200)")
    st.dataframe(txns.tail(200), height=240)

    # Alerts list & filters
    st.subheader("Alerts")
    sev_filter = st.multiselect("Filter severity", ["Critical","High","Medium","Low"], default=["Critical","High","Medium"])
    type_filter = st.multiselect("Filter type", ["RULE","SOD","ANOMALY"], default=["RULE","SOD","ANOMALY"])
    alerts_view = alerts[(alerts["severity"].isin(sev_filter)) & (alerts["type"].isin(type_filter))] if (alerts is not None and not alerts.empty) else pd.DataFrame()

    if not alerts_view.empty:
        # merge alert table with transaction attributes
        alerts_display = alerts_view.merge(
            txns[["txn_id", "amount", "approval_limit"]],
            on="txn_id",
            how="left"
        )

        st.dataframe(
            alerts_display[
                [
                    "alert_id",
                    "timestamp",
                    "txn_id",
                    "amount",
                    "approval_limit",
                    "type",
                    "severity",
                    "confidence",
                    "explanation",
                ]
            ],
            height=320,
        )
    else:
        st.dataframe(pd.DataFrame(), height=320)

    # Drilldown + Gemini explanation
    st.subheader("Drilldown & Explain")
    if not alerts_view.empty:
        sel = st.selectbox("Select alert", alerts_view["alert_id"])
        arow = alerts_view[alerts_view["alert_id"] == sel].iloc[0]
        txn_row = txns[txns["txn_id"] == arow["txn_id"]].iloc[0].to_dict()

        if st.button("Generate Explanation"):
            with st.spinner("Calling Gemini..."):
                narrative = service.explain(arow.to_dict(), txn_row)
            st.markdown("### Explanation")
            st.write(narrative)

    # Reviewer feedback (simulated)
    st.subheader("Reviewer Feedback")
    if not alerts_view.empty:
        sel2 = st.selectbox("Choose alert to disposition", alerts_view["alert_id"], key="feedback")
        disp = st.radio("Disposition", ["Valid","False Positive"], horizontal=True)
        comment = st.text_input("Comment (optional)")
        if st.button("Save Feedback"):
            # For demo, we just show success; in production, persist to a DB
            st.success(f"Saved: {sel2} → {disp}")

    # Optional: Natural language query section
    # st.markdown("---")
    # st.subheader("(Optional) Natural Language Query on Alerts")
    # nl = st.text_input("e.g., 'show critical SoD violations for vendor V005 in last 3 days'")
    # if st.button("Interpret Query"):
    #     st.info("For hackathon speed, implement a simple keyword parser or route through Gemini with a strict prompt to produce a pandas filter. Keep scope limited for safety.")


if __name__ == "__main__":
    main()
