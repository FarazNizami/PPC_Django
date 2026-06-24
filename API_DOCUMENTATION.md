# SmartPlant Monitor: API Documentation

SmartPlant Monitor exposes a production-ready REST API gateway built with **Django REST Framework (DRF)**.

---

## 1. Gateway Overview

* **Base URL**: `/api/v1/`
* **Content Type**: `application/json`
* **Authentication**: Session and Token-based headers.
* **OpenAPI Docs**: `/api/v1/docs/` (Swagger Interactive UI)
* **OpenAPI Schema**: `/api/v1/schema/` (YAML/JSON specs)

---

## 2. API Endpoints

### 2.1 User Accounts Management

#### Register Account
* **Endpoint**: `POST /api/v1/register/`
* **Access**: `AllowAny`
* **Request Body**:
  ```json
  {
    "username": "operator_new",
    "password": "strongpassword123",
    "email": "new_op@smartplant.com"
  }
  ```

#### List Users
* **Endpoint**: `GET /api/v1/users/`
* **Access**: `IsAdmin`
* **Response**: List of registered users, roles, and profiles.

---

### 2.2 Sensors & Telemetry Stream

#### Active Sensors
* **Endpoint**: `GET /api/v1/sensors/`
* **Access**: `IsAuthenticated`
* **Response**: List of registered sensor entities.

#### Latest Telemetry (Division Streams)
* **Endpoint**: `GET /api/v1/latest-telemetry/`
* **Access**: `IsAuthenticated`
* **Description**: Returns the latest reading of all active sensors, grouped by their division code. Used by the division dashboards for polling.
* **Response**:
  ```json
  {
    "bf": {
      "BF_TEMP_01": 1054.22,
      "BF_PRESS_01": 1.42
    },
    "sms": {
      "SMS_TEMP_01": 1580.45,
      "SMS_FLOW_01": 7120.30
    }
  }
  ```

#### Cumulative Telemetry History
* **Endpoint**: `GET /api/v1/telemetry/`
* **Access**: `IsAuthenticated`
* **Response**: Paginated list of telemetry records.

---

### 2.3 Alarms & Incident Management

#### Active Alarms Log
* **Endpoint**: `GET /api/v1/alerts/`
* **Access**: `IsAuthenticated`
* **Response**:
  ```json
  [
    {
      "id": 105,
      "sensor_id": "BF_PRESS_01",
      "sensor_name": "Cold Blast Pressure",
      "value": 1.95,
      "status": "active",
      "severity": "critical",
      "triggered_at": "2026-06-24T12:00:00Z"
    }
  ]
  ```

#### Acknowledge Alarm
* **Endpoint**: `POST /api/v1/alerts/<id>/acknowledge/`
* **Access**: `IsOperatorOrReadOnly` (Operator roles and higher)
* **Response**: Updated Alarm model payload showing `status: acknowledged`.

#### Resolve Alarm
* **Endpoint**: `POST /api/v1/alerts/<id>/resolve/`
* **Access**: `IsOperatorOrReadOnly` (Operator roles and higher)
* **Response**: Updated Alarm model payload showing `status: resolved`.

---

### 2.4 AI Diagnostic Assistant

#### Query AI Assistant
* **Endpoint**: `POST /api/v1/assistant/`
* **Access**: `IsAuthenticated`
* **Request Body**:
  ```json
  {
    "question": "Why did pressure spike?"
  }
  ```
* **Response**:
  ```json
  {
    "response": "### Pressure Spike Analysis Report\n\n* **Event Detected**: Sensor **Cold Blast Pressure (BF_PRESS_01)** spiked to **1.95 bar** at `2026-06-24 12:00:00 UTC`.\n* **Status**: `Active`\n\n**Correlated Sensor Indicators (±15 min window):**\n* ⚠️ **Blower Vibration**: Spiked to a maximum of **4.82 mm/s** (normal is ~1.2 mm/s), indicating severe mechanical loading or aerodynamic surge.\n\n**Diagnostic Conclusion:**\nThe pressure spike was accompanied by high shaft vibration in the turbine blower. This profile suggests aerodynamic compressor surge or tuyere blowback throttling. Recommendation: Check blow-off valve response times."
  }
  ```
