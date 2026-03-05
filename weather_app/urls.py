from django.urls import path
from . import views

urlpatterns = [
    # ── Auth ──────────────────────────────────────────────────────────────────
    path("login/",    views.login_view,    name="login"),
    path("register/", views.register_view, name="register"),
    path("logout/",   views.logout_view,   name="logout"),
    path("profile/",  views.profile_view,  name="profile"),

    # ── Pages ─────────────────────────────────────────────────────────────────
    path("",      views.index,       name="index"),
    path("map/",  views.map_view,    name="map"),
    path("enso/", views.enso_detail, name="enso_detail"),

    # ── REST API ──────────────────────────────────────────────────────────────
    path("api/enso/summary/",          views.api_enso_summary,     name="api_enso_summary"),
    path("api/enso/oni-series/",       views.api_oni_series,        name="api_oni_series"),
    path("api/weather/current/",       views.api_current_weather,   name="api_current_weather"),
    path("api/weather/forecast/",      views.api_forecast,          name="api_forecast"),
    path("api/enso/regional-impacts/", views.api_regional_impacts,  name="api_regional_impacts"),
    path("api/enso/sst-grid/",         views.api_sst_grid,          name="api_sst_grid"),
    path("api/geocode/",               views.api_geocode,           name="api_geocode"),
]
