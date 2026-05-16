
CREATE TABLE IF NOT EXISTS workout_sessions (
    session_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    date DATE NOT NULL DEFAULT (DATE('now')),
    muscle_group TEXT,
    duration_min REAL CHECK(duration_min >= 0),
    notes TEXT,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS workout_exercises (
    exercise_id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    exercise_name TEXT NOT NULL,
    sets INTEGER CHECK(sets >= 0),
    reps INTEGER CHECK(reps >= 0),
    weight REAL CHECK(weight >= 0),
    FOREIGN KEY (session_id) REFERENCES workout_sessions(session_id)
);

CREATE TABLE IF NOT EXISTS progress (
    progress_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    date DATE NOT NULL DEFAULT (DATE('now')),
    weight_lbs REAL CHECK(weight_lbs > 0),
    bmi REAL CHECK(bmi > 0),
    body_fat_percent REAL CHECK(body_fat_percent >= 0),
    comment TEXT,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS health_standards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    age_range TEXT NOT NULL,
    gender TEXT NOT NULL,
    ideal_bmi_min REAL CHECK(ideal_bmi_min > 0),
    ideal_bmi_max REAL CHECK(ideal_bmi_max > 0),
    avg_calorie_need REAL CHECK(avg_calorie_need > 0),
    avg_workouts_per_week INTEGER CHECK(avg_workouts_per_week >= 0),
    recommended_steps_per_day INTEGER CHECK(recommended_steps_per_day >= 0),
    recommended_sleep_hours REAL CHECK(recommended_sleep_hours > 0),
    health_advice TEXT
);


CREATE TABLE IF NOT EXISTS user(
    user_id INTEGER PRIMARY KEY AUTOINCREMENT, 
    username text not null unique, 
    password text not null, 
    age int not null, 
    gender text, 
    height real not null, 
    weight real not null
    );

CREATE TABLE IF NOT EXISTS food_list(
    food_id INTEGER PRIMARY KEY AUTOINCREMENT, 
    food_name text unique, 
    protien real, 
    calories real, 
    fat real, 
    carbohydrates real, 
    fiber real, 
    sugar real
    );

CREATE TABLE IF NOT EXISTS meal(
    meal_id INTEGER PRIMARY KEY AUTOINCREMENT, 
    user_id int not null, 
    food_id int not null, 
    meal_type text not null, 
    date DATE not null default(DATE('now')),
    servings int not null
    );

    
