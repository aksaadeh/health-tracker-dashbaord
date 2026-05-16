import streamlit as st
import datetime
import sqlite3
import pandas as pd
from contextlib import closing
import datetime

if "logged_in" not in st.session_state or not st.session_state["logged_in"]:
    st.error("You must log in to access this page.")
    st.stop()


@st.cache_resource
def get_conn(path: str = "database/health_tracker.db"):
    return sqlite3.connect(path, check_same_thread=False)

st.sidebar.write(f'You are currently logged in as: {st.session_state["current_user"]}')

if st.sidebar.button("Log out"):
    st.session_state.clear()
    st.switch_page("app.py")


def run_query(query: str, params: tuple = ()): 
    conn = get_conn()
    with closing(conn.cursor()) as cur:
        cur.execute(query, params)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description]
    return pd.DataFrame(rows, columns=cols)


def run_exec(query: str, params: tuple = ()):  
    conn = get_conn()
    with closing(conn.cursor()) as cur:
        cur.execute(query, params)
        conn.commit()

st.set_page_config(page_title="Food Tracking", layout="wide")

st.title("Food Tracking")



user_id = st.session_state["current_id"]
selected_date = datetime.date.today()
st.badge(f"Track Food for {selected_date.strftime('%m/%d/%Y')}")


st.markdown("## Your macros for the day")


totals_df = run_query(
    """
    SELECT 
        SUM(m.servings * f.calories) AS calories,
        SUM(m.servings * f.protien) AS protien,
        SUM(m.servings * f.fat) AS fat,
        SUM(m.servings * f.carbohydrates) AS carbohydrates,
        SUM(m.servings * f.fiber) AS fiber,
        SUM(m.servings * f.sugar) AS sugar
    FROM meal m
    JOIN food_list f ON f.food_id = m.food_id
    WHERE m.user_id = ? AND m.date = ?
    """,
    (int(user_id), selected_date.isoformat()),
)

if not totals_df.empty and not totals_df.isna().all(axis=None):
    t = totals_df.iloc[0]
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Calories", f"{t['calories'] or 0:.0f} kcal")
    m2.metric("Protein", f"{t['protien'] or 0:.1f} g")
    m3.metric("Fat", f"{t['fat'] or 0:.1f} g")
    m4.metric("Carbs", f"{t['carbohydrates'] or 0:.1f} g")
    m5.metric("Fiber / Sugar", f"{(t['fiber'] or 0):.1f} g / {(t['sugar'] or 0):.1f} g")
else:
    t = totals_df.iloc[0]
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Calories", f"{0:.0f} kcal")
    m2.metric("Protein", f"{0:.1f} g")
    m3.metric("Fat", f"{0:.1f} g")
    m4.metric("Carbs", f"{0:.1f} g")
    m5.metric("Fiber / Sugar", "0.0 g / 0.0 g")


log_df = run_query(
    """
    SELECT m.meal_id, m.meal_type, m.servings, f.food_name,
           f.calories, f.protien, f.fat, f.carbohydrates, f.fiber, f.sugar
    FROM meal m
    JOIN food_list f ON f.food_id = m.food_id
    WHERE m.user_id = ? AND m.date = ?
    ORDER BY CASE m.meal_type
               WHEN 'Breakfast' THEN 1
               WHEN 'Lunch' THEN 2
               WHEN 'Dinner' THEN 3
               ELSE 4
             END, m.meal_id
    """,
    (int(user_id), selected_date.isoformat()),
)

if log_df.empty:
    st.write("No meals logged for this date yet.")
else:

    display_df = log_df.copy()
    for col in ["calories", "protien", "fat", "carbohydrates", "fiber", "sugar"]:
        display_df[col] = display_df[col] * display_df["servings"]

    display_df = display_df.rename(
        columns={
            "meal_id": "Meal #",
            "meal_type": "Meal",
            "servings": "Servings",
            "food_name": "Food",
            "protien": "Protein (g)",
            "fat": "Fat (g)",
            "carbohydrates": "Carbs (g)",
            "fiber": "Fiber (g)",
            "sugar": "Sugar (g)",
            "calories": "Calories",
        }
    )

    st.dataframe(
        display_df[[
            "Meal #", "Meal", "Food", "Servings", "Calories",
            "Protein (g)", "Fat (g)", "Carbs (g)", "Fiber (g)", "Sugar (g)"
        ]],
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("#### Remove an entry")
    del_cols = st.columns(min(4, len(display_df)))
    for i, (_, row) in enumerate(display_df.iterrows()):
        col = del_cols[i % len(del_cols)]
        with col:
            if st.button(f"🗑️ Delete #{int(row['Meal #'])}", key=f"del_{int(row['Meal #'])}"):
                run_exec("DELETE FROM meal WHERE meal_id = ? AND user_id = ?", (int(row['Meal #']), int(user_id)))
                st.rerun()


with st.container():
    st.markdown("### Add food to your log")

    
    search_term = st.text_input("Search foods (min 2 chars to filter)", placeholder="e.g., chicken, oatmeal, banana")
    like_param = f"%{search_term.strip()}%" if len(search_term.strip()) >= 2 else "%"


    foods_df = run_query(
        """
        SELECT food_id, food_name, calories, protien, fat, carbohydrates, fiber, sugar
        FROM food_list
        WHERE food_name LIKE ?
        ORDER BY food_name
        LIMIT 300
        """,
        (like_param,),
    )

    def option_label(row):
        return f"{row.food_name} — {row.calories:g} kcal | P {row.protien:g} • F {row.fat:g} • C {row.carbohydrates:g}"

    selection = None
    if not foods_df.empty:

        foods_df["label"] = foods_df.apply(option_label, axis=1)
        
        selected_food_id = st.selectbox(
            "Pick a food",
            options=foods_df["food_id"].tolist(),
            format_func=lambda fid: foods_df.loc[foods_df.food_id == fid, "label"].iloc[0],
            index=0,
            key="food_picker", 
        )
        selection = foods_df.loc[foods_df.food_id == selected_food_id].iloc[0]
    else:
        st.info("No foods found. Try a different search.")

    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        meal_type = st.selectbox("Meal type", ["Breakfast", "Lunch", "Dinner", "Snack"]) 
    with c2:
        servings = st.number_input("Servings", min_value=0.0, value=1.0, step=0.25)
    with c3:
        st.write("")
        st.write("")
        add_btn = st.button("➕ Add to log", type="primary", disabled=selection is None)

    if add_btn and selection is not None:
        
        run_exec(
            """
            INSERT INTO meal (user_id, food_id, meal_type, date, servings)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                int(user_id),
                int(selection.food_id),
                str(meal_type),
                selected_date.isoformat(),
                float(servings),
            ),
        )
        st.success(f"Added {servings:g} × {selection.food_name} to {meal_type}.")
        st.rerun()

with st.expander("Add a custom food to your database"):
    with st.form("custom_food"):
        col1, col2 = st.columns([2,1])
        with col1:
            cf_name = st.text_input("Food name")
        with col2:
            cf_cal = st.number_input("Calories (per 1 serving)", min_value=0.0, step=1.0)
        c1, c2, c3 = st.columns(3)
        with c1:
            cf_p = st.number_input("Protein (g)", min_value=0.0, step=0.1)
        with c2:
            cf_f = st.number_input("Fat (g)", min_value=0.0, step=0.1)
        with c3:
            cf_c = st.number_input("Carbs (g)", min_value=0.0, step=0.1)
        c4, c5 = st.columns(2)
        with c4:
            cf_fiber = st.number_input("Fiber (g)", min_value=0.0, step=0.1)
        with c5:
            cf_sugar = st.number_input("Sugar (g)", min_value=0.0, step=0.1)
        submitted = st.form_submit_button("Save food")
    if submitted:
        try:
            run_exec(
                """
                INSERT INTO food_list (food_name, calories, protien, fat, carbohydrates, fiber, sugar)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cf_name.strip(),
                    float(cf_cal),
                    float(cf_p),
                    float(cf_f),
                    float(cf_c),
                    float(cf_fiber),
                    float(cf_sugar),
                ),
            )
            st.success(f"Saved {cf_name}.")
            st.rerun()
        except sqlite3.IntegrityError:
            st.error("That food name already exists. Try a different name.")

st.markdown("### Per-meal macro breakdown")
breakdown_df = run_query(
    """
    SELECT m.meal_type,
           ROUND(SUM(m.servings * f.calories), 1) AS calories,
           ROUND(SUM(m.servings * f.protien), 1) AS protien,
           ROUND(SUM(m.servings * f.fat), 1) AS fat,
           ROUND(SUM(m.servings * f.carbohydrates), 1) AS carbohydrates,
           ROUND(SUM(m.servings * f.fiber), 1) AS fiber,
           ROUND(SUM(m.servings * f.sugar), 1) AS sugar
    FROM meal m
    JOIN food_list f ON f.food_id = m.food_id
    WHERE m.user_id = ? AND m.date = ?
    GROUP BY m.meal_type
    ORDER BY CASE m.meal_type
               WHEN 'Breakfast' THEN 1
               WHEN 'Lunch' THEN 2
               WHEN 'Dinner' THEN 3
               ELSE 4
             END
    """,
    (int(user_id), selected_date.isoformat()),
)

if not breakdown_df.empty:
    st.dataframe(breakdown_df, use_container_width=True, hide_index=True)
else:
    st.caption("Log some meals to see the breakdown by meal type.")
