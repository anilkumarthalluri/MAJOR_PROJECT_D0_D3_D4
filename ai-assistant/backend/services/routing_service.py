from typing import List, Optional
from geopy.distance import geodesic
import httpx

from backend.models.schemas import Coordinate, RouteResponse, RouteStep
from backend.services.emissions_service import estimate_co2_grams


def _straight_line_route(origin: Coordinate, destination: Coordinate) -> List[Coordinate]:
    # Simple straight line interpolation
    points: List[Coordinate] = []
    steps = 10
    for i in range(steps + 1):
        t = i / steps
        lat = origin.lat * (1 - t) + destination.lat * t
        lon = origin.lon * (1 - t) + destination.lon * t
        points.append(Coordinate(lat=lat, lon=lon))
    return points


def _route_via_osrm(origin: Coordinate, destination: Coordinate) -> Optional[RouteResponse]:
    # Public OSRM server; for production, self-host an OSRM instance
    base = "https://router.project-osrm.org"
    url = (
        f"{base}/route/v1/driving/"
        f"{origin.lon},{origin.lat};{destination.lon},{destination.lat}"
        f"?overview=full&geometries=geojson&steps=true"
    )
    try:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url)
            if resp.status_code != 200:
                return None
            data = resp.json()
    except Exception:
        return None

    try:
        route0 = data["routes"][0]
        geometry = route0["geometry"]["coordinates"]  # [[lon, lat], ...]
        distance_m = float(route0.get("distance", 0.0))
        duration_s = float(route0.get("duration", 0.0))

        polyline: List[Coordinate] = [
            Coordinate(lat=lat, lon=lon) for lon, lat in geometry
        ]

        legs = route0.get("legs", [])
        steps: List[RouteStep] = []
        if legs:
            for leg in legs:
                # In this simplified version, we're not merging steps as before,
                # but directly creating a step for each maneuver.
                for st in leg.get("steps", []):
                    instruction = st["maneuver"]["instruction"]
                    distance = st.get("distance", 0.0)
                    duration = st.get("duration", 0.0)
                    steps.append(
                        RouteStep(
                            instruction=instruction,
                            distance_m=distance,
                            duration_s=duration,
                        )
                    )

        return RouteResponse(
            polyline=polyline,
            steps=steps,
            distance_m=distance_m,
            duration_s=duration_s,
            estimated_co2_g=0.0,  # will be filled by build_route
        )
    except Exception:
        return None


def build_route(origin: Coordinate, destination: Coordinate, preference: str = "eco") -> RouteResponse:
    # Try OSRM first
    osrm_route = _route_via_osrm(origin, destination)
    if osrm_route is not None and osrm_route.polyline:
        co2 = estimate_co2_grams(osrm_route.distance_m, "car", preference == "eco")
        return RouteResponse(
            polyline=osrm_route.polyline,
            steps=osrm_route.steps,
            distance_m=osrm_route.distance_m,
            duration_s=osrm_route.duration_s,
            estimated_co2_g=co2,
        )

    # Fallback: straight line interpolation
    polyline = _straight_line_route(origin, destination)
    total_distance_m = 0.0
    steps: List[RouteStep] = []
    prev = polyline[0]
    for idx in range(1, len(polyline)):
        curr = polyline[idx]
        d_m = geodesic((prev.lat, prev.lon), (curr.lat, curr.lon)).meters
        total_distance_m += d_m
        steps.append(RouteStep(instruction=f"Proceed to point {idx}", distance_m=d_m, duration_s=d_m / 1.2))
        prev = curr

    total_duration_s = total_distance_m / 1.2 if total_distance_m > 0 else 0
    estimated_co2_g = estimate_co2_grams(total_distance_m, "car", preference == "eco")

    return RouteResponse(
        polyline=polyline,
        steps=steps,
        distance_m=total_distance_m,
        duration_s=total_duration_s,
        estimated_co2_g=estimated_co2_g,
    )


