import json
import time
import sys
import mysql.connector
from datetime import datetime
from db_manager import DatabaseManager
from predict import predict_wait_time
from train_model import HospitalQueuePredictor

class DirectConnector:
    def __init__(self, config_path):
        self.config = self.load_config(config_path)
        self.state_file = f"{self.config['hospital_id']}_direct_state.json"
        
        # 1. Initialize Central Components (Destination)
        print("Initializing Central Database...")
        self.central_db = DatabaseManager()
        # Ensure DB exists
        self.central_db.init_db() 
        
        # 2. Load AI Model
        print("Loading AI Model...")
        try:
            self.model = HospitalQueuePredictor.load("queue_model.joblib")
            print("Model loaded.")
        except Exception as e:
            print(f"CRITICAL: Could not load model: {e}")
            sys.exit(1)

        # 3. Source State
        self.last_check = self.load_state()
        self.source_conn = None
        
    def load_config(self, path):
        try:
            with open(path, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading config: {e}")
            sys.exit(1)

    def load_state(self):
        try:
            with open(self.state_file, 'r') as f:
                state = json.load(f)
                return state.get('last_check', '2000-01-01 00:00:00')
        except FileNotFoundError:
            return '2000-01-01 00:00:00'

    def save_state(self, timestamp):
        with open(self.state_file, 'w') as f:
            json.dump({'last_check': str(timestamp)}, f)

    def connect_source_db(self):
        try:
            c = self.config['db_config']
            self.source_conn = mysql.connector.connect(
                host=c['host'],
                user=c['user'],
                password=c['password'],
                database=c['database']
            )
            print(f"Connected to Source DB {c['database']}")
        except mysql.connector.Error as err:
            print(f"Error connecting to Source DB: {err}")
            self.source_conn = None

    def map_record(self, row, mapping):
        mapped = {}
        for db_col, target_col in mapping.items():
            if db_col in row:
                val = row[db_col]
                # date conversion
                if isinstance(val, str):
                    # Try parsing if it's a string looking like date
                    try:
                        val = datetime.fromisoformat(val)
                    except:
                        pass
                mapped[target_col] = val
        return mapped

    def run(self):
        print(f"Starting Direct Connector for {self.config['hospital_id']}...")
        print(f"Polling query: {self.config['query']}")
        
        while True:
            try:
                # Reconnect Source if needed
                if self.source_conn is None or not self.source_conn.is_connected():
                    self.connect_source_db()

                if self.source_conn and self.source_conn.is_connected():
                    cursor = self.source_conn.cursor(dictionary=True)
                    cursor.execute(self.config['query'], (self.last_check,))
                    rows = cursor.fetchall()
                    
                    if rows:
                        # process rows
                        max_time = self.last_check
                        
                        active_patients = self.central_db.get_active_patients()
                        queue_length = len(active_patients)
                        contrast_count = sum(1 for r in active_patients if r['modality'] in ['MRI', 'CT'])

                        for row in rows:
                            # 1. Map Raw Data
                            p_data = self.map_record(row, self.config['mapping'])
                            
                            # Ensure we have date object for logic
                            arrival_dt = p_data.get('arrival_time')
                            if not isinstance(arrival_dt, datetime):
                                # fallback or parse
                                if isinstance(arrival_dt, str):
                                    arrival_dt = datetime.fromisoformat(str(arrival_dt))
                                else:
                                    arrival_dt = datetime.now()

                            # 2. Run Prediction (AI)
                            queue_length += 1
                            if p_data.get('modality') in ['MRI', 'CT']:
                                contrast_count += 1
                            
                            age = 45 # Default
                            
                            pred_wait = predict_wait_time(
                                hour=arrival_dt.hour,
                                is_emergency=(p_data['patient_type'] == 'Emergency'),
                                modality=p_data['modality'],
                                department=p_data.get('department', 'General'),
                                staff_on_duty=6,
                                current_queue=queue_length,
                                avg_age=age,
                                contrast_queue=contrast_count,
                                model=self.model
                            )
                            
                            # 3. Enrich & Write to Central DB
                            final_record = {
                                'patient_id': f"{self.config['hospital_id']}_{p_data['patient_id']}",
                                'patient_name': p_data['patient_name'],
                                'arrival_time': arrival_dt,
                                'patient_type': p_data['patient_type'],
                                'modality': p_data['modality'],
                                'department': p_data.get('department', 'General'),
                                'predicted_wait_minutes': pred_wait
                            }
                            
                            self.central_db.add_patient(final_record)
                            # Simple clean log
                            print(f"[{datetime.now().strftime('%H:%M:%S')}] New Patient: {final_record['patient_name']} ({final_record['patient_type']}/{final_record['department']}) -> Est Wait: {pred_wait:.1f}m")
                            
                            # Update max_time for checkpointing
                            check_val = str(p_data['arrival_time'])
                            if check_val > str(max_time):
                                max_time = check_val
                            
                            # Small visual delay to look like streaming
                            time.sleep(0.2)

                        self.last_check = max_time
                        self.save_state(self.last_check)
                        # Removed "Batch Complete" log to feel less batch-y
                    
                    cursor.close()
                else:
                    print("Source DB Disconnected. Retrying...")

            except Exception as e:
                print(f"Error in poll loop: {e}")
                import traceback
                traceback.print_exc()
                self.source_conn = None

            time.sleep(self.config['poll_interval'])

if __name__ == "__main__":
    if len(sys.argv) < 2:
        config_file = "hospital_a_config.json"
    else:
        config_file = sys.argv[1]

    connector = DirectConnector(config_file)
    connector.run()
