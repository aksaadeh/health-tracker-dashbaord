import streamlit as st
import sqlite3
import pandas as pd
from datetime import date as dt



st.set_page_config(page_title="Progress Tracker", layout="wide")
if "logged_in" not in st.session_state or not st.session_state["logged_in"]:
    st.error("You must log in to access the Progress Tracker.")
    st.stop()

    
st.sidebar.write(f'You are currently logged in as: {st.session_state["current_user"]}')

if st.sidebar.button("Log out"):
    st.session_state.clear()
    st.switch_page("app.py")


user_id = st.session_state["current_id"]
username = st.session_state["current_user"]

@st.cache_resource
def get_connection(db_name="health_tracker"):
    db_path = st.secrets["databases"][db_name]
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

conn = get_connection("health_tracker")
c = conn.cursor()
st.title("Progress Tracker")

st.header("Log Your Body Progress")

progress_date = st.date_input("Date", value=dt.today(), max_value=dt.today())
weight = st.number_input("Weight (lbs)", min_value=30.0, max_value=1000.0, step=0.1)
bmi = st.number_input("BMI", min_value=10.0, max_value=100.0, step=0.1)
body_fat = st.number_input("Body Fat (%)", min_value=0.0, max_value=100.0, step=0.1)
comment = st.text_area("Comment (optional)")

if st.button("Add Progress Entry"):
    existing = c.execute(
        "SELECT 1 FROM progress WHERE user_id=? AND date=?",
        (user_id, progress_date)
    ).fetchone()
    
    if existing:
        st.warning("You already have a progress entry for this date.")
    else:
        c.execute("""
            INSERT INTO progress (user_id, date, weight_lbs, bmi, body_fat_percent, comment)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (user_id, progress_date, weight, bmi, body_fat, comment))
        conn.commit()
        st.success("Progress entry added successfully!")

st.header("Your Progress Over Time")

df_progress = pd.read_sql(
    """
    SELECT date, weight_lbs, bmi, body_fat_percent, comment
    FROM progress
    WHERE user_id = ?
    ORDER BY date ASC
    """,
    conn, params=(user_id,)
)

if not df_progress.empty:
    st.subheader("Recent Progress Entries")
    st.dataframe(df_progress.sort_values("date", ascending=False))

    st.subheader("Weight Progress")
    st.line_chart(df_progress.set_index("date")["weight_lbs"])
    st.subheader("BMI Progress")
    st.line_chart(df_progress.set_index("date")["bmi"])
    st.subheader("Body Fat Percentage Over Time")
    st.line_chart(df_progress.set_index("date")["body_fat_percent"])

else:
    st.info("No progress data yet — start by logging your first entry!")
