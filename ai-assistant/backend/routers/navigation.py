from fastapi import APIRouter, WebSocket
from backend.models.schemas import RouteRequest, RouteResponse, Coordinate
from backend.services.routing_service import build_route
from backend.services.personalization_service import load_user_profile, preference_from_profile


router = APIRouter()


@router.post("/route", response_model=RouteResponse)
async def compute_route(req: RouteRequest) -> RouteResponse:
    return build_route(req.origin, req.destination, preference=req.preference)


@router.websocket("/ws/guidance")
async def guidance_ws(ws: WebSocket):
    await ws.accept()
    try:
        # Expect a user_id, origin/destination sent as simple CSV for demo
        text = await ws.receive_text()
        # e.g., user123,12.34,56.78,12.40,56.90
        parts = [p.strip() for p in text.split(",")]
        if len(parts) != 5:
            await ws.send_text("error: provide 'user_id,olat,olon,dlat,dlon'")
            await ws.close()
            return
        user_id, olat, olon, dlat, dlon = parts

        try:
            olat_f = float(olat)
            olon_f = float(olon)
            dlat_f = float(dlat)
            dlon_f = float(dlon)
        except ValueError:
            await ws.send_text("error: coordinates must be numeric 'lat,lon'")
            await ws.close()
            return

        if not (-90 <= olat_f <= 90 and -180 <= olon_f <= 180 and -90 <= dlat_f <= 90 and -180 <= dlon_f <= 180):
            await ws.send_text("error: latitude must be [-90,90], longitude [-180,180]")
            await ws.close()
            return

        profile = load_user_profile(user_id)
        pref = preference_from_profile(profile)

        try:
            route = build_route(
                origin=Coordinate(lat=olat_f, lon=olon_f),
                destination=Coordinate(lat=dlat_f, lon=dlon_f),
                preference=pref,
            )
        except Exception as e:
            await ws.send_text(f"error: failed to build route: {e}")
            await ws.close()
            return

        if not route.steps:
            await ws.send_text("error: no steps generated for this route")
            await ws.close()
            return

        for step in route.steps:
            await ws.send_text(step.instruction)
        await ws.send_text(f"ETA: {int(route.duration_s // 60)} min, CO2: {int(route.estimated_co2_g)} g")
        await ws.close()
    except Exception as e:
        try:
            await ws.send_text("error: websocket closed due to server error")
        finally:
            await ws.close()


