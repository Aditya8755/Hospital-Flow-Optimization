# How to Run the Hospital Queue AI Project

This project consists of three main components that need to run simultaneously to simulate a real-time hospital environment.

## 1. Start the Simulation (The Source)
This script acts as the "Hospital Source Database". It:
- Sets up the source database (`hospital_a_db`).
- Generates random patient arrivals with specific departments and modalities.
- Inserts them into the source database.
- Handles patient departures (clean up).

**Command:**
```powershell
python simulation.py
```
*Keep this terminal open.*

---

## 2. Start the AI Connector (The Pipeline)
This script acts as the "Integration Engine". It:
- Polls the Source Database every second.
- Detects new patients.
- Uses the AI Model to predict wait times based on Department/Modality/Time.
- Writes the enriched data to the Central Database.

**Command:**
```powershell
python direct_db_connector.py hospital_a_config.json
```
*Keep this terminal open. You should see "New Patient..." logs streaming in.*

---

## 3. Launch the Dashboard (The User Interface)
This is the frontend for hospital staff. It:
- Visualizes the live queue from the Central Database.
- Shows AI alerts and predictions.
- Allows manual check-ins.

**Command:**
```powershell
streamlit run dashboard.py
```

---

## Summary of Files
*   `simulation.py`: Patient generator & Source DB manager.
*   `direct_db_connector.py`: Data pipeline & AI predictor.
*   `dashboard.py`: Streamlit visualization.
*   `hospital_a_config.json`: Configuration for the connector.
*   `train_model.py`: (Optional) Run this only if you want to retrain the AI model.
