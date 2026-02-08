# Hospital Queue Prediction System

This project predicts patient wait times in a hospital setting using a Random Forest regression model. 
It includes a simulation of patient arrivals, a database connector, and a real-time dashboard.

## Overview

The system operates in two main modes:
1.  **Direct Connection Mode**: Simplified mode without Kafka, connecting directly to the source database.
2.  **Kafka Mode**: (Optional) Uses Kafka for event streaming.

## Prerequisites

*   Python 3.8+
*   MySQL Server

## Setup

1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Database Setup**:
    *   Ensure your MySQL server is running.
    *   Copy `db_config.example.py` to `db_config.py`.
    *   Update `db_config.py` with your MySQL credentials.

3.  **Model Training**:
    The trained model (`queue_model.joblib`) is excluded from the repository due to its size. You must train it first:
    ```bash
    python train_model.py
    ```

## Usage (Direct Mode)

1.  **Start the Direct Connector**:
    ```bash
    python direct_db_connector.py hospital_a_config.json
    ```

2.  **Start the Dashboard**:
    ```bash
    streamlit run dashboard.py
    ```

3.  **Simulate Data**:
    ```bash
    python insert_more_data.py
    ```

## Project Structure

*   `dashboard.py`: Streamlit dashboard for visualization.
*   `train_model.py`: Script to train the Random Forest model.
*   `direct_db_connector.py`: Connects to source DB and updates central DB.
*   `simulation.py`: Simulates patient flow.
*   `data_processing.py`: Data cleaning and feature engineering.
