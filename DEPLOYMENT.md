# SmartPlant Monitor: Deployment Guide

This guide details instructions to deploy the **SmartPlant Monitor** platform using MySQL, WhiteNoise, and containerized Docker environments.

---

## 1. Environment Configuration

SmartPlant Monitor relies on environment variables for secure and production-ready setups. Set these in your `.env` file or PaaS dashboard:

| Variable | Description | Example |
|---|---|---|
| `DEBUG` | Enables/disables debug mode. Set to `False` in production. | `False` |
| `SECRET_KEY` | Django security cryptographic signing key. | `your-secure-production-secret-key` |
| `DB_NAME` | MySQL database name. | `ppc_django` |
| `DB_USER` | MySQL database username. | `ppc_user` |
| `DB_PASSWORD` | MySQL database user password. | `ppc_password` |
| `DB_HOST` | MySQL database server address. | `127.0.0.1` |
| `DB_PORT` | MySQL database server port. | `3306` |
| `ALLOWED_HOSTS` | Allowed domain name hosts separated by commas. | `smartplant-monitor.onrender.com,localhost` |
| `GEMINI_API_KEY` | Optional. Key for Google Gemini LLM Diagnostics. | `AIzaSy...` |

---

## 2. Docker Deployment

The project includes container configurations (`Dockerfile` and `docker-compose.yml`) for localized environments.

### Execution:
1. Compile and launch the containers:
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
4. Access the portal at `http://localhost:8000/`.

---

## 3. Production Deployment on Render (MySQL)

Render hosts SmartPlant Monitor web processes and background simulator workers.

### Step 1: Provision a MySQL Database
SmartPlant Monitor requires a MySQL-compatible database. You can provision:
* Render's MySQL addon partners (like Aiven or TiDB Cloud).
* AWS RDS MySQL instance.
* Copy the connection parameters.

### Step 2: Configure the Web Service
1. Log in to **Render** and click **New > Web Service**.
2. Link your GitHub repository containing the SmartPlant Monitor project.
3. Configure the service settings:
   * **Runtime**: `Python`
   * **Build Command**:
     ```bash
     pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate
     ```
   * **Start Command**:
     ```bash
     gunicorn django_project.wsgi:application
     ```
4. Add the required Environment Variables in the Render Dashboard (refer to Section 1).

### Step 3: Configure the Background Simulator Worker
To run the live simulation engine, provision a separate Render background worker:
1. Click **New > Background Worker**.
2. Link the repository.
3. Configure the worker:
   * **Runtime**: `Python`
   * **Build Command**: `pip install -r requirements.txt`
   * **Start Command**: `python manage.py run_simulator`
4. Add the same Environment Variables (especially the MySQL connection details).

---

## 4. Production Optimizations

### 4.1 Static Files (WhiteNoise)
SmartPlant Monitor is configured to serve its own static assets using **WhiteNoise**. This removes the need for separate Nginx setups or cloud storage (AWS S3) in basic deployments.
* Enforced in [settings.py](file:///d:/Projects/Old/PPC_Django/django_project/settings.py):
  ```python
  MIDDLEWARE = [
      'django.middleware.security.SecurityMiddleware',
      'whitenoise.middleware.WhiteNoiseMiddleware',
      ...
  ]
  STORAGES = {
      "staticfiles": {
          "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
      },
  }
  ```
* During build, `collectstatic` compiles, hashes, and compresses all static files into `staticfiles/` which are served directly by Django with long-term caching headers.

### 4.2 Health Check Endpoint
A public `/health/` URL route is exposed. Monitoring services (like Render's liveness check) can query this endpoint to ensure that both the web application and the underlying MySQL database connection are online.
