# ENSOpy — Climate Intelligence Platform

Track **El Niño & La Niña** in real time. Live weather APIs, ONI time series,
and an interactive geospatial map — all in one Django application.

---

## Quick Start in VS Code (5 steps)

### Step 1 — Open the project folder

1. Open **VS Code**
2. Click **File → Open Folder…**
3. Select the **ENSOpy** folder (the one containing `manage.py`)
4. VS Code will open with the project root visible in the Explorer panel

---

### Step 2 — Create a virtual environment

Open the **integrated terminal** in VS Code:
- Press **`` Ctrl+` ``** (Windows/Linux) or **`` ⌃` ``** (Mac)
- Or go to **Terminal → New Terminal**

Then run:

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Mac / Linux
python3 -m venv venv
source venv/bin/activate
```

You should see **(venv)** appear at the start of the terminal prompt.

---

### Step 3 — Install dependencies

With the virtual environment active, run:

```bash
pip install -r requirements.txt
```

This installs Django, requests, and python-dotenv. Takes ~30 seconds.

---

### Step 4 — Set up environment variables (optional but recommended)

Copy the example file:

```bash
# Windows
copy .env.example .env

# Mac / Linux
cp .env.example .env
```

Open `.env` in VS Code and fill in:

```
DJANGO_SECRET_KEY=any-long-random-string-here
DEBUG=True
OPENWEATHER_API_KEY=          ← leave blank OR paste your free key
```

> **Free weather data works without any API key** (uses Open-Meteo).
> Add an OpenWeatherMap key to unlock city search, 5-day forecasts, and
> geocoding. Get a free key at https://openweathermap.org/api

---

### Step 5 — Run the database migration and start the server

```bash
python manage.py migrate
python manage.py runserver
```

Open your browser and go to:

```
http://127.0.0.1:8000
```

You will be redirected to the login page. **Create an account**, add your
OpenWeatherMap API key during registration or later in your profile, then
explore the platform.

---

## Run with One Click (VS Code Debug Panel)

The `.vscode/launch.json` file is already configured. To use it:

1. Press **F5** or click the **Run and Debug** icon in the sidebar (▷)
2. Select **"Run ENSOpy Server"** from the dropdown
3. Click the green **▷ Play** button

The server starts on port 8000. To run migrations first, select
**"Run Migrations"** from the same dropdown.

---

## Project Structure

```
ENSOpy/
│
├── manage.py                   ← Django entry point
├── requirements.txt            ← Python dependencies
├── .env.example                ← Copy to .env and configure
├── .gitignore
│
├── .vscode/
│   ├── launch.json             ← VS Code run configurations (F5)
│   └── extensions.json         ← Recommended VS Code extensions
│
├── weather_project/            ← Django project settings
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── weather_app/                ← Main Django application
│   ├── models.py               ← User + UserAPIKey database models
│   ├── views.py                ← All page and API views
│   ├── forms.py                ← Login, Register, APIKey forms
│   ├── urls.py                 ← URL routing
│   └── templates/
│       └── weather_app/
│           ├── base.html       ← Shared navigation & styles
│           ├── index.html      ← Dashboard (ONI chart, ENSO summary)
│           ├── map.html        ← Interactive geospatial map
│           ├── enso_detail.html← Deep ENSO analysis page
│           └── auth/
│               ├── login.html     ← Sign-in page
│               ├── register.html  ← 3-step registration wizard
│               └── profile.html   ← API key management dashboard
│
└── enso_lib/                   ← Python climate data library
    ├── __init__.py
    ├── client.py               ← WeatherClient (Open-Meteo + OpenWeatherMap)
    ├── enso.py                 ← ENSOAnalyzer (ONI, phase detection, impacts)
    ├── models.py               ← WeatherData, ENSOIndex dataclasses
    └── exceptions.py           ← Custom exceptions
```

---

## Pages & URLs

| URL | Description |
|-----|-------------|
| `/login/` | Sign-in page (redirected here if not logged in) |
| `/register/` | 3-step account creation with optional API key |
| `/logout/` | Signs out and returns to login |
| `/profile/` | Add/manage API keys, update profile |
| `/` | Dashboard — ENSO phase, ONI chart, historical events |
| `/map/` | Geospatial Leaflet map — click any location for weather |
| `/enso/` | Full ENSO analysis — ONI series, trends, impact regions |

## API Endpoints (all require login)

| Endpoint | Description |
|----------|-------------|
| `GET /api/enso/summary/` | Current phase, ONI value, outlook |
| `GET /api/enso/oni-series/?year_start=2020` | Monthly ONI time series |
| `GET /api/weather/current/?lat=13.08&lon=80.27` | Current weather (free) |
| `GET /api/weather/forecast/?lat=13.08&lon=80.27` | 5-day forecast (OWM key required) |
| `GET /api/enso/regional-impacts/?lat=13.08&lon=80.27` | ENSO teleconnection impacts |
| `GET /api/enso/sst-grid/` | Sea surface temps in Niño 3.4 region |
| `GET /api/geocode/?city=Chennai` | City geocoding (OWM key required) |

---

## API Keys Explained

Each registered user can store their own API keys in their profile. The app
resolves the active key in this order:

1. **Session-pinned key** — the one the user clicked "Use This" on
2. **First active OWM key** — auto-selected from the user's stored keys
3. **Server `.env` key** — `OPENWEATHER_API_KEY` fallback for admins

### Where to get free keys

| Service | Free tier | Link |
|---------|-----------|------|
| **Open-Meteo** | ✅ No key needed | https://open-meteo.com |
| **OpenWeatherMap** | ✅ 1,000 calls/day | https://openweathermap.org/api |
| **NOAA CDO** | ✅ Free token | https://www.ncdc.noaa.gov/cdo-web/token |

---

## Troubleshooting

**`ModuleNotFoundError: No module named 'django'`**
→ Your virtual environment is not active. Run `venv\Scripts\activate` (Windows)
or `source venv/bin/activate` (Mac/Linux) then try again.

**`django.db.utils.OperationalError: no such table`**
→ You haven't run migrations yet. Run `python manage.py migrate`

**Login page shows but weather data fails**
→ This is normal without an internet connection. Open-Meteo requires internet
access. The ENSO analysis works fully offline.

**Port 8000 already in use**
→ Run on a different port: `python manage.py runserver 8080`
then open `http://127.0.0.1:8080`

---

## Using the enso_lib in Your Own Scripts

```python
from enso_lib.client import WeatherClient
from enso_lib.enso import ENSOAnalyzer

# Current weather — completely free, no API key needed
client = WeatherClient()
weather = client.get_current_weather_free(lat=13.08, lon=80.27)
print(f"Chennai: {weather.temperature_c}°C, {weather.weather_description}")

# ENSO analysis
analyzer = ENSOAnalyzer()
summary = analyzer.get_enso_summary()
print(f"Phase: {summary['current_phase']}")
print(f"ONI:   {summary['oni_value']}")
print(f"Outlook: {summary['outlook']}")

# Regional climate impacts for your location
impacts = analyzer.get_regional_impacts(lat=13.08, lon=80.27)
for impact in impacts:
    print(f"\n{impact['region_name']}")
    print(f"  {impact['impact']}")
```
