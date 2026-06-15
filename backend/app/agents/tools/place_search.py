from typing import Any

import httpx

from app.core.config import settings

AMAP_PLACE_URL = "https://restapi.amap.com/v3/place/around"
AMAP_STATIC_MAP_URL = "https://restapi.amap.com/v3/staticmap"

PLACE_TYPE_BY_INTENT = {
    "pharmacy": "090601",
    "hospital": "090100",
}


async def search_nearby_medical_places(
    *,
    location: dict[str, float | str] | None,
    intent: str,
) -> dict[str, Any]:
    """Search nearby pharmacies or hospitals with AMap when coordinates are available.

    The function is intentionally defensive: missing coordinates or API keys
    return a structured disabled/empty result instead of failing the medical
    answer. This keeps the Q&A flow usable in local demos and CI.
    """

    normalized = _normalize_location(location)
    if normalized is None:
        return {
            "enabled": False,
            "places": [],
            "map_image_url": None,
            "reason": "用户未授权或未提供当前位置，已跳过附近机构查询。",
        }

    if not settings.amap_api_key:
        return {
            "enabled": False,
            "places": [],
            "map_image_url": None,
            "reason": "未配置 AMAP_API_KEY，已跳过高德地图查询。",
        }

    longitude, latitude = normalized
    place_type = PLACE_TYPE_BY_INTENT.get(intent, PLACE_TYPE_BY_INTENT["hospital"])
    params = {
        "key": settings.amap_api_key,
        "location": f"{longitude},{latitude}",
        "types": place_type,
        "radius": settings.amap_place_radius,
        "offset": 5,
        "page": 1,
        "extensions": "base",
    }

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(AMAP_PLACE_URL, params=params)
            response.raise_for_status()
            payload = response.json()
    except httpx.HTTPError as exc:
        return {
            "enabled": False,
            "places": [],
            "map_image_url": None,
            "reason": f"高德地图网络请求失败：{exc.__class__.__name__}",
        }

    if str(payload.get("status")) != "1":
        return {
            "enabled": False,
            "places": [],
            "map_image_url": None,
            "reason": (
                "高德地图查询失败："
                f"{payload.get('info') or payload.get('infocode') or '未知错误'}"
            ),
        }

    places = [_normalize_poi(poi) for poi in payload.get("pois", [])[:5]]
    places = [place for place in places if place is not None]

    return {
        "enabled": True,
        "places": places,
        "map_image_url": _build_static_map_url(longitude, latitude, places),
        "reason": "已调用高德地图周边搜索接口查询附近医疗相关地点。",
    }


def infer_place_intent(
    risk_level: str,
    medicine_advice: dict[str, Any] | None,
    department_recommendation: dict[str, Any] | None,
) -> str:
    """Choose whether to look for pharmacies or hospitals."""

    department = (department_recommendation or {}).get("primary", "")
    medicine_type = (medicine_advice or {}).get("type", "")
    if risk_level in {"high", "emergency"}:
        return "hospital"
    if "急诊" in str(department):
        return "hospital"
    if medicine_type == "otc_reference":
        return "pharmacy"
    return "hospital"


def _normalize_location(location: dict[str, float | str] | None) -> tuple[float, float] | None:
    if not location:
        return None

    longitude = location.get("longitude") or location.get("lng")
    latitude = location.get("latitude") or location.get("lat")
    if longitude is None or latitude is None:
        return None

    try:
        return float(longitude), float(latitude)
    except (TypeError, ValueError):
        return None


def _normalize_poi(poi: dict[str, Any]) -> dict[str, Any] | None:
    name = poi.get("name")
    location = poi.get("location")
    if not name or not isinstance(location, str):
        return None

    longitude, _, latitude = location.partition(",")
    return {
        "name": name,
        "address": poi.get("address") or "",
        "distance": poi.get("distance"),
        "type": poi.get("type") or "",
        "tel": poi.get("tel") or "",
        "longitude": longitude,
        "latitude": latitude,
    }


def _build_static_map_url(
    longitude: float,
    latitude: float,
    places: list[dict[str, Any]],
) -> str | None:
    if not settings.amap_static_map_key:
        return None

    markers = [f"mid,,A:{longitude},{latitude}"]
    for index, place in enumerate(places[:4], start=1):
        lng = place.get("longitude")
        lat = place.get("latitude")
        if lng and lat:
            markers.append(f"mid,,{index}:{lng},{lat}")

    return (
        f"{AMAP_STATIC_MAP_URL}?key={settings.amap_static_map_key}"
        f"&location={longitude},{latitude}"
        "&zoom=13&size=720*360"
        f"&markers={'|'.join(markers)}"
    )
