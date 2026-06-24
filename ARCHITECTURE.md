# SmartPlant Monitor: Architecture Design

This document details the software architecture, data flows, background processes, and analytical components of the **SmartPlant Monitor** Industrial IoT Platform.

---

## 1. System Overview

SmartPlant Monitor is built using a decoupled monolithic structure using Django:

```mermaid
graph TD
    Client[Web Frontend: Bootstrap 5 + Chart.js] <--> API[REST API Gateway: Django REST Framework]
    Client <--> Views[Django Views & Templates]
    Views <--> DB[(MySQL Database / ORM)]
    API <--> DB
    Sim[Simulation Daemon: python manage.py run_simulator] --> DB
    AI[AI Assistant Engine] <--> DB
    AI <--> Gemini[Google Gemini LLM API]
```

* **Backend Framework**: Django 6.0 + Django REST Framework (DRF)
* **Database**: MySQL (Relational storage, optimized indexes)
* **Static Assets**: Serves own assets using WhiteNoise Compressed storage.
* **Frontend**: Bootstrap 5, Chart.js (Real-time charts polling at 5s intervals)
* **Background Services**: Simulator worker feeding live telemetric ticks.

---

## 2. Component Design & Responsibilities

### 2.1 Web Frontend & Design System
* **Theme Management**: Persists theme settings (`light` / `dark` modes) in browser LocalStorage. Appends `data-theme` attributes to the HTML element.
* **Live Polling**: AJAX calls retrieve latest readings from `/api/v1/latest-telemetry/` and active alarm states from `/api/v1/alerts/` every 5 seconds, updating gauge values, charts, and alert banners in-place.

### 2.2 Live Simulation Engine (`run_simulator`)
* Spawns an infinite tick loop running every 5 seconds.
* Reads all active `Sensor` records from the database.
* Fluctuates values naturally using division-specific physical boundaries.
* Intermittently introduces plant anomalies (bearing vibrations, tuyere backpressure surges) using a 2% chance check.
* Validates values against active `SensorThreshold` limits.
* Automatically creates `Alarm` records on threshold violation and updates states to `RESOLVED` when parameters return to normal.
* Inserts telemetry logs in transaction blocks using `bulk_create`.

### 2.3 Seeding Engine (`seed_demo_data`)
* Sets up default accounts: `admin`, `engineer`, `operator`, `viewer`.
* Registers the physical `Plant` and 8 `PlantDivision` records.
* Sets up 238 industrial sensors matching targeted layout counts.
* Configures warning and critical thresholds for all sensors.
* Loops through the past 30 days and bulk-creates **514,080 telemetry readings** at 20-minute intervals daily. Optimized with in-memory thresholds caching to prevent N+1 database queries.

### 2.4 AI Plant Assistant (`assistant.py`)
* **Online Mode**: Gathers database details (active alarms, recent telemetry logs), formats a context prompt, and queries the `Gemini-1.5-Flash` LLM to perform advanced root cause analysis.
* **Offline Mode**: If `GEMINI_API_KEY` is missing or API quotas fail, it falls back to a deterministic rule-based analysis engine:
  * **Pressure spikes**: Correlates high blast pressure alarms with blower fan vibration peaks.
  * **Abnormal readings**: Runs statistical standard deviation (Z-Score) analysis to spot outliers.
  * **Plant summary**: Compiles health rating scores and 24h parameter averages.

### 2.5 Health Check Monitoring (`/health/`)
* Exposed public route `/health/` executing `connection.ensure_connection()`.
* Returns HTTP status 200 `OK` if database is connected and responsive, otherwise returns HTTP status 503 if MySQL is offline or disconnected.

---

## 3. Data Flow Operations

### Telemetry Ingestion Flow
```
[Simulator Tick] 
      │
      ▼
[Generate Value] ──► [Evaluate SensorThreshold]
      │                       │
      ▼ (bulk_create)         ├── (Violation) ──► [Create Active Alarm]
[Telemetry Record]            │
                              └── (Healthy)   ──► [Resolve Active Alarm]
```
