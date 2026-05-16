import streamlit as st
import sqlite3
import datetime


def get_conn():
    return sqlite3.connect("database/health_tracker.db", check_same_thread=False)


if "logged_in" in st.session_state and st.session_state["logged_in"]:
    st.switch_page("pages/1_landing_page.py")


@st.dialog("Create account") 
def signup_dialog():
    with st.form("signup_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        gender = st.selectbox("Choose One", ("Male", "Female", "Prefer Not To Say"))
        age = st.number_input("Age", min_value=0, max_value=120, step=1)
        weight = st.number_input("Weight (lbs)", min_value=0.0, step=0.1)
        height = st.number_input("Height (in)", min_value=0.0, step=0.1)
        submitted = st.form_submit_button("Create account")

    if submitted:
        if not username or not password:
            st.error("Username and password are required.")
            return

        conn = get_conn()
        c = conn.cursor()
        try:
            c.execute(
                """
                INSERT INTO user (username, password, age, gender, height, weight)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (username, password, age, gender, height, weight),
            )
            conn.commit()
            st.success("Account created! You can now log in.")
        
            st.session_state["current_user"] = username
            st.rerun()  
        except sqlite3.IntegrityError:
            st.error("That username is already taken. Choose another.")
        finally:
            conn.close()

@st.dialog("Login")
def login_dialog():
    with st.form("Login"): 
        username = st.text_input("Username")
        password = st.text_input("Password")
        submit = st.form_submit_button("Log in")
        
        if submit: 
            conn = get_conn()
            c = conn.cursor()

            c.execute("select user_id, password from user where username = ?", (username,))
            row = c.fetchone()

            if row:
                st.session_state["logged_in"] = True
                st.session_state["current_user"] = username
                st.session_state["current_id"] = row[0]
                st.success("Login Successfull")
                st.rerun()
            else: 
                st.error("invalid credentials")


st.set_page_config(
    page_title="Health Tracker App",
    layout="centered",
)

st.title("Welcome to the Health Tracker App")
st.write("""
This app helps you track your daily fitness progress, workouts, and nutrition data.  
Use the sidebar on the left to navigate between pages:
- **Login/Register** to get started  
- **Nutrition** to log your meals and calories  
- **Workouts** to record your exercises  
- **Progress** to visualize your improvement  
- **Recommendations** for personalized health insights
""")

st.info("👉 Go to the **Login** page to start using the app.")

if st.button("Login"): 
    login_dialog()

if st.button("Create Account"): 
    signup_dialog()

