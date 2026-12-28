"""SQLite storage and Pandas calculations."""
import sqlite3
from contextlib import closing

import pandas as pd

DB_PATH = "expenses.db"


def _run(sql, params=(), path=DB_PATH):
    with closing(sqlite3.connect(path)) as conn, conn:
        return conn.execute(sql, params).fetchall()


def init_db(path=DB_PATH):
    _run("""CREATE TABLE IF NOT EXISTS transactions (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                date     TEXT NOT NULL,
                type     TEXT NOT NULL CHECK (type IN ('Income', 'Expense')),
                category TEXT NOT NULL,
                amount   REAL NOT NULL CHECK (amount > 0),
                note     TEXT NOT NULL DEFAULT '')""", path=path)
    _run("""CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY, value REAL NOT NULL)""", path=path)


def add_transaction(date, kind, category, amount, note="", path=DB_PATH):
    _run("INSERT INTO transactions (date, type, category, amount, note) "
         "VALUES (?, ?, ?, ?, ?)",
         (str(date), kind, category, float(amount), note.strip()), path)


def delete_transaction(row_id, path=DB_PATH):
    _run("DELETE FROM transactions WHERE id = ?", (int(row_id),), path)


def load_transactions(path=DB_PATH):
    with closing(sqlite3.connect(path)) as conn:
        df = pd.read_sql_query(
            "SELECT * FROM transactions ORDER BY date DESC, id DESC", conn)
    df["month"] = df["date"].str[:7]
    return df


def get_budget(path=DB_PATH):
    rows = _run("SELECT value FROM settings WHERE key = 'budget'", path=path)
    return rows[0][0] if rows else 0.0


def set_budget(value, path=DB_PATH):
    _run("INSERT OR REPLACE INTO settings VALUES ('budget', ?)",
         (float(value),), path)


def summarize(df):
    """Return total income, total expense and balance."""
    income = df.loc[df["type"] == "Income", "amount"].sum()
    expense = df.loc[df["type"] == "Expense", "amount"].sum()
    return float(income), float(expense), float(income - expense)


def by_category(df):
    spent = df[df["type"] == "Expense"]
    return spent.groupby("category")["amount"].sum().sort_values(ascending=False)
