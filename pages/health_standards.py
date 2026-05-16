import streamlit as st
import sqlite3
import pandas as pd


st.set_page_config(page_title="Personalized Health Recommendations", layout="wide")
if "logged_in" not in st.session_state or not st.session_state["logged_in"]:
    st.error("You must log in to access this page.")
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
    return conn

conn = get_connection("health_tracker")

def load_health_standards():
    df = pd.read_sql("SELECT * FROM health_standards", conn)
    return df

def parse_age_range(age_range_str):
    parts = age_range_str.replace("‑", "-").split("-")
    return int(parts[0].strip()), int(parts[1].strip())

def find_matching_standard(df, gender, age):
    """Return matching standard as a dictionary or None."""
    df_filtered = df[df["gender"].str.lower() == gender.lower()]
    for _, row in df_filtered.iterrows():
        min_age, max_age = parse_age_range(row["age_range"])
        if min_age <= age <= max_age:
            return row.to_dict()
    return None

def get_user_data(user_id):
    q = "SELECT gender, age, height, weight FROM user WHERE user_id = ?"
    row = conn.execute(q, (user_id,)).fetchone()
    return row if row else None
st.title(f"Personalized Health Recommendations — {username}")

user = get_user_data(user_id)
if not user:
    st.error("User not found.")
    st.stop()

gender, age, height, weight = user
bmi = (weight / (height * height)) * 703
st.subheader("Your Information")
col1, col2 = st.columns(2)
with col1:
    st.write(f"**Gender:** {gender}")
    st.write(f"**Age:** {age}")
with col2:
    st.write(f"**Height:** {height} in")
    st.write(f"**Weight:** {weight} lbs")
st.write(f"**Calculated BMI:** {bmi:.1f}")
df_standards = load_health_standards()
st.subheader("Health Standards Database")
st.dataframe(df_standards)

standard = find_matching_standard(df_standards, gender, age)
if not standard:
    st.error("No matching health standard found for your age and gender.")
    st.stop()
st.subheader("BMI Assessment")
ideal_min = standard["ideal_bmi_min"]
ideal_max = standard["ideal_bmi_max"]

if bmi < ideal_min:
    st.warning(f"Your BMI ({bmi:.1f}) is below the ideal range ({ideal_min}-{ideal_max})")
elif bmi > ideal_max:
    st.error(f"Your BMI ({bmi:.1f}) is above the ideal range ({ideal_min}-{ideal_max})")
else:
    st.success(f"Your BMI ({bmi:.1f}) is within the ideal range ({ideal_min}-{ideal_max})")
st.header("Your Personalized Recommendations")
st.write(f"- **Ideal BMI Range:** {ideal_min} – {ideal_max}")
st.write(f"- **Average Calorie Need:** {standard['avg_calorie_need']} kcal/day")
st.write(f"- **Workout Goal:** {standard['avg_workouts_per_week']} workouts/week")
st.write(f"- **Daily Steps Recommended:** {standard['recommended_steps_per_day']} steps")
st.write(f"- **Recommended Sleep Hours:** {standard['recommended_sleep_hours']} hours")

st.subheader("Health Advice")
st.info(standard["health_advice"])

