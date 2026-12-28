"""Personal Expense Tracker. Run with: streamlit run app.py"""
from datetime import date, datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

import database as db

EXPENSE = {"Food": "🍔", "Shopping": "🛍️", "Travel": "✈️", "Bills": "💡",
           "Health": "💊", "Education": "📚", "Entertainment": "🎬",
           "Other": "📦"}
INCOME = {"Salary": "💼", "Freelance": "💻", "Gift": "🎁", "Other": "💰"}
COLORS = ["#7c3aed", "#ec4899", "#f59e0b", "#10b981",
          "#3b82f6", "#ef4444", "#14b8a6", "#94a3b8"]

st.set_page_config(page_title="Expense Tracker", page_icon="💸", layout="wide")
db.init_db()

st.markdown("""
<style>
.hero {background: linear-gradient(120deg, #7c3aed, #ec4899); color: white;
       padding: 22px 28px; border-radius: 18px; margin-bottom: 18px;}
.hero h1 {color: white; margin: 0; padding: 0; font-size: 2rem;}
[data-testid="stMetric"] {background: rgba(124, 58, 237, .08);
       border: 1px solid rgba(124, 58, 237, .25); border-radius: 16px;
       padding: 16px 20px;}
</style>
<div class="hero"><h1>💸 My Expense Tracker</h1>
Track every rupee and see where your money goes.</div>
""", unsafe_allow_html=True)


def money(value):
    return f"-₹{abs(value):,.2f}" if value < 0 else f"₹{value:,.2f}"


def month_name(month):
    return datetime.strptime(month, "%Y-%m").strftime("%B %Y")


if "message" in st.session_state:
    st.toast(st.session_state.pop("message"), icon="✅")

# ---------- Sidebar: add entry and set budget ----------
with st.sidebar:
    st.header("➕ Add entry")
    kind = st.radio("Type", ["Expense", "Income"], horizontal=True)
    icons = EXPENSE if kind == "Expense" else INCOME
    with st.form("add", clear_on_submit=True):
        category = st.selectbox("Category", list(icons),
                                format_func=lambda c: f"{icons[c]} {c}")
        amount = st.number_input("Amount (₹)", min_value=0.0, step=50.0)
        day = st.date_input("Date", date.today(), max_value=date.today())
        note = st.text_input("Note (optional)", max_chars=100)
        if st.form_submit_button("Save", type="primary", width="stretch"):
            if amount > 0:
                db.add_transaction(day, kind, category, amount, note)
                st.session_state.message = f"{kind} of {money(amount)} saved"
                st.rerun()
            else:
                st.error("Enter an amount greater than zero.")

    st.header("🎯 Monthly budget")
    budget = st.number_input("Budget (₹)", min_value=0.0, step=500.0,
                             value=db.get_budget())
    if budget != db.get_budget():
        db.set_budget(budget)

data = db.load_transactions()
if data.empty:
    st.info("👈 Add your first income or expense from the sidebar. "
            "On a phone, tap the arrow at the top left.")
    st.stop()

months = sorted(data["month"].unique(), reverse=True)
month = st.selectbox("📅 Month", months, format_func=month_name)
current = data[data["month"] == month]
income, expense, balance = db.summarize(current)

c1, c2, c3 = st.columns(3)
c1.metric("💰 Income", money(income))
c2.metric("💸 Expenses", money(expense))
c3.metric("🏦 Balance", money(balance))

if budget:
    used = expense / budget
    st.progress(min(used, 1.0), text=f"Budget used: {used:.0%} of {money(budget)}")
    if used > 1:
        st.error(f"🚨 Over budget by {money(expense - budget)}")
    elif used >= 0.8:
        st.warning(f"⚠️ Only {money(budget - expense)} left this month")

charts, history = st.tabs(["📊 Kharcha graphs", "🧾 History"])

with charts:
    totals = db.by_category(current)
    if totals.empty:
        st.info("No expenses in this month.")
    else:
        top = totals.index[0]
        st.success(f"{EXPENSE.get(top, '📦')} Biggest spend: **{top}** "
                   f"({money(totals.iloc[0])})")
        left, right = st.columns(2)
        with left:
            st.subheader("By category")
            fig, ax = plt.subplots(figsize=(5, 5))
            ax.pie(totals, labels=totals.index, colors=COLORS,
                   autopct="%1.0f%%", startangle=90, pctdistance=0.78,
                   wedgeprops={"width": 0.42, "edgecolor": "white"})
            st.pyplot(fig)
            plt.close(fig)
        with right:
            st.subheader("Daily spending")
            daily = (current[current["type"] == "Expense"]
                     .groupby("date")["amount"].sum())
            fig, ax = plt.subplots(figsize=(5, 5))
            ax.bar([d[8:] for d in daily.index], daily, color="#7c3aed")
            ax.set_xlabel("Day of month")
            ax.set_ylabel("Amount (₹)")
            ax.spines[["top", "right"]].set_visible(False)
            st.pyplot(fig)
            plt.close(fig)

    st.subheader("Monthly report")
    report = (data.pivot_table(index="month", columns="type", values="amount",
                               aggfunc="sum", fill_value=0)
              .reindex(columns=["Income", "Expense"], fill_value=0))
    fig, ax = plt.subplots(figsize=(10, 3.5))
    report.tail(12).plot.bar(ax=ax, color=["#10b981", "#ec4899"], rot=0)
    ax.set_xlabel("")
    ax.set_ylabel("Amount (₹)")
    ax.spines[["top", "right"]].set_visible(False)
    st.pyplot(fig)
    plt.close(fig)
    report["Balance"] = report["Income"] - report["Expense"]
    st.dataframe(report.sort_index(ascending=False), width="stretch")

with history:
    search = st.text_input("🔍 Search by category or note")
    view = current
    if search:
        match = (view["category"] + " " + view["note"]).str.contains(
            search, case=False, regex=False)
        view = view[match]
    table = view[["date", "type", "category", "amount", "note"]]
    st.dataframe(table, hide_index=True, width="stretch")
    st.download_button("⬇️ Download CSV", table.to_csv(index=False),
                       file_name=f"expenses_{month}.csv", mime="text/csv")

    with st.expander("🗑️ Delete an entry"):
        labels = {r.id: f"{r.date} | {r.category} | {money(r.amount)} | {r.note}"
                  for r in current.itertuples()}
        row_id = st.selectbox("Entry", list(labels), format_func=labels.get)
        if st.button("Delete"):
            db.delete_transaction(row_id)
            st.session_state.message = "Entry deleted"
            st.rerun()
