from dotenv import load_dotenv
load_dotenv()

import os
import mysql.connector

conn = mysql.connector.connect(
    host=os.getenv("MYSQL_HOST"),
    user=os.getenv("MYSQL_USER"),
    password=os.getenv("MYSQL_PASSWORD"),
    database=os.getenv("MYSQL_DATABASE"),
    port=int(os.getenv("MYSQL_PORT", 3306))
)
cursor = conn.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS products (
        id VARCHAR(20) PRIMARY KEY,
        name VARCHAR(255) NOT NULL,
        category VARCHAR(100),
        subcategory VARCHAR(100),
        price DECIMAL(10,2),
        rating DECIMAL(3,1),
        stock INT,
        brand VARCHAR(100),
        description TEXT
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS orders (
        order_id VARCHAR(20) PRIMARY KEY,
        status VARCHAR(100),
        item VARCHAR(255),
        eta VARCHAR(100),
        customer_id VARCHAR(50)
    )
""")

conn.commit()
print("✅ Tables created successfully!")
cursor.close()
conn.close()