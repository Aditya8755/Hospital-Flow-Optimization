import time
import random
import uuid
import mysql.connector
from datetime import datetime
from db_manager import DatabaseManager
from db_config import DB_CONFIG

# Specific config for Hospital A (Source DB)
SOURCE_DB_CONFIG = DB_CONFIG.copy()
SOURCE_DB_CONFIG['database'] = 'hospital_a_db'

def generate_random_patient():
    """Generate random patient attributes."""
    is_emergency = random.random() < 0.2  # 20% emergency
    
    if is_emergency:
        modality = random.choice(['Consultation', 'MRI', 'CT'])
    else:
        # Scheduled usually specific
        modality = random.choices(['Consultation', 'MRI', 'CT'], weights=[0.5, 0.3, 0.2])[0]

    first_names = ["James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael", "Linda", "David", "Elizabeth", "William", "Barbara", "Richard", "Susan", "Joseph", "Jessica", "Thomas", "Sarah", "Charles", "Karen"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin"]

    return {
        'patient_name': f"{random.choice(first_names)} {random.choice(last_names)}",
        'arrival_time': datetime.now(),
        'patient_type': 'Emergency' if is_emergency else 'Scheduled',
        'modality': modality,
        'department': random.choice(['General', 'Thoracic', 'Pediatric', 'Neuro', 'Abdominal', 'Vascular', 'Cardiac', 'MSK'])
    }

def insert_to_source_db(p):
    """Insert the patient into the local hospital database."""
    conn = None
    try:
        conn = mysql.connector.connect(**SOURCE_DB_CONFIG)
        cursor = conn.cursor()
        
        query = "INSERT INTO local_patients (name, entered_at, urgency, scan_type, department) VALUES (%s, %s, %s, %s, %s)"
        cursor.execute(query, (p['patient_name'], p['arrival_time'], p['patient_type'], p['modality'], p['department']))
        conn.commit()
    except Exception as e:
        print(f"Source DB Error: {e}")
    finally:
        if conn and conn.is_connected():
            conn.close()

def run_simulation():
    print("Starting Hybrid Simulation (Robust Mode)...")
    print("1. Arrivals -> Local DB (Every 2-4s)")
    print("2. Departures -> Central DB (Dynamic)")
    print("Press Ctrl+C to stop.")
    
    # 1. Initialize Central DB Connection
    central_db = DatabaseManager()
    central_db.init_db()

    # 2. Simulation State
    last_arrival = time.time()
    current_mode = "NORMAL"
    arrival_interval_range = (3, 6)
    next_arrival_interval = random.randint(3, 6)
    simulation_start = time.time()

    # --- MAIN CRASH-RECOVERY LOOP ---
    while True:
        try:
            # Re-verify DB connection if needed (handled by manager usually, but good to be safe)
            if not central_db:
                 central_db = DatabaseManager()
                 central_db.init_db()

            # --- EVENT LOOP ---
            while True:
                now_ts = time.time()
                elapsed_total = now_ts - simulation_start
                
                # A. Traffic Control (Modes)
                cycle_time = 45 
                phase = int(elapsed_total / cycle_time) % 3
                if phase == 0:
                    current_mode = "NORMAL"
                    arrival_interval_range = (3, 6)
                elif phase == 1:
                    current_mode = "RUSH_HOUR"
                    arrival_interval_range = (1, 2)
                else:
                    current_mode = "QUIET"
                    arrival_interval_range = (8, 12)

                # B. Arrivals
                if now_ts - last_arrival > next_arrival_interval:
                    p = generate_random_patient()
                    insert_to_source_db(p)
                    print(f"[+ {p['arrival_time'].strftime('%H:%M:%S')}] {p['patient_name']} arrived. (Mode: {current_mode})")
                    last_arrival = now_ts
                    next_arrival_interval = random.randint(*arrival_interval_range)

                # C. Status Management (Dynamic Logic: Waiting -> With Doctor -> Completed)
                active_patients = central_db.get_active_patients()
                if active_patients:
                    service_threshold = 8.0 if current_mode == "RUSH_HOUR" else 5.0
                    
                    for p in active_patients:
                        # 1. Check current status
                        current_status = p.get('status', 'WAITING')
                        p_id = p['patient_id']
                        
                        arrival = p['arrival_time']
                        if isinstance(arrival, str):
                            try: arrival = datetime.fromisoformat(arrival)
                            except: continue
                        
                        elapsed_wait = (datetime.now() - arrival).total_seconds() / 60
                        
                        # Add noise based on ID for wait threshold
                        try: noise = int(str(p_id)[-1], 16) * 0.5 if len(str(p_id)) > 0 else 1.0
                        except: noise = 1.0
                        
                        wait_threshold = service_threshold + noise
                        
                        if current_status == 'WAITING':
                            # Transition to WITH_DOCTOR if they've waited long enough
                            if elapsed_wait > wait_threshold:
                                central_db.update_patient_status(p_id, 'WITH_DOCTOR')
                                # We treat 'elapsed_wait_minutes' as the timestamp they entered the doctor's office for tracking duration
                                # Re-purposing the column or tracking start time would be ideal, but for simulation simple hack:
                                # We won't track exact doctor start time in DB schema yet, just random duration check next loop.
                                print(f"[-> {datetime.now().strftime('%H:%M:%S')}] {p['patient_name']} is now WITH DOCTOR.")

                        elif current_status == 'WITH_DOCTOR':
                            # Transition to COMPLETED after 2-4 minutes
                            # Since we don't have a 'doctor_start_time' column, we simulate it by checking total time 
                            # Total Time = Wait Time + Doctor Time. 
                            # So if Total Time > (Wait Threshold + Random(2,4)), they leave.
                            
                            doctor_duration = random.uniform(2.0, 4.0) # User requested 2-4 mins
                            
                            if elapsed_wait > (wait_threshold + doctor_duration):
                                central_db.update_patient_status(p_id, 'COMPLETED')
                                print(f"[- {datetime.now().strftime('%H:%M:%S')}] {p['patient_name']} CHECKED OUT (Dr Time: ~{doctor_duration:.1f}m)")

                time.sleep(1) # Consolidated Heartbeat

        except KeyboardInterrupt:
            print("\nSimulation stopped by user.")
            break
        except Exception as e:
            print(f"\n[CRITICAL ERROR] {e}")
            print("Restarting simulation logic in 5 seconds...")
            time.sleep(5)
            # Force Reconnect
            try:
                central_db = DatabaseManager()
                central_db.init_db()
                print("Database re-initialized.")
            except Exception as e2:
                print(f"Reconnect failed: {e2}")

if __name__ == "__main__":
    run_simulation()
