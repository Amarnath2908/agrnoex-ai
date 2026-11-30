"""
AgriGuard AI — Location Service
Fetches plot-specific weather (NASA POWER) and soil (ISRIC SoilGrids) data.
"""
import httpx
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional
from app.core.config import settings

logger = logging.getLogger(__name__)


async def fetch_nasa_power(lat: float, lon: float, days: int = 7) -> dict:
    """
    Fetch weather data from NASA POWER API.
    Free API, no key required. Returns daily weather for past N days.
    """
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days + 1)

    params = {
        "parameters": "T2M_MAX,T2M_MIN,RH2M,PRECTOTCORR,WS10M,ALLSKY_SFC_SW_DWN",
        "community": "AG",
        "longitude": lon,
        "latitude": lat,
        "start": start_date.strftime("%Y%m%d"),
        "end": end_date.strftime("%Y%m%d"),
        "format": "JSON",
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(settings.NASA_POWER_URL, params=params)
            resp.raise_for_status()
            data = resp.json()

        props = data.get("properties", {}).get("parameter", {})
        dates = sorted(props.get("T2M_MAX", {}).keys())

        def _clean(val, default_val):
            if val is None or not isinstance(val, (int, float)) or val < -100 or val == -999.0:
                return default_val
            return float(val)

        daily = []
        for date_str in dates[-days:]:
            tmax = _clean(props.get("T2M_MAX", {}).get(date_str), 28.0)
            tmin = _clean(props.get("T2M_MIN", {}).get(date_str), 18.0)
            rh = _clean(props.get("RH2M", {}).get(date_str), 65.0)
            precip = _clean(props.get("PRECTOTCORR", {}).get(date_str), 5.0)
            ws = _clean(props.get("WS10M", {}).get(date_str), 12.0)
            solar = _clean(props.get("ALLSKY_SFC_SW_DWN", {}).get(date_str), 18.0)

            daily.append({
                "date": date_str,
                "temperature_max": tmax,
                "temperature_min": tmin,
                "relative_humidity": rh,
                "precipitation": precip,
                "wind_speed": ws,
                "solar_irradiance": solar,
            })

        avg_humidity = sum(d["relative_humidity"] for d in daily) / max(len(daily), 1)
        avg_temp = sum(d["temperature_max"] for d in daily) / max(len(daily), 1)
        total_rain = sum(d["precipitation"] for d in daily)

        return {
            "source": "NASA POWER",
            "lat": lat,
            "lon": lon,
            "daily": daily,
            "avg_humidity": round(avg_humidity, 1),
            "avg_temp_max": round(avg_temp, 1),
            "total_precipitation_7d": round(total_rain, 1),
        }

    except httpx.TimeoutException:
        logger.warning("NASA POWER API timeout, using mock weather")
        return _mock_weather(lat, lon)
    except Exception as e:
        logger.error(f"NASA POWER API error: {e}")
        return _mock_weather(lat, lon)


async def fetch_isric_soil(lat: float, lon: float) -> dict:
    """
    Fetch soil properties from ISRIC SoilGrids v2 API.
    Free API, no key required.
    """
    params = {
        "lon": lon,
        "lat": lat,
        "property": ["phh2o", "soc", "nitrogen", "wv0010"],
        "depth": ["0-5cm"],
        "value": ["mean"],
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(settings.ISRIC_SOIL_URL, params=params)
            resp.raise_for_status()
            data = resp.json()

        properties = data.get("properties", {})
        layers = properties.get("layers", [])

        soil = {}
        for layer in layers:
            name = layer.get("name", "")
            depths = layer.get("depths", [])
            if depths:
                val = depths[0].get("values", {}).get("mean")
                if val is not None:
                    if name == "phh2o":
                        soil["ph"] = val / 10.0  # SoilGrids encodes pH × 10
                    elif name == "soc":
                        soil["organic_carbon"] = val / 10.0
                    elif name == "nitrogen":
                        soil["nitrogen"] = val / 1000.0
                    elif name == "wv0010":
                        soil["moisture"] = val / 100.0

        soil.setdefault("ph", 6.5)
        soil.setdefault("organic_carbon", 10.0)
        soil.setdefault("nitrogen", 0.1)
        soil.setdefault("moisture", 0.3)

        return {"source": "ISRIC SoilGrids", "lat": lat, "lon": lon, **soil}

    except httpx.TimeoutException:
        logger.warning("ISRIC SoilGrids API timeout")
        return _mock_soil(lat, lon)
    except Exception as e:
        logger.error(f"ISRIC API error: {e}")
        return _mock_soil(lat, lon)


async def fetch_location_data(lat: float, lon: float) -> dict:
    """Fetch both weather and soil data concurrently."""
    weather_task = fetch_nasa_power(lat, lon)
    soil_task = fetch_isric_soil(lat, lon)
    weather, soil = await asyncio.gather(weather_task, soil_task)
    return {
        "weather": weather,
        "soil": soil,
        "daily": weather.get("daily", []),
        "avg_humidity": weather.get("avg_humidity", 65.0),
        "avg_temp_max": weather.get("avg_temp_max", 28.0),
        "total_precipitation_7d": weather.get("total_precipitation_7d", 30.0),
    }


def _mock_weather(lat: float, lon: float) -> dict:
    """Realistic weather mock for demo/dev."""
    return {
        "source": "mock",
        "lat": lat,
        "lon": lon,
        "avg_humidity": 72.5,
        "avg_temp_max": 29.3,
        "total_precipitation_7d": 28.4,
        "daily": [
            {"date": f"2024010{i+1}", "temperature_max": 28+i*0.3, "temperature_min": 18+i*0.1,
             "relative_humidity": 70+i*0.5, "precipitation": 4+i*0.3, "wind_speed": 14, "solar_irradiance": 195}
            for i in range(7)
        ],
    }


def _mock_soil(lat: float, lon: float) -> dict:
    return {
        "source": "mock",
        "lat": lat, "lon": lon,
        "ph": 6.4, "organic_carbon": 12.3, "nitrogen": 0.12, "moisture": 0.34,
    }
