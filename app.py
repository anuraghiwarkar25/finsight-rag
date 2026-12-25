import json
from pathlib import Path

import streamlit as st

from rag import COMPANIES, ask

COLORS = {"Apple": "#cbd5e1", "Microsoft": "#38bdf8", "Tesla": "#fb7185"}
INFO = {
    "Revenue": "Total sales in the year",
    "Net Income": "Profit after all expenses",
    "Operating Income": "Profit from the main business",
    "Operating Cash Flow": "Cash earned by the main business",
    "Total Assets": "Everything the company owns",
    "Total Liabilities": "Everything the company owes",
}
EXAMPLES = [
    "Why did Tesla's R&D expenses increase in 2024?",
    "Compare Apple and Tesla revenue in 2024",
    "What was Microsoft's net income in 2024?",
]


def make_card(name, values):
    biggest = max(values.values())
    rows = ""
    for company, value in values.items():
        width = value / biggest * 100
        rows += (
            f'<div class="row"><span class="name">{company}</span>'
            f'<span class="value">${value / 1000:,.1f}B</span></div>'
            f'<div class="track"><div class="bar" '
            f'style="width:{width}%; background:{COLORS[company]}"></div></div>'
        )
    return (
        f'<div class="card"><div class="card-title">{name}</div>'
        f'<div class="card-info">{INFO[name]}</div>{rows}</div>'
    )


st.set_page_config(page_title="FinSight", page_icon="📊", layout="wide")
st.html(Path("style.css"))
kpis = json.loads(Path("kpis.json").read_text(encoding="utf-8"))

# Left: sidebar
with st.sidebar:
    st.title("📊 FinSight")
    st.caption("AI assistant for annual reports")
    st.divider()
    st.metric("Companies", len(COMPANIES))
    st.metric("KPIs tracked", len(kpis))

st.title("Investor Dashboard")
st.caption("2024 annual reports, in billions of US dollars")

main, chat = st.columns([2, 1], gap="medium")

# Middle: KPI cards
with main:
    columns = st.columns(2)
    for i, (name, values) in enumerate(kpis.items()):
        columns[i % 2].html(make_card(name, values))

# Right: chat
with chat:
    if "messages" not in st.session_state:
        st.session_state.messages = []

    st.subheader("Ask the reports")
    box = st.container(height=560)
    question = st.chat_input("Ask about revenue, profit, risks...")

    if not st.session_state.messages:
        for example in EXAMPLES:
            if box.button(example, width="stretch"):
                question = example

    if question:
        st.session_state.messages.append(("user", question))
        with box, st.spinner("Reading the reports..."):
            answer = ask(question)
        st.session_state.messages.append(("assistant", answer))
        st.rerun()

    for role, text in st.session_state.messages:
        box.chat_message(role).write(text.replace("$", "\\$"))
