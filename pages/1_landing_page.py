import streamlit as st
import sqlite3
import datetime

conn = sqlite3.connect("database/health_tracker.db")
c = conn.cursor()

if "logged_in" not in st.session_state or not st.session_state["logged_in"]:
    st.error("You must be logged in to view this page.")
    st.stop()

st.sidebar.write(f'You are currently logged in as: {st.session_state["current_user"]}')

if st.sidebar.button("Log out"):
    st.session_state.clear()
    st.switch_page("app.py")

username = st.session_state["current_user"]
user_id = st.session_state["current_id"]

today = datetime.date.today()
today_str = today.isoformat() 

st.title("Health Dashboard")
st.subheader(f"Welcome, **{username}**!")
st.badge(f"Today is **{today.strftime('%B %d, %Y')}**.")

st.divider()

c.execute(
    """
    SELECT COUNT(*)
    FROM progress
    WHERE user_id = ?
      AND date = DATE(?)
    """,
    (user_id, today_str),
)
prog_exists = c.fetchone()[0]
if prog_exists == 0: 
    st.warning("You need to log your progress for today.")
    if st.button("Log Progress"): 
        st.switch_page("pages/3_progress.py")
else:    
    st.success("You have logged your progress for today.")

c.execute(
    """
    SELECT COUNT(*)
    FROM meal
    WHERE user_id = ?
      AND date = DATE(?)
    """,
    (user_id, today_str),
)
food_count = c.fetchone()[0]

if food_count == 0:
    st.warning("You haven't logged **any food** for today yet.")
else:
    st.success(f"You have logged **{food_count}** meal(s) for today.")

if st.button("Log Food"):
    st.switch_page("pages/2_food.py") 


c.execute(
    """
    SELECT COUNT(*)
    FROM workout_sessions
    WHERE user_id = ?
      AND date = DATE(?)
    """,
    (user_id, today_str),
)
workout_count = c.fetchone()[0]

if workout_count == 0:
    st.warning("You haven't logged **any workouts** for today yet.")
else:
    st.success(f"You have logged **{workout_count}** workout session(s) for today.")

if st.button("Log Workout"):
    st.switch_page("pages/4_workout.py")

st.divider()



