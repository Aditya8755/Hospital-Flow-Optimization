# How to Run the Hospital Queue Prediction System (Simplified Direct Mode)

This guide explains how to start the system using the **Direct Connection** mode (No Kafka).

## Prerequisites
*   Python 3.8+ installed
*   MySQL installed

## Step 1: Start the Direct Connector
This script connects to the Hospital A database, predicts wait times locally, and writes to the Central Database.
```bash
python direct_db_connector.py hospital_a_config.json
```
*Keep this terminal open.*

## Step 2: Start the Dashboard
Launch the Streamlit interface to monitor the system in real-time.
```bash
streamlit run dashboard.py
```
*This will open a web page (usually http://localhost:8501).*

---

## Testing / Simulation
To simulate new patients arriving at Hospital A:
```bash
python insert_more_data.py
```
This adds a record to the source DB. The **Direct Connector** will pick it up immediately.
