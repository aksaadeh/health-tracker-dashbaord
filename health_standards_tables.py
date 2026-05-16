import sqlite3

db_path = "database/health_tracker.db"

data = [
    ("18‑25", "Male",   18.5, 24.9, 2600, 4, 10000, 7.5, "Maintain active lifestyle"),
    ("26‑35", "Male",   18.5, 24.9, 2500, 3, 9500, 7.5, "Moderate exercise and balanced diet"),
    ("36‑45", "Male",   18.5, 25.5, 2400, 3, 9000, 7.5, "Include more cardio and monitor weight"),
    ("46‑55", "Male",   18.5, 26.0, 2300, 3, 8500, 7.5, "Focus on flexibility and light strength training"),
    ("56‑65", "Male",   18.5, 26.5, 2200, 2, 8000, 7.5, "Low‑impact activities recommended"),
    ("66‑75", "Male",   18.5, 27.0, 2100, 2, 7000, 7.5, "Stay active through walking and mobility exercises"),
    ("76‑90", "Male",   18.5, 27.5, 2000, 2, 6000, 7.5, "Light activity to maintain mobility"),
    ("18‑25", "Female", 18.5, 24.9, 2000, 4, 9000, 7.5, "Maintain active lifestyle"),
    ("26‑35", "Female", 18.5, 24.9, 1900, 3, 8500, 7.5, "Moderate exercise and balanced diet"),
    ("36‑45", "Female", 18.5, 25.5, 1800, 3, 8000, 7.5, "Include strength and balance workouts"),
    ("46‑55", "Female", 18.5, 26.0, 1700, 3, 7500, 7.5, "Focus on flexibility and low‑impact exercises"),
    ("56‑65", "Female", 18.5, 26.5, 1600, 2, 7000, 7.5, "Light aerobic activity recommended"),
    ("66‑75", "Female", 18.5, 27.0, 1500, 2, 6500, 7.5, "Daily walking and stretching important"),
    ("76‑90", "Female", 18.5, 27.5, 1400, 2, 6000, 7.5, "Stay active to maintain independence")
]

conn = sqlite3.connect(db_path)
c = conn.cursor()

c.execute("DELETE FROM health_standards")

c.executemany("""
    INSERT INTO health_standards (
        age_range,
        gender,
        ideal_bmi_min,
        ideal_bmi_max,
        avg_calorie_need,
        avg_workouts_per_week,
        recommended_steps_per_day,
        recommended_sleep_hours,
        health_advice
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
""", data)

conn.commit()
conn.close()

print("Health standards data inserted.")

