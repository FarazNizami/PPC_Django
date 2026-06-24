# PROJECT AUDIT: PPC Django Monitoring Dashboard

This document provides a comprehensive audit of the PPC Django project. The audit covers the project structure, features (existing and missing), database models, dependencies, broken components, security vulnerabilities, UI/UX issues, deployment readiness, dead code, refactoring recommendations, and a prioritized action plan.

---

## 1. Project Structure Tree
```text
PPC_Django/
├── django_project/
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── myapp/
│   ├── migrations/
│   │   ├── 0001_initial.py
│   │   └── __init__.py
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── forms.py         <-- (Dead Code: unused)
│   ├── models.py
│   ├── tests.py         <-- (Placeholder: no tests)
│   ├── urls.py
│   └── views.py
├── static/
│   ├── css/
│   │   └── style.css
│   ├── images/
│   │   ├── blastfurnace.png
│   │   ├── boiler.png
│   │   ├── caster.png
│   │   ├── co.png
│   │   ├── login.png
│   │   ├── loginback.jpg
│   │   ├── mills.png
│   │   ├── nmdc.png
│   │   ├── pbs.png
│   │   ├── rmhs.png
│   │   ├── sinter.png
│   │   └── sms.png
│   └── js/
│       └── script.js    <-- (Placeholder: 0 bytes)
├── templates/
│   ├── layout/
│   │   ├── base.html
│   │   ├── footer.html
│   │   ├── header.html   <-- (Dead Code: commented out in base)
│   │   ├── home.html
│   │   └── sidenav.html
│   └── pages/
│       ├── blast_furnace.html
│       ├── login.html
│       └── rmhs.html     <-- (Dead Code: unused)
├── venv/                 <-- (Python virtual environment)
├── manage.py
└── PROJECT_AUDIT.md      <-- (This file)
```

---

## 2. Existing Features
1. **Data Schema for Blast Furnace**: Django models configured in [models.py](file:///d:/Projects/Old/PPC_Django/myapp/models.py) to represent monitoring metrics: pressures, temperatures, flows, weights, and mechanical spray pressures.
2. **Dashboard Data Rendering**: A backend view `blastfurnace` in [views.py](file:///d:/Projects/Old/PPC_Django/myapp/views.py) that retrieves the latest metrics from the database and renders them statically in `blast_furnace.html`.
3. **Django Admin Interface**: Automatic admin site registration in [admin.py](file:///d:/Projects/Old/PPC_Django/myapp/admin.py) for all 5 models to allow manual database entry.
4. **Basic Sidenav Navigation**: Responsive sidebar in [sidenav.html](file:///d:/Projects/Old/PPC_Django/templates/layout/sidenav.html) containing links to multiple factory shop pages (though only Blast Furnace is implemented).
5. **Basic Session Authentication**: Login view handler (`user_login`) in [views.py](file:///d:/Projects/Old/PPC_Django/myapp/views.py) utilizing standard Django auth.

---

## 3. Missing Features
1. **Dynamic / Live Updates (AJAX/WebSockets)**: The dashboard currently relies on manual page reloads. A real-time data update mechanism (polling or WebSockets) is completely missing.
2. **Data Ingestion API / Integration**: No mechanism is defined to ingest sensor data from the plant systems (such as OPC UA, Modbus, MQTT, or CSV imports). Currently, data must be manually typed into the Django Admin.
3. **Access Control Enforcement**: The `home` and `blastfurnace` views are unprotected. Unauthenticated users can access the dashboard simply by navigating directly to `/blast_furnace/` (missing `@login_required` decorators).
4. **Session Management (Logout)**: There is no logout view or logout button anywhere in the application.
5. **Factory Shop Dashboards**: Sidenav links for Steel Melting Shop, Caster, Mills, PBS, Sinter, Coke Oven, and BPP are non-functional (they point to `#` or call a non-existent JS function).

---

## 4. Database Models
The database configuration uses MySQL (`ppc_django` on `localhost:3306`). Five main tables are defined:

1. **`BlastPressure`**:
   - Tracks 26 inputs, including blast pressure, blast flow, temperature, burden levels, moisture, oxygen injection, and differential pressures (top/mid/bottom).
   - Contains a timestamp `created_at` default to `timezone.now`.
2. **`BlastFlow`**:
   - Tracks hot metal temperatures (4 channels) and uptake temperatures (4 channels).
3. **`Temperature`**:
   - Tracks flow rates, pressures, and tank levels across several cooling systems (Tuyere, Stack, Hearth, Secondary, BLT, Heat Load).
4. **`CppPciWeights`**:
   - Tracks feed tanks weights, nitrogen supply pressures, lances on coal, and hot metal production rates.
5. **`Press`**:
   - Tracks Spray Pressure and Hydraulic Pressure.

---

## 5. Dependencies
The virtual environment uses a very minimal set of dependencies:
- **`Django==6.0.6`**: Core web framework.
- **`mysqlclient==2.2.8`**: Database connector for MySQL.
- **`asgiref==3.11.1`**: ASGI server compatibility.
- **`sqlparse==0.5.5`**: SQL parsing.
- **`tzdata==2026.2`**: Timezone support.

> [!WARNING]
> No `requirements.txt` or `pyproject.toml` is present in the workspace root. This is a critical blocker for reproducibility and team onboarding.

---

## 6. Broken Components
1. **JSON Data Endpoint Crash**:
   - The view `get_latest_data` in [views.py](file:///d:/Projects/Old/PPC_Django/myapp/views.py#L28-L40) attempts to serialize raw Django model instances directly into `JsonResponse`:
     ```python
     return JsonResponse({
         'latest_blast_pressure': latest_blast_pressure, # TYPE ERROR!
         ...
     })
     ```
     This will raise `TypeError: Object of type BlastPressure is not JSON serializable` and crash the request.
2. **Missing Endpoint Route**:
   - `get_latest_data` is not registered in [urls.py](file:///d:/Projects/Old/PPC_Django/myapp/urls.py), making it inaccessible.
3. **Broken Login Submission**:
   - The login inputs in [login.html](file:///d:/Projects/Old/PPC_Django/templates/pages/login.html#L70-L77) lack `name` attributes:
     ```html
     <input type="email" class="form-control" placeholder="Email">
     <input type="password" class="form-control" placeholder="Password">
     ```
     Submitting the form results in an empty POST dictionary, causing a `MultiValueDictKeyError` crash in the backend on `request.POST['username']`.
   - The form uses `type="email"` for the username, but the Django default backend expects `username` rather than email.
4. **Broken Sidenav Interactivity**:
   - Sidenav links call `onclick="loadPage('sms.html')"` etc. The `loadPage` function is never defined (since [script.js](file:///d:/Projects/Old/PPC_Django/static/js/script.js) is empty), leading to console JavaScript errors.
5. **Django Configuration Warning**:
   - Dual routing of admin panel: `admin/` is included in both the main URLconf and [myapp/urls.py](file:///d:/Projects/Old/PPC_Django/myapp/urls.py#L8). This triggers:
     `WARNINGS: ?: (urls.W005) URL namespace 'admin' isn't unique.`

---

## 7. Security Issues
1. **Hardcoded Secrets**:
   - The `SECRET_KEY` is hardcoded in [settings.py](file:///d:/Projects/Old/PPC_Django/django_project/settings.py#L25).
2. **Hardcoded Database Credentials**:
   - Cleartext database password `cdac` and user `root` are hardcoded in [settings.py](file:///d:/Projects/Old/PPC_Django/django_project/settings.py#L85-L94).
3. **Exposed Debug Mode**:
   - `DEBUG = True` is enabled, which exposes detailed traceback pages with environmental variables to users in case of runtime crashes.
4. **Permissive CORS configuration**:
   - `CORS_ORIGIN_ALLOW_ALL = True` is enabled without restrictions.
5. **Lack of Authentication Enforcement**:
   - No login protection on views; dashboard pages are completely open to unauthenticated guests.
6. **Missing CSRF & Security Hardening**:
   - No HTTPS redirection configurations. No SSL header options. No security middleware protection enabled for production deployment.

---

## 8. UI Issues
1. **Invalid HTML Syntax and Semantics in `blast_furnace.html`**:
   - Stray `</head> <body>` tags inserted inside the block content ([blast_furnace.html:L7-8](file:///d:/Projects/Old/PPC_Django/templates/pages/blast_furnace.html#L7-L8)), resulting in malformed rendering trees.
   - Missing closing `</div>` tags inside multiple table cells, causing layout shifts.
   - Nested `<td>` tags (e.g. `<td><input...><td>Ton/hr</td></td>` on line 82).
   - Incomplete and mismatched tags, such as `</thead>` closing a `tbody` section (line 188), and unclosed table rows (`<tr>` on line 299 followed by another `<tr>` on line 306).
2. **Editable Inputs for Read-Only Data**:
   - Rendering values in inputs (`<input type="text">`) suggests they can be modified, but there is no update logic or save mechanism. It should be converted to clean, read-only display cards.
3. **Bizarre Styling Decisions**:
   - Inputs are styled with chartreuse text on black background, giving a conflicting, low-contrast retro style in the middle of a Bootstrap card.
4. **Duplicate Table Headers**:
   - Duplicate header row defined inside both `thead` and `tbody` in the Temperature table.
5. **No Message Rendering on Login**:
   - The login view triggers `messages.error(request, 'Invalid login')`, but the template does not contain a block to display these errors, so users are left with no feedback upon login failure.
6. **Data Binding Faults**:
   - The `BlastFlow` model fields `hot_metal_temp` and `uptake_temp` do not exist in the database model, but they are used in the template, rendering empty strings.
   - The `coal_injection_rate` variable is bound to two separate inputs in the template. The model field `coal_injection_rate_ton` is never bound or displayed.

---

## 9. Dead Code, Unused Files, and Duplicate Functionality
1. **Unused Templates**:
   - [rmhs.html](file:///d:/Projects/Old/PPC_Django/templates/pages/rmhs.html): A template exists for "Raw Material Handling System", but there is no associated view, route, or link.
   - [header.html](file:///d:/Projects/Old/PPC_Django/templates/layout/header.html): Commented out in `base.html` and not imported elsewhere.
2. **Unused Form Components**:
   - [forms.py](file:///d:/Projects/Old/PPC_Django/myapp/forms.py): Contains definitions for ModelForms corresponding to all 5 database models, but these forms are never imported or used.
3. **Empty Javascript**:
   - [script.js](file:///d:/Projects/Old/PPC_Django/static/js/script.js) is a 0-byte placeholder.
4. **Duplicate Routes**:
   - Admin route `admin/` is registered twice (once in project configuration, once in the app).

---

## 10. Refactoring Recommendations
1. **Decouple Configurations (Secrets Management)**:
   - Introduce `python-dotenv` and separate development settings from production settings. Move secrets, hosts, and database details to `.env` variables.
2. **Clean Up URLs and Routing**:
   - Remove the duplicate admin URL definition. Establish proper routes for the API endpoint.
3. **Repair HTML Layout Semantics**:
   - Rewrite the base block structures to remove structural tags like `<head>` or `<body>` inside block extensions.
   - Clean up unclosed and mismatched table tags.
4. **Establish API Serialization**:
   - Refactor `get_latest_data` to serialize the model instances before responding. E.g.,
     ```python
     from django.forms.models import model_to_dict
     # ...
     return JsonResponse({
         'latest_blast_pressure': model_to_dict(latest_blast_pressure) if latest_blast_pressure else {},
         # ...
     })
     ```
5. **Implement Polling JavaScript**:
   - Populate `script.js` with an AJAX fetching system (using Fetch API or jQuery) that periodically hits the corrected `/get_latest_data/` API endpoint and updates the DOM elements.
6. **Apply Login Requirements**:
   - Implement authentication check decorators on dashboard views.
   - Build a logout button in the sidenav that links to a logout route.

---

## 11. Deployment Readiness Assessment
The project is **NOT deployment ready**.
Deploying the project in its current state would lead to:
- Critical crash on login due to missing field names.
- Critical crash on any AJAX data retrieval due to the non-serializable Django objects.
- Immediate security warning due to cleartext DB passwords and hardcoded Django Secret Keys.
- Potential browser rendering issues due to broken HTML syntax.
- Loss of functionality for all navigation options outside the Blast Furnace page.

---

## 12. Prioritized Action Plan
Here is a structured sequence from highest to lowest impact:

### Phase 1: Core Functionality & Crashing Bugs (High Impact)
1. **Fix Login Page Form Submission**: Add `name="username"` and `name="password"` fields to `login.html`, and update views to properly authenticate.
2. **Fix JSON API Endpoint**: Correct `get_latest_data` view in `views.py` to serialize database queries to dictionaries before passing them to `JsonResponse`.
3. **URL Route Correction**: Remove the duplicate admin endpoint from `myapp/urls.py` and register the `get_latest_data` endpoint path in its place.
4. **Enforce Authentication & Create Logout**: Restrict views using `@login_required` and add a logout route/button.

### Phase 2: HTML Integrity & Styling (Medium Impact)
5. **Repair `blast_furnace.html` Syntax**: Remove inline body/head blocks, close open tags, fix nested elements, and correct double header rows in the tables.
6. **Correct UI Representation (Inputs to Text)**: Convert inputs in `blast_furnace.html` to styled text spans or card values, as this is a read-only monitoring dashboard. Remove the chartreuse-on-black input styles.
7. **Fix Data Binding Inconsistencies**: Map `coal_injection_rate_ton` to the correct input and add fallback properties for the missing `BlastFlow` attributes.
8. **Render Auth Errors**: Include a alert container in the login page to show Django framework error messages.

### Phase 3: Security & Code Quality (Lower/Refactoring Impact)
9. **Environment Separation**: Implement `python-dotenv` for database credentials, secrets, debug variables, and CORS parameters.
10. **Implement Live Updates**: Add an AJAX polling script in `script.js` to hit the new endpoint every few seconds and refresh values.
11. **Code Cleanup**: Remove `templates/pages/rmhs.html`, `myapp/forms.py` (if not needed), and commented-out headers. Add a proper `requirements.txt` file.

---

## 13. Estimated Effort to Complete
| Tasks | Estimated Time |
| :--- | :--- |
| **Phase 1: Core Bugs & Auth Fixes** | 4 hours |
| **Phase 2: HTML Repair & UI Adjustments** | 5.5 hours |
| **Phase 3: Security & AJAX updates** | 4.5 hours |
| **Testing & Deployment Configurations** | 2 hours |
| **Total Estimated Time** | **16 hours (2 Days)** |
