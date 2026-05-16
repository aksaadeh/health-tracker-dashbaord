import pandas as pd 
import sqlalchemy as db
import sqlite3


conn = sqlite3.connect("database/health_tracker.db")
curr = conn.cursor()


df = pd.read_csv('food.csv')

#remove uneeded columns
new = df.drop(['Category', 'Category_Detail', 'FDC_ID','Serving_Size', 
        'Vitamin_A_RAE', 'Vitamin_C_mg', 'Vitamin_D_µg', 'Vitamin_B12_µg',
        'Calcium_mg', 'Iron_mg', 'Magnesium_mg', 'Potassium_mg', 'Zinc_mg',
        'Calories_per_gram_Protein'], axis=1)


for index, rows in df.iterrows():
        name = (rows['Food_Item'])
        protien = float(rows['Protein_g_per_100g'])
        calories = float(rows['Calories_per_100g'])
        fat = float(rows['Fat_g_per_100g'])
        carbs = float(rows['Carbs_g_per_100g'])
        fiber = float(rows['Fiber_g_per_100g'])
        sugar = float(rows['Sugar_g_per_100g'])
        

        name = str(name) + str(index) +"1"
        curr.execute('''insert into food_list (food_name, protien, calories, fat, carbohydrates, fiber, sugar)
        values (?,?,?,?,?,?,?)''', (name, protien, calories, fat, carbs, fiber, sugar))

        conn.commit()

print(new.head())

#need to loop through every row, parse columns for info and store as variables, then perfrom insert statement with those variables for every row using sql alchemy

