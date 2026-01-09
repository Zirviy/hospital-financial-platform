"""
Anomaly Detection Page
Detect fraud and unusual patterns in financial data
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from services.anomaly_detector_service import AnomalyDetector


def show():
    st.title("⚠️ Anomaly Detection")
    st.markdown("AI-powered fraud detection and unusual pattern identification")

    if "anomaly_detector" not in st.session_state:
        st.session_state["anomaly_detector"] = AnomalyDetector()

    detector = st.session_state["anomaly_detector"]

    st.info(
        """
🔍 **What This Does**
- Detects unusual expenses that may indicate fraud  
- Identifies sudden revenue changes  
- Flags suspicious cash flow patterns  
- Uses Statistical + IQR + Machine Learning
"""
    )

    tab1, tab2, tab3 = st.tabs(
        ["💰 Expense Anomalies", "📊 Revenue Anomalies", "💵 Cash Flow Anomalies"]
    )

    with tab1:
        expense_tab(detector)

    with tab2:
        revenue_tab(detector)

    with tab3:
        cashflow_tab(detector)


# ------------------ EXPENSE ------------------ #
def expense_tab(detector):
    st.subheader("💰 Expense Anomaly Detection")

    source = st.radio(
        "📥 Select data source",
        [
            "Use extracted Profit & Loss data",
            "Upload Excel manually",
            "PDF (not supported)",
        ],
        key="expense_source",
    )

    # ---- PDF ----
    if source == "PDF (not supported)":
        st.error("❌ PDF cannot be used directly. Please extract P&L or upload Excel.")
        return

    # ---- EXTRACTED P&L ----
    if source == "Use extracted Profit & Loss data":
        if "profit_loss_categorized" not in st.session_state:
            st.warning("⚠️ Profit & Loss not extracted yet.")
            st.info("Go to **Profit & Loss** module first.")
            return

        expense_items = []
        pl_data = st.session_state["profit_loss_categorized"]

        for category, df in pl_data.items():
            if "Expense" in category or "Cost" in category:
                year_cols = [c for c in df.columns if c.startswith("FY")]
                for _, row in df.iterrows():
                    for year in year_cols:
                        amt = row.get(year, 0)
                        if amt > 0:
                            expense_items.append(
                                {
                                    "Item": row.get("Item", "Unknown"),
                                    "Amount": amt,
                                    "Category": category,
                                    "Year": year,
                                }
                            )

        if not expense_items:
            st.info("No expense data found.")
            return

        expense_df = pd.DataFrame(expense_items)

    # ---- EXCEL UPLOAD ----
    else:
        file = st.file_uploader("📤 Upload Expense Excel", type=["xlsx"])
        if not file:
            return

        expense_df = pd.read_excel(file)
        required = {"Item", "Amount", "Category", "Year"}
        if not required.issubset(expense_df.columns):
            st.error("Excel must contain: Item, Amount, Category, Year")
            return

    run_detection(detector, expense_df)


# ------------------ REVENUE ------------------ #
def revenue_tab(detector):
    st.subheader("📊 Revenue Anomaly Detection")

    source = st.radio(
        "📥 Select data source",
        [
            "Use extracted Profit & Loss data",
            "Upload Excel manually",
            "PDF (not supported)",
        ],
        key="revenue_source",
    )

    if source == "PDF (not supported)":
        st.error("❌ PDF not supported directly.")
        return

    if source == "Use extracted Profit & Loss data":
        if "profit_loss_categorized" not in st.session_state:
            st.warning("⚠️ Profit & Loss not extracted yet.")
            return

        revenue_items = []
        pl_data = st.session_state["profit_loss_categorized"]

        for category, df in pl_data.items():
            if "Revenue" in category or "Income" in category:
                year_cols = [c for c in df.columns if c.startswith("FY")]
                for _, row in df.iterrows():
                    for year in year_cols:
                        amt = row.get(year, 0)
                        if amt > 0:
                            revenue_items.append(
                                {
                                    "Item": row.get("Item", "Unknown"),
                                    "Amount": amt,
                                    "Category": category,
                                    "Year": year,
                                }
                            )

        if not revenue_items:
            st.info("No revenue data found.")
            return

        df = pd.DataFrame(revenue_items)

    else:
        file = st.file_uploader("📤 Upload Revenue Excel", type=["xlsx"])
        if not file:
            return
        df = pd.read_excel(file)

    results = detector.detect_revenue_anomalies(df)
    show_simple_results(results)


# ------------------ CASH FLOW ------------------ #
def cashflow_tab(detector):
    st.subheader("💵 Cash Flow Anomaly Detection")

    source = st.radio(
        "📥 Select data source",
        [
            "Use extracted Cash Flow data",
            "Upload Excel manually",
            "PDF (not supported)",
        ],
        key="cashflow_source",
    )

    if source == "PDF (not supported)":
        st.error("❌ PDF not supported directly.")
        return

    if source == "Use extracted Cash Flow data":
        if "cashflow_categorized" not in st.session_state:
            st.warning("⚠️ Cash Flow not extracted yet.")
            return

        items = []
        cf_data = st.session_state["cashflow_categorized"]

        for category, df in cf_data.items():
            year_cols = [c for c in df.columns if c.startswith("FY")]
            for _, row in df.iterrows():
                for year in year_cols:
                    items.append(
                        {
                            "Item": row.get("Item", "Unknown"),
                            "Amount": row.get(year, 0),
                            "Category": category,
                            "Year": year,
                        }
                    )

        df = pd.DataFrame(items)

    else:
        file = st.file_uploader("📤 Upload Cash Flow Excel", type=["xlsx"])
        if not file:
            return
        df = pd.read_excel(file)

    results = detector.detect_cashflow_anomalies(df)
    show_simple_results(results)


# ------------------ SHARED DISPLAY ------------------ #
def run_detection(detector, df):
    if st.button("🔍 Detect Anomalies", type="primary"):
        results = detector.detect_anomalies_in_expenses(df)
        show_detailed_results(results, df)


def show_detailed_results(results, df):
    st.markdown("---")
    st.metric("Total Items", results["total_items"])
    st.metric("Anomalies Found", results["total_anomalies"])

    if results["anomalies"]:
        for a in results["anomalies"]:
            st.warning(f"{a['color']} {a['item']} – ₹{a['amount']:,.0f}\n\n{a['explanation']}")
    else:
        st.success("✅ No anomalies detected")

    fig = go.Figure()
    fig.add_trace(go.Box(y=df["Amount"], boxmean="sd"))
    st.plotly_chart(fig, use_container_width=True)


def show_simple_results(results):
    if results.get("anomalies"):
        for a in results["anomalies"]:
            st.warning(a.get("explanation", "Anomaly detected"))
    else:
        st.success("✅ No anomalies detected")
