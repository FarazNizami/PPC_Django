# SmartPlant Monitor: Data Model Specs

This catalog lists the entity relations, field schemas, types, and optimization strategies for the **SmartPlant Monitor** platform.

---

## 1. Entity Relation (ER) Diagram

```mermaid
erDiagram
    Plant ||--o{ PlantDivision : owns
    PlantDivision ||--o{ Sensor : monitors
    SensorCategory ||--o{ Sensor : classifies
    Sensor ||--o{ Telemetry : logs
    Sensor ||--o{ SensorThreshold : configures
    SensorThreshold ||--o{ Alarm : references
    Sensor ||--o{ MaintenanceLog : logs
    User ||--o| UserProfile : profile
    User ||--o{ Alarm : acknowledges
    User ||--o{ Notification : receives
```

---

## 2. Table Specifications

### 2.1 Plant Division Tables

#### `Plant`
Represents the integrated industrial facility.
* `id` (AutoField, PK)
* `name` (CharField, max_length=200)
* `location` (CharField, max_length=200)
* `description` (TextField, nullable)
* `created_at` (DateTimeField)

#### `PlantDivision`
Represents localized operational areas (Blast Furnace, Coke Oven, Sinter Plant, etc.).
* `id` (AutoField, PK)
* `plant` (ForeignKey to `Plant`, related_name="divisions")
* `name` (CharField, max_length=200)
* `code` (CharField, max_length=20, unique=True)
* `description` (TextField, nullable)
* `created_at` (DateTimeField)

---

### 2.2 Device & Sensor Configuration Tables

#### `SensorCategory`
Groups sensors by physics parameter and enforces standard measurement units.
* `id` (AutoField, PK)
* `name` (CharField, max_length=100)
* `unit` (CharField, max_length=50)
* `description` (TextField, nullable)

#### `Sensor`
Defines active data loggers/transmitters.
* `sensor_id` (CharField, max_length=100, PK) - e.g. "BF_PRESS_01"
* `name` (CharField, max_length=200)
* `division` (ForeignKey to `PlantDivision`, related_name="sensors")
* `category` (ForeignKey to `SensorCategory`, related_name="sensors")
* `type` (CharField, max_length=50) - Kept for compatibility.
* `unit` (CharField, max_length=50) - Kept for compatibility.
* `location` (CharField, max_length=200)
* `status` (CharField, max_length=50, default="active") - choices: active, maintenance, inactive.
* `description` (TextField, nullable)
* `created_at` (DateTimeField)

#### `SensorThreshold`
Configures limits that trigger warnings or critical plant events.
* `id` (AutoField, PK)
* `sensor` (ForeignKey to `Sensor`, related_name="thresholds")
* `min_value` (FloatField, nullable)
* `max_value` (FloatField, nullable)
* `severity` (CharField, max_length=20) - choices: info, warning, critical.
* `is_active` (BooleanField, default=True)
* `created_at` (DateTimeField)

---

### 2.3 Telemetry & Event Logging Tables

#### `Telemetry`
Stores massive telemetry data points. Highly optimized for insertions.
* `id` (BigAutoField, PK)
* `sensor` (ForeignKey to `Sensor`, related_name="telemetries")
* `value` (FloatField)
* `timestamp` (DateTimeField, db_index=True)
* *Index*: `models.Index(fields=['sensor', '-timestamp'])` (optimizes queries pulling recent division records)

#### `Alarm`
Stores operational anomalies violating sensor thresholds.
* `id` (BigAutoField, PK)
* `sensor` (ForeignKey to `Sensor`, related_name="alarms")
* `value` (FloatField)
* `threshold` (ForeignKey to `SensorThreshold`, nullable)
* `status` (CharField, max_length=20) - choices: active, acknowledged, resolved.
* `triggered_at` (DateTimeField, db_index=True)
* `acknowledged_at` (DateTimeField, nullable)
* `acknowledged_by` (ForeignKey to `User`, nullable)
* `resolved_at` (DateTimeField, nullable)

#### `MaintenanceLog`
Tracks engineer operations performed on hardware devices.
* `id` (AutoField, PK)
* `sensor` (ForeignKey to `Sensor`, related_name="maintenance_logs")
* `performed_by` (ForeignKey to `User`)
* `description` (TextField)
* `performed_at` (DateTimeField)

#### `SystemHealth`
Logs operational telemetry service checks.
* `id` (AutoField, PK)
* `db_status` (CharField)
* `telemetry_service` (CharField)
* `alert_engine` (CharField)
* `api_status` (CharField)
* `bg_tasks` (CharField)
* `timestamp` (DateTimeField, db_index=True)
