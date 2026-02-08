# System Architecture: "Kafka-Lite" Approach

Since full Kafka is too heavy for the current hardware, we have implemented a **Polling Architecture** that mimics Kafka's core "Producer-Consumer" pattern using lightweight components.

## Architecture Map

| Kafka Component | Your Project Equivalent | Function |
| :--- | :--- | :--- |
| **Producer** | `simulation.py` | Generates events (Patient Arrivals) and pushes them to a buffer. |
| **Topic / Broker** | `hospital_a_db` (MySQL) | Acts as the persistent buffer/log where events are stored sequentially. |
| **Consumer Group** | `direct_db_connector.py` | Polls the "Topic" (DB), tracks the "Offset" (Timestamp), and processes messages. |
| **Stream Processing** | `predict_wait_time` (In Connector) | Real-time enrichment (AI Prediction) happens on the fly as data flows through. |
| **Sink / Warehouse** | `db_manager.py` (Central DB) | The final destination for processed, enriched data. |

## Diagram

```mermaid
graph LR
    subgraph "Producer Layer"
        Sim[Simulation Script] -- "Inserts (Publish)" --> SourceDB[(Source DB: local_patients)]
    end

    subgraph "Messaging Layer (Virtual Kafka)"
        SourceDB -- "Polled by (Subscribe)" --> Connector[AI Connector]
    end

    subgraph "Consumer Layer"
        Connector -- "Predicts Wait Time" --> AI[AI Model]
        AI -- "Enriched Data" --> Connector
        Connector -- "Writes to" --> CentralDB[(Central DB: patients)]
        CentralDB -- "Reads" --> Dash[Streamlit Dashboard]
    end

    style SourceDB fill:#f9f,stroke:#333,stroke-width:2px
    style Connector fill:#bbf,stroke:#333,stroke-width:2px
```

## How it works "Like Kafka"
1.  **Decoupling**: The *Simulation* doesn't know about the *Dashboard*. It just writes to the DB. If the Connector stops, the Simulation keeps running (buffering data).
2.  **Offset Tracking**: The connector remembers the `last_check` timestamp. If you crash and restart, it picks up exactly where it left off, ensuring no data is lost (just like Kafka Offsets).
3.  **Real-time**: By tuning the poll interval to 1 second, the latency is minimal, providing a near-real-time experience similar to event streaming.
