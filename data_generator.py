import time
import random
import mysql.connector
from db_config import DB_CONFIG
from datetime import datetime

# Specific config for Hospital A (Simulation)
SOURCE_DB_CONFIG = DB_CONFIG.copy()
SOURCE_DB_CONFIG['database'] = 'hospital_a_db'

def generate_patient_data():
    first_names = ["James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael", "Linda", "David", "Elizabeth"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez"]
    
    name = f"{random.choice(first_names)} {random.choice(last_names)}"
    urgency = random.choices(["Emergency", "Scheduled"], weights=[0.2, 0.8])[0]
    
    if urgency == "Emergency":
        scan = random.choice(["MRI", "CT", "X-Ray"])
    else:
        scan = random.choice(["MRI", "CT", "Consultation"])
        
    return name, urgency, scan

def run_generator():
    print("Starting Continuous Patient Generator...")
    print("Press Ctrl+C to stop.")
    
    while True:
        conn = None
        try:
            conn = mysql.connector.connect(**SOURCE_DB_CONFIG)
            cursor = conn.cursor()
            
            name, urgency, scan = generate_patient_data()
            entered_at = datetime.now()
            
            query = "INSERT INTO local_patients (name, entered_at, urgency, scan_type) VALUES (%s, %s, %s, %s)"
            cursor.execute(query, (name, entered_at, urgency, scan))
            conn.commit()
            
            print(f"[Generated] {name} ({urgency}, {scan}) at {entered_at.strftime('%H:%M:%S')}")
            
        except mysql.connector.Error as err:
            print(f"Database Error: {err}")
        except Exception as e:
            print(f"Error: {e}")
        finally:
            if conn and conn.is_connected():
                conn.close()
        
        # Random delay between 2 and 8 seconds
        time.sleep(random.randint(2, 8))

if __name__ == "__main__":
    run_generator()
