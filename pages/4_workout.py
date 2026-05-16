import streamlit as st
import sqlite3
import pandas as pd
from datetime import date, timedelta
from typing import Optional, Dict, Any


st.set_page_config(page_title="Workout Tracker", layout="wide")

if "logged_in" not in st.session_state or not st.session_state["logged_in"]:
    st.error("You must log in to access the Workout Tracker.")
    st.stop()

user_id = st.session_state["current_id"]
username = st.session_state["current_user"]

@st.cache_resource
def get_connection(db_name="health_tracker"):
    try:
        db_path = st.secrets["databases"][db_name]
    except Exception:
        db_path = "./health_tracker.db"
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

conn = get_connection()

MUSCLE_EXERCISES: Dict[str, list] = {
    "Chest": ["Bench Press", "Incline DB Press", "Push-ups", "Chest Fly"],
    "Back": ["Deadlift", "Pull-up", "Bent Over Row", "Lat Pulldown"],
    "Legs": ["Squat", "Leg Press", "Lunge", "Romanian Deadlift"],
    "Arms": ["Bicep Curl", "Tricep Pushdown", "Hammer Curl"],
    "Shoulders": ["Overhead Press", "Lateral Raise", "Front Raise"],
    "Abs": ["Plank", "Crunches", "Hanging Leg Raise"],
    "Full Body": ["Thruster", "Clean and Press", "Kettlebell Swing"]
}

def create_session(user_id:int, session_date: date, muscle_group: str, duration:int, notes: str):
    with conn:
        cur = conn.execute("""
            INSERT INTO workout_sessions (user_id, date, muscle_group, duration_min, notes)
            VALUES (?, ?, ?, ?, ?)
        """, (user_id, session_date.isoformat(), muscle_group, duration, notes))
        return cur.lastrowid

def add_exercise_to_session(session_id:int, exercise_name:str, sets:int, reps:int, weight:float):
    with conn:
        cur = conn.execute("""
            INSERT INTO workout_exercises (session_id, exercise_name, sets, reps, weight)
            VALUES (?, ?, ?, ?, ?)
        """, (session_id, exercise_name, sets, reps, weight))
        return cur.lastrowid

def get_sessions_df(uid:int):
    df = pd.read_sql("""
        SELECT s.session_id, s.user_id, s.date, s.muscle_group, s.duration_min, s.notes,
               e.exercise_id, e.exercise_name, e.sets, e.reps, e.weight
        FROM workout_sessions s
        LEFT JOIN workout_exercises e ON s.session_id = e.session_id
        WHERE s.user_id = ?
        ORDER BY date(s.date) DESC, e.exercise_id
    """, conn, params=(uid,))
    
    if not df.empty:
        df["volume"] = df["sets"] * df["reps"] * df["weight"]
        df['date'] = pd.to_datetime(df['date']).dt.date
    return df

def get_sessions_list(uid:int):
    df = pd.read_sql("""
        SELECT session_id, date, muscle_group 
        FROM workout_sessions 
        WHERE user_id = ? 
        ORDER BY date(date) DESC
    """, conn, params=(uid,))
    if not df.empty:
        df['date'] = pd.to_datetime(df['date']).dt.date
    return df

def last_entry_for_exercise(uid:int, exercise_name:str) -> Optional[Dict[str,Any]]:
    cur = conn.execute("""
        SELECT e.* FROM workout_exercises e
        JOIN workout_sessions s ON s.session_id = e.session_id
        WHERE s.user_id = ? AND e.exercise_name = ?
        ORDER BY e.exercise_id DESC LIMIT 1
    """, (uid, exercise_name))
    row = cur.fetchone()
    return dict(row) if row else None

def calculate_one_rm(weight: float, reps: int) -> Optional[float]:
    if weight <= 0 or reps <= 0:
        return None
    return weight * (1 + reps/30)

def compute_user_metrics(df: pd.DataFrame):
    metrics = {}
    if df.empty:
        return metrics

    ex_df = df.dropna(subset=['exercise_id'])
    metrics['total_sessions'] = df['session_id'].nunique()
    metrics['total_volume'] = ex_df['volume'].sum()
    metrics['avg_duration'] = df[['session_id','duration_min']].drop_duplicates()['duration_min'].mean()
    metrics['top_muscle'] = df[['session_id','muscle_group']].drop_duplicates()['muscle_group'].mode().iat[0]
    return metrics

def get_personal_records(df: pd.DataFrame):
    prs = {}
    if df.empty:
        return prs

    ex_df = df.dropna(subset=['exercise_id']).copy()
    if not ex_df.empty:
        prs['top_weights'] = ex_df.loc[
            ex_df.groupby('exercise_name')['weight'].idxmax().dropna().astype(int)
        ][['exercise_name','weight']].set_index('exercise_name').to_dict()['weight']

        idx = ex_df['volume'].idxmax()
        if pd.notna(idx):
            row = ex_df.loc[int(idx)]
            prs['max_volume'] = {
                'exercise_name': row['exercise_name'],
                'volume': row['volume'],
                'sets': row['sets'],
                'reps': row['reps'],
                'weight': row['weight']
            }

    sess = df[['session_id','date','duration_min']].drop_duplicates()
    if not sess.empty:
        top = sess.sort_values('duration_min', ascending=False).iloc[0]
        prs['longest_session'] = {
            'session_id': int(top['session_id']),
            'date': str(top['date']),
            'duration_min': int(top['duration_min'])
        }

    return prs

def get_streak(uid:int):
    df = pd.read_sql("""
        SELECT DISTINCT date 
        FROM workout_sessions 
        WHERE user_id = ? 
        ORDER BY date(date) DESC
    """, conn, params=(uid,))
    if df.empty:
        return {"current":0, "longest":0}

    df['date'] = pd.to_datetime(df['date']).dt.date
    dates = sorted(df['date'].unique())
    longest = 1
    curr = 1
    for i in range(1, len(dates)):
        if (dates[i] - dates[i-1]).days == 1:
            curr += 1
        else:
            longest = max(longest, curr)
            curr = 1
    longest = max(longest, curr)

    today = date.today()
    s = set(dates)
    current = 0
    d = today
    while d in s:
        current += 1
        d -= timedelta(days=1)

    return {"current": current, "longest": longest}

def delete_session(session_id: int):
    with conn:
        conn.execute("DELETE FROM workout_exercises WHERE session_id = ?", (session_id,))
        conn.execute("DELETE FROM workout_sessions WHERE session_id = ?", (session_id,))

def delete_exercise(exercise_id: int):
    with conn:
        conn.execute("DELETE FROM workout_exercises WHERE exercise_id = ?", (exercise_id,))

tab_log, tab_add, tab_dashboard, tab_history, tab_prs = st.tabs(
    ["Log Workout", "Add Exercises", "Dashboard", "History", "Personal Records"]
)

with tab_log:
    st.header("Log a New Workout Session")
    col1, col2, col3 = st.columns(3)
    with col1:
        session_date = st.date_input("Workout Date", value=date.today())
        muscle_group = st.selectbox("Muscle Group", list(MUSCLE_EXERCISES.keys()))
    with col2:
        duration = st.number_input("Duration (minutes)", min_value=5, value=45)
    with col3:
        notes = st.text_area("Session Notes (optional)", height=80)

    if st.button("Create Workout Session"):
        sid = create_session(user_id, session_date, muscle_group, int(duration), notes)
        st.success(f"Workout session created (session_id: {sid})")

with tab_add:
    st.header("Add Exercises to a Session")
    sessions_df = get_sessions_list(user_id)

    if sessions_df.empty:
        st.info("No sessions yet — create one in the 'Log Workout' tab.")
    else:
        sessions_df['label'] = sessions_df.apply(
            lambda r: f"{r['session_id']} — {r['date']} ({r['muscle_group']})", axis=1
        )
        session_choice = st.selectbox("Select a session", sessions_df['label'])
        session_id = int(session_choice.split(" — ")[0])
        muscle_group_for_session = sessions_df.loc[sessions_df['label'] == session_choice, 'muscle_group'].iat[0]
        suggestions = MUSCLE_EXERCISES.get(muscle_group_for_session, [])

        exercise_name = st.selectbox("Exercise Name", ["-- Custom --"] + suggestions)
        if exercise_name == "-- Custom --":
            exercise_name = st.text_input("Custom Exercise Name", value="")

        last = last_entry_for_exercise(user_id, exercise_name) if exercise_name else None
        sets = st.number_input("Sets", min_value=1, value=int(last['sets']) if last else 3)
        reps = st.number_input("Reps", min_value=1, value=int(last['reps']) if last else 8)
        weight = st.number_input("Weight (lbs)", min_value=0.0, value=float(last['weight']) if last else 45.0)

        if st.button("Add Exercise"):
            if not exercise_name:
                st.error("Exercise name required.")
            else:
                eid = add_exercise_to_session(session_id, exercise_name, int(sets), int(reps), float(weight))
                st.success(f"Added exercise (id: {eid}) — Volume: {sets*reps*weight}")

with tab_dashboard:
    st.header("Workout Dashboard")
    df = get_sessions_df(user_id)
    metrics = compute_user_metrics(df)
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Sessions", metrics.get('total_sessions', 0))
    col2.metric("Total Volume (lbs)", f"{int(metrics.get('total_volume',0)):,}")
    col3.metric("Avg Duration (min)", f"{metrics.get('avg_duration', 0):.1f}")
    col4.metric("Top Muscle Group", metrics.get('top_muscle', "—"))

    st.markdown("---")
    if df.empty:
        st.info("No workout data yet.")
    else:
        ex_df = df.dropna(subset=['exercise_id']).copy()
        st.subheader("Workouts by Muscle Group")
        mg_counts = df[['session_id','muscle_group']].drop_duplicates()['muscle_group'].value_counts()
        st.bar_chart(mg_counts)

        st.subheader("Total Volume per Session")
        vol_by_session = ex_df.groupby('session_id')['volume'].sum().reset_index()
        sess_dates = df[['session_id','date']].drop_duplicates().set_index('session_id')
        vol_by_session['date'] = vol_by_session['session_id'].map(lambda x: sess_dates.loc[x,'date'])
        vol_by_session = vol_by_session.sort_values('date')
        st.line_chart(pd.Series(vol_by_session['volume'].values,
                     index=pd.to_datetime(vol_by_session['date'])))

        st.subheader("Average Weight by Exercise")
        avg_weight = ex_df.groupby('exercise_name')['weight'].mean().sort_values(ascending=False)
        st.bar_chart(avg_weight)

with tab_history:
    st.header("All Sessions & Exercises")
    df_all = get_sessions_df(user_id)

    if df_all.empty:
        st.info("No data yet.")
    else:
        sessions_only = df_all[['session_id','date','muscle_group','duration_min','notes']].drop_duplicates()

       
        with st.expander("Show sessions table"):
            st.subheader("Sessions")
            for _, row in sessions_only.iterrows():
                with st.container():
                    c1, c2 = st.columns([6, 1])
                    with c1:
                        st.write(
                            f"{row['date']} — "
                            f"{row['muscle_group']} — {row['duration_min']} min"
                        )
                    with c2:
                        if st.button("🗑 Delete", key=f"del_sess_{row['session_id']}"):
                            delete_session(row["session_id"])
                            st.warning(f"Session {row['session_id']} deleted.")
                            st.rerun()


        exercises_only = df_all.dropna(subset=['exercise_id'])

        with st.expander("Show exercises table"):
            st.subheader("Exercises")
            for _, row in exercises_only.iterrows():
                with st.container():
                    c1, c2 = st.columns([6, 1])
                    with c1:
                        st.write(
                            f" {row['exercise_name']} — "
                            f"{row['sets']}×{row['reps']} @ {row['weight']} lbs "
                            f"({row['muscle_group']})"
                        )
                    with c2:
                        if st.button("🗑 Delete", key=f"del_ex_{row['exercise_id']}"):
                            delete_exercise(row["exercise_id"])
                            st.warning(f"Exercise {row['exercise_id']} deleted.")
                            st.rerun()


        st.markdown("---")
        st.subheader("Search & Filter")
        col1, col2, col3 = st.columns(3)
        with col1:
            q_ex = st.text_input("Filter by exercise name")
        with col2:
            q_mus = st.selectbox("Filter by muscle group", ["All"] + list(MUSCLE_EXERCISES.keys()))
        with col3:
            days = st.select_slider("Date range (last N days)", options=[7,14,30,90,365], value=90)

        cutoff = date.today() - timedelta(days=days)
        filtered = df_all.copy()
        if q_ex:
            filtered = filtered[filtered['exercise_name'].str.contains(q_ex, case=False, na=False)]
        if q_mus != "All":
            filtered = filtered[filtered['muscle_group'] == q_mus]
        filtered = filtered[filtered['date'] >= cutoff]
        st.dataframe(filtered.sort_values(['date','session_id'], ascending=[False,False]))

with tab_prs:
    st.header("Personal Records (PRs) & Streaks")
    df_pr = get_sessions_df(user_id)

    if df_pr.empty:
        st.info("No data yet.")
    else:
        prs = get_personal_records(df_pr)
        streaks = get_streak(user_id)

        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Top PRs")
            if 'top_weights' in prs:
                for ex, w in prs['top_weights'].items():
                    st.write(f"**{ex}** — {w:.1f} lbs")

            if 'max_volume' in prs:
                mv = prs['max_volume']
                st.write(
                    f"**Highest Volume Set** — {mv['exercise_name']}: "
                    f"{int(mv['volume'])} ({mv['sets']}×{mv['reps']} @ {mv['weight']} lbs)"
                )

            if 'longest_session' in prs:
                ls = prs['longest_session']
                st.write(f"**Longest Session** — {ls['date']} ({ls['duration_min']} min)")

        with col2:
            st.subheader("Streaks")
            st.metric("Current Streak", streaks['current'])
            st.metric("Longest Streak", streaks['longest'])

            st.markdown("---")
            st.subheader("Recent PRs & 1RM")
            ex_df = df_pr.dropna(subset=['exercise_id']).copy()
            ex_df['reps'] = pd.to_numeric(ex_df['reps'], errors='coerce') \
                               .fillna(0).astype(int)
            ex_df['weight'] = pd.to_numeric(ex_df['weight'], errors='coerce') \
                                 .fillna(0)
            ex_df['one_rm'] = ex_df.apply(
                lambda r: calculate_one_rm(r['weight'], r['reps']),
                axis=1
            )
            recent = (
                ex_df.sort_values('exercise_id', ascending=False)
                     .groupby('exercise_name')
                     .head(3)
            )
            st.dataframe(
                recent[['date', 'exercise_name', 'sets', 'reps', 'weight', 'one_rm', 'volume']]
            )

st.sidebar.write(f'You are currently logged in as: {st.session_state["current_user"]}')


if st.sidebar.button("Log out"):
    st.session_state.clear()
    st.switch_page("app.py")



st.sidebar.title("Tips")
st.sidebar.write("""
- Log workouts first.
- Add exercises after creating a session.
- Volume is automatically calculated as sets × reps × weight.
""")



