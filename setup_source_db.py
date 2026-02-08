import mysql.connector
from db_config import DB_CONFIG
import random
from datetime import datetime, timedelta

# Specific config for Hospital A (Simulation)
SOURCE_DB_CONFIG = DB_CONFIG.copy()
SOURCE_DB_CONFIG['database'] = 'hospital_a_db' 
# Assuming root/password is same as main config for simplicity in this local env

def setup_source_db():
    print("Setting up Hospital A Source Database...")
    
    # 1. Connect to Server (no DB selected yet)
    try:
        conn = mysql.connector.connect(
            host=SOURCE_DB_CONFIG['host'],
            user=SOURCE_DB_CONFIG['user'],
            password=SOURCE_DB_CONFIG['password']
        )
        cursor = conn.cursor()
    except mysql.connector.Error as err:
        print(f"Connection failed: {err}")
        return

    # 2. Create DB
    try:
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {SOURCE_DB_CONFIG['database']}")
        print(f"Database {SOURCE_DB_CONFIG['database']} created/verified.")
        conn.database = SOURCE_DB_CONFIG['database']
        
        # 3. Create Table
        # "SELECT id, name, entered_at, urgency, scan_type FROM local_patients"
        cursor.execute("DROP TABLE IF EXISTS local_patients")
        
        create_table = """
        CREATE TABLE local_patients (
            id INT AUTO_INCREMENT PRIMARY KEY,
            name VARCHAR(100),
            entered_at DATETIME,
            urgency VARCHAR(20),  
            scan_type VARCHAR(20),
            department VARCHAR(50)
        )
        """
        cursor.execute(create_table)
        print("Table local_patients created.")
        
        # 4. Insert Dummy Data
        # Generating some recent data
        names = ["Alice", "Bob", "Charlie", "David", "Eve", "Frank"]
        types = ["Emergency", "Scheduled"]
        scans = ["MRI", "CT", "X-Ray"]
        
        now = datetime.now()
        
        print("Inserting mock data...")
        for i in range(10):
            name = random.choice(names)
            urgency = random.choice(types)
            scan = random.choice(scans)
            # times spread over last hour
            time_offset = random.randint(0, 60)
            entered_at = now - timedelta(minutes=time_offset)
            
            query = "INSERT INTO local_patients (name, entered_at, urgency, scan_type) VALUES (%s, %s, %s, %s)"
            cursor.execute(query, (name, entered_at, urgency, scan))
            
        conn.commit()
        print(f"Inserted 10 mock records.")
        
    except mysql.connector.Error as err:
        print(f"Database Error: {err}")
    finally:
        if cursor: cursor.close()
        if conn: conn.close()

if __name__ == "__main__":
    setup_source_db()
