"""
ENSOpy - A Python library for ENSO (El Niño-Southern Oscillation) analysis
and weather climate data fetching.

This library provides tools to:
- Fetch weather data from OpenWeatherMap and other APIs
- Calculate ENSO indices (ONI, SOI, MEI)
- Analyze climate patterns related to El Niño / La Niña events
- Visualize geospatial weather and climate data
"""

from .client import WeatherClient
from .enso import ENSOAnalyzer
from .models import WeatherData, ENSOIndex, ClimateAnomaly
from .exceptions import ENSOError, APIError, DataFetchError

__version__ = "1.0.0"
__author__ = "ENSOpy Team"
__all__ = [
    "WeatherClient",
    "ENSOAnalyzer",
    "WeatherData",
    "ENSOIndex",
    "ClimateAnomaly",
    "ENSOError",
    "APIError",
    "DataFetchError",
]
