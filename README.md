# SmartPlant Monitor: Integrated Steel Plant IoT Platform

SmartPlant Monitor is a production-quality, high-performance Industrial IoT (IIoT) monitoring platform simulating a real-world integrated steel plant control center. It integrates real-time telemetry streams, automated threshold monitoring, role-based operations management, and an AI Plant Assistant to diagnose anomalies.

---

## 1. Key Features

* **Real-time Telemetry Processing**: Simulator daemon generates natural operational fluctuations and inserts logs every 5 seconds.
* **8 Plant Division Dashboards**: BLAST FURNACE, STEEL MELTING SHOP, CASTER, MILLS, POWER BLOWING STATION, SINTER PLANT, COKE OVEN, and BY PRODUCT PLANT.
* **Role-Based Access Control (RBAC)**: Supports Admin, Engineer, Operator, and Viewer roles with decorators restricting actions.
* **Smart Alarms & Incident Management**: Operators can acknowledge and resolve live out-of-bounds telemetry alerts.
* **AI Plant Assistant Widget**: Diagnostic assistant query engine powered by Google Gemini with a built-in offline rule-based analytics fallback.
* **Health Check Endpoint**: Public `/health/` monitoring route checking database connectivity.
* **GitHub Actions CI Pipeline**: Automated build and testing workflow run against a containerized MySQL service.
* **Advanced Analytics & Boards**:
  * **Executive Board**: Real-time plant load factors and yearly production/power trends.
  * **Analytics Page**: Volatility standard deviations and alarm frequencies.
  * **Historical Trends**: Plot dense timeseries graphs for 1 Hour, 24 Hours, 7 Days, or 30 Days.
  * **Operational Reports**: Exports Daily, Weekly, Monthly, Alarms, and Sensor Performance logs to CSV.

---

## 2. Technical Stack

* **Backend**: Django 6.0, Django REST Framework (DRF), Gunicorn, WhiteNoise.
* **Database**: MySQL.
* **Frontend**: Vanilla CSS variables Design Tokens, Bootstrap 5, Chart.js.
* **Deployment**: Render-ready, Docker containerized.

---

## 3. Demo Credentials

The database seeding command configures the following access accounts:

| Username | Password | Access Role | Operations Scope |
|---|---|---|---|
| `admin` | `admin123` | **Admin** | Full system rights, database logs management. |
| `engineer` | `engineer123` | **Engineer** | Full CRUD over Sensor tags. Read-only logs. |
| `operator` | `operator123` | **Operator** | Acknowledge and resolve triggered Alarms. |
| `viewer` | `viewer123` | **Viewer** | Read-only access to all dashboards and charts. |

---

## 4. Local Quick Start (Docker Compose)

### Prerequisite:
* Install Docker and Docker Compose.

### Execution:
1. Compile and launch the MySQL and Django services:
   ```bash
   docker-compose up --build
   ```
2. Apply database migrations inside the web container:
   ```bash
   docker-compose exec web python manage.py migrate
   ```
3. Seed baseline telemetry:
   ```bash
   docker-compose exec web python manage.py seed_demo_data
   ```
4. Start the background simulator worker in a separate terminal:
   ```bash
   docker-compose exec web python manage.py run_simulator
   ```
5. Access the portal at `http://localhost:8000/`.

---

## 5. Local Quick Start (Manual Setup)

### Prerequisites
* Python 3.10+
* MySQL Server (ensure a database is created, e.g., `ppc_django`)

### Step 1: Clone and Configure Environment
1. Copy the environment template:
   ```bash
   cp .env.example .env
   ```
2. Configure MySQL credentials in `.env`:
   ```env
   SECRET_KEY=dev-secret-key-123
   DEBUG=True
   DB_NAME=ppc_django
   DB_USER=ppc_user
   DB_PASSWORD=ppc_password
   DB_HOST=127.0.0.1
   DB_PORT=3306
   ```

### Step 2: Establish Virtual Environment & Install Dependencies
```bash
python -m venv venv
# On Windows:
.\venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
```

### Step 3: Run Database Migrations & Seed Data
```bash
python manage.py migrate
python manage.py seed_demo_data
```

### Step 4: Launch background Telemetry Simulator
```bash
python manage.py run_simulator
```

### Step 5: Launch Web Server
```bash
python manage.py runserver
```
* Access the platform at `http://127.0.0.1:8000/`.
