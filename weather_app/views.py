"""
Views for ENSOpy Weather Platform.
Covers: Authentication, API Key Management, Dashboard, Map, ENSO Analysis, REST API.
"""

import json
import logging
import sys
import os
from datetime import datetime

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404

# Make the enso_lib package importable from the project root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from enso_lib.client import WeatherClient
from enso_lib.enso import ENSOAnalyzer, ENSO_IMPACT_REGIONS
from enso_lib.exceptions import DataFetchError, ConfigurationError

from .forms import LoginForm, RegisterForm, APIKeyForm
from .models import UserAPIKey

logger = logging.getLogger(__name__)
User = get_user_model()


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def get_user_owm_key(request) -> str:
    """
    Resolve the active OpenWeatherMap API key for this request.
    Priority: session-pinned key → first active key → server setting.
    """
    if request.user.is_authenticated:
        key_id = request.session.get("active_owm_key_id")
        if key_id:
            try:
                obj = UserAPIKey.objects.get(id=key_id, user=request.user, is_active=True)
                return obj.key_value
            except UserAPIKey.DoesNotExist:
                pass
        obj = UserAPIKey.objects.filter(
            user=request.user, provider="openweathermap", is_active=True
        ).first()
        if obj:
            return obj.key_value
    return getattr(settings, "OPENWEATHER_API_KEY", "")


def get_weather_client(request) -> WeatherClient:
    return WeatherClient(
        openweather_api_key=get_user_owm_key(request) or None,
        cache_ttl=getattr(settings, "WEATHER_CACHE_TTL", 300),
    )


def get_enso_analyzer(request=None) -> ENSOAnalyzer:
    return ENSOAnalyzer(weather_client=get_weather_client(request) if request else WeatherClient())


def has_owm_key(request) -> bool:
    return bool(get_user_owm_key(request))


# ─────────────────────────────────────────────────────────────────────────────
# Auth Views
# ─────────────────────────────────────────────────────────────────────────────

def login_view(request):
    if request.user.is_authenticated:
        return redirect("index")

    form = LoginForm(request.POST or None)
    error = None

    if request.method == "POST" and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data["username"],
            password=form.cleaned_data["password"],
        )
        if user:
            login(request, user)
            if not form.cleaned_data.get("remember_me"):
                request.session.set_expiry(0)
            return redirect(request.GET.get("next", "/"))
        error = "Invalid username or password. Please try again."

    return render(request, "weather_app/auth/login.html", {"form": form, "error": error})


def register_view(request):
    if request.user.is_authenticated:
        return redirect("index")

    form = RegisterForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.set_password(form.cleaned_data["password"])
        user.save()

        owm_key = form.cleaned_data.get("openweather_api_key", "").strip()
        if owm_key:
            UserAPIKey.objects.create(
                user=user, provider="openweathermap",
                label="My OWM Key", key_value=owm_key, is_active=True,
            )

        user = authenticate(
            request,
            username=form.cleaned_data["username"],
            password=form.cleaned_data["password"],
        )
        if user:
            login(request, user)
            messages.success(request, "Account created! Welcome to ENSOpy.")
            return redirect("index")

    return render(request, "weather_app/auth/register.html", {"form": form})


@login_required
def logout_view(request):
    logout(request)
    return redirect("login")


# ─────────────────────────────────────────────────────────────────────────────
# Profile & API Key Management
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def profile_view(request):
    user = request.user
    api_keys = UserAPIKey.objects.filter(user=user).order_by("-created_at")
    active_key_id = request.session.get("active_owm_key_id")
    add_form = APIKeyForm()
    form_error = None

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "add_key":
            add_form = APIKeyForm(request.POST)
            if add_form.is_valid():
                provider = add_form.cleaned_data["provider"]
                label    = add_form.cleaned_data["label"]
                key_val  = add_form.cleaned_data["key_value"]
                if UserAPIKey.objects.filter(user=user, provider=provider, label=label).exists():
                    form_error = "You already have a key with that label for this provider."
                else:
                    UserAPIKey.objects.create(
                        user=user, provider=provider, label=label,
                        key_value=key_val, is_active=True,
                    )
                    messages.success(request, f"Key '{label}' added.")
                    return redirect("profile")

        elif action == "delete_key":
            key_id = request.POST.get("key_id")
            UserAPIKey.objects.filter(id=key_id, user=user).delete()
            if request.session.get("active_owm_key_id") == key_id:
                request.session.pop("active_owm_key_id", None)
            messages.success(request, "API key deleted.")
            return redirect("profile")

        elif action == "activate_key":
            key_id = request.POST.get("key_id")
            try:
                obj = UserAPIKey.objects.get(id=key_id, user=user, is_active=True)
                request.session["active_owm_key_id"] = str(obj.id)
                messages.success(request, f"Now using '{obj.label}'.")
            except UserAPIKey.DoesNotExist:
                messages.error(request, "Key not found.")
            return redirect("profile")

        elif action == "toggle_key":
            obj = get_object_or_404(UserAPIKey, id=request.POST.get("key_id"), user=user)
            obj.is_active = not obj.is_active
            obj.save(update_fields=["is_active"])
            messages.success(request, f"Key {'enabled' if obj.is_active else 'disabled'}.")
            return redirect("profile")

        elif action == "update_profile":
            for field in ("first_name", "last_name", "organization", "purpose"):
                setattr(user, field, request.POST.get(field, getattr(user, field)))
            user.save(update_fields=["first_name", "last_name", "organization", "purpose"])
            messages.success(request, "Profile updated.")
            return redirect("profile")

    return render(request, "weather_app/auth/profile.html", {
        "api_keys":       api_keys,
        "owm_keys":       api_keys.filter(provider="openweathermap"),
        "noaa_keys":      api_keys.filter(provider="noaa"),
        "add_form":       add_form,
        "form_error":     form_error,
        "active_key_id":  active_key_id,
        "has_owm_key":    has_owm_key(request),
        "purpose_choices": User._meta.get_field("purpose").choices,
    })


# ─────────────────────────────────────────────────────────────────────────────
# Page Views
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def index(request):
    analyzer    = get_enso_analyzer(request)
    summary     = analyzer.get_enso_summary()
    oni_series  = analyzer.get_oni_series(year_start=2020)

    chart_labels = [i.date_label for i in oni_series]
    chart_values = [i.oni_value  for i in oni_series]
    chart_colors = []
    for v in chart_values:
        if v is None:              chart_colors.append("rgba(156,163,175,0.6)")
        elif v >= 0.5:             chart_colors.append("rgba(239,68,68,0.75)")
        elif v <= -0.5:            chart_colors.append("rgba(59,130,246,0.75)")
        else:                      chart_colors.append("rgba(156,163,175,0.6)")

    phase_color = {"El Niño": "#ef4444", "La Niña": "#3b82f6"}.get(
        summary["current_phase"], "#6b7280"
    )
    return render(request, "weather_app/index.html", {
        "summary":          summary,
        "phase_color":      phase_color,
        "chart_labels":     json.dumps(chart_labels),
        "chart_values":     json.dumps(chart_values),
        "chart_colors":     json.dumps(chart_colors),
        "historical_events": analyzer.get_historical_events()[-10:],
        "has_owm_key":      has_owm_key(request),
    })


@login_required
def map_view(request):
    analyzer = get_enso_analyzer(request)
    summary  = analyzer.get_enso_summary()
    impacts  = analyzer.get_all_regional_impacts()
    return render(request, "weather_app/map.html", {
        "summary":            summary,
        "impacts_json":       json.dumps(impacts),
        "openweather_api_key": get_user_owm_key(request),
        "has_owm_key":        has_owm_key(request),
    })


@login_required
def enso_detail(request):
    analyzer   = get_enso_analyzer(request)
    summary    = analyzer.get_enso_summary()
    oni_series = analyzer.get_oni_series(year_start=2010)
    phase, dur = analyzer.get_phase_duration()
    return render(request, "weather_app/enso_detail.html", {
        "summary":          summary,
        "oni_series_json":  json.dumps([i.to_dict() for i in oni_series]),
        "trend":            analyzer.get_oni_trend(months=12),
        "duration":         dur,
        "impact_regions":   ENSO_IMPACT_REGIONS,
        "historical_events": analyzer.get_historical_events(),
        "has_owm_key":      has_owm_key(request),
    })


# ─────────────────────────────────────────────────────────────────────────────
# REST API Endpoints
# ─────────────────────────────────────────────────────────────────────────────

@login_required
def api_enso_summary(request):
    data = cache.get("api_enso_summary")
    if not data:
        data = get_enso_analyzer(request).get_enso_summary()
        cache.set("api_enso_summary", data, 3600)
    return JsonResponse(data)


@login_required
def api_oni_series(request):
    y0 = int(request.GET.get("year_start", 2015))
    y1 = int(request.GET.get("year_end", datetime.now().year))
    key = f"api_oni_{y0}_{y1}"
    data = cache.get(key)
    if not data:
        series = get_enso_analyzer(request).get_oni_series(year_start=y0, year_end=y1)
        data = [i.to_dict() for i in series]
        cache.set(key, data, 3600)
    return JsonResponse({"series": data, "count": len(data)})


@login_required
def api_current_weather(request):
    try:
        lat = float(request.GET.get("lat", 13.08))
        lon = float(request.GET.get("lon", 80.27))
    except (TypeError, ValueError):
        return JsonResponse({"error": "Invalid lat/lon"}, status=400)

    key = f"wx_{lat:.2f}_{lon:.2f}"
    data = cache.get(key)
    if not data:
        try:
            data = get_weather_client(request).get_current_weather_free(lat, lon).to_dict()
            cache.set(key, data, 300)
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=503)
    return JsonResponse(data)


@login_required
def api_forecast(request):
    try:
        lat = float(request.GET.get("lat", 13.08))
        lon = float(request.GET.get("lon", 80.27))
    except (TypeError, ValueError):
        return JsonResponse({"error": "Invalid lat/lon"}, status=400)

    if not has_owm_key(request):
        return JsonResponse({"error": "OpenWeatherMap API key required — add it at /profile/"}, status=403)
    try:
        forecasts = get_weather_client(request).get_forecast(lat, lon)
        return JsonResponse({"forecasts": [f.to_dict() for f in forecasts], "count": len(forecasts)})
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=503)


@login_required
def api_regional_impacts(request):
    try:
        lat = float(request.GET.get("lat", 13.08))
        lon = float(request.GET.get("lon", 80.27))
    except (TypeError, ValueError):
        return JsonResponse({"error": "Invalid lat/lon"}, status=400)

    analyzer = get_enso_analyzer(request)
    summary  = analyzer.get_enso_summary()
    return JsonResponse({
        "latitude": lat, "longitude": lon,
        "enso_phase": summary["current_phase"],
        "oni_value":  summary["oni_value"],
        "impacts":    analyzer.get_regional_impacts(lat, lon),
    })


@login_required
def api_sst_grid(request):
    data = cache.get("api_sst_grid")
    if not data:
        try:
            sst = get_weather_client(request).get_nino34_sst()
            data = {"sst_points": sst, "region": "Niño 3.4 (5°N–5°S, 170°W–120°W)"}
            cache.set("api_sst_grid", data, 1800)
        except Exception as e:
            data = {"sst_points": [], "error": str(e)}
    return JsonResponse(data)


@login_required
def api_geocode(request):
    city = request.GET.get("city", "")
    if not city:
        return JsonResponse({"error": "city parameter required"}, status=400)
    if not has_owm_key(request):
        return JsonResponse({"error": "OpenWeatherMap API key required — add it at /profile/"}, status=403)
    try:
        return JsonResponse({"locations": get_weather_client(request).geocode(city)})
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=503)
