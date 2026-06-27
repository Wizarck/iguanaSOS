# -*- coding: utf-8 -*-
"""
Red de Acopio — MCP server (remote, Streamable HTTP).

Exposes the aid network as MCP tools for any MCP client:
  - list_centers()                    -> approved centers + coarse availability
  - nearby_centers(lat, lon, limit)   -> nearest centers by haversine distance
  - center_inventory(center)          -> available items of a center (id or name)
  - create_reservation(...)           -> create a pickup reservation

Backed by the app's PUBLIC JSON endpoints (no Eden auth):
  GET  {API_BASE}/centers_api
  POST {API_BASE}/reservar_api

Protected by a static bearer token (MCP_AUTH_TOKEN): every HTTP request must carry
`Authorization: Bearer <token>`. The token lives only in the VPS .env.
"""
import os
import math

import requests
from mcp.server.fastmcp import FastMCP

API_BASE = os.environ.get("API_BASE", "http://eden:8000/eden/acopio").rstrip("/")
TOKEN = os.environ.get("MCP_AUTH_TOKEN", "")
PORT = int(os.environ.get("MCP_PORT", "8300"))

mcp = FastMCP("acopio", host="0.0.0.0", port=PORT)


def _centers():
    r = requests.get("%s/centers_api" % API_BASE, timeout=20)
    return (r.json() or {}).get("centers", [])


def _haversine(lat1, lon1, lat2, lon2):
    R = 6371.0
    p = math.pi / 180
    a = (math.sin((lat2 - lat1) * p / 2) ** 2 +
         math.cos(lat1 * p) * math.cos(lat2 * p) * math.sin((lon2 - lon1) * p / 2) ** 2)
    return 2 * R * math.asin(min(1, math.sqrt(a)))


@mcp.tool()
def list_centers() -> list:
    """Lista los centros de acopio aprobados, con dirección, teléfono y disponibilidad
    (niveles Disponible/Poco; sin cantidades exactas)."""
    return _centers()


@mcp.tool()
def nearby_centers(lat: float, lon: float, limit: int = 5) -> list:
    """Centros de acopio más cercanos a una coordenada (lat, lon), ordenados por
    distancia en km. `limit` = cuántos devolver (por defecto 5)."""
    cs = [c for c in _centers() if c.get("lat") is not None and c.get("lon") is not None]
    for c in cs:
        c["distance_km"] = round(_haversine(lat, lon, c["lat"], c["lon"]), 2)
    cs.sort(key=lambda x: x["distance_km"])
    return cs[:max(1, int(limit))]


@mcp.tool()
def center_inventory(center: str) -> dict:
    """Inventario disponible de un centro, identificado por id o por nombre
    (coincidencia parcial, sin distinguir mayúsculas)."""
    key = center.strip().lower()
    for c in _centers():
        if str(c["id"]) == center.strip() or (key and key in c["name"].lower()):
            return {"id": c["id"], "name": c["name"], "phone": c.get("phone", ""),
                    "addr": c.get("addr", ""), "items": c.get("items", [])}
    return {"error": "centro no encontrado", "center": center}


@mcp.tool()
def create_reservation(center_id: int, full_name: str, phone: str,
                       items_requested: str, pickup_date: str = "",
                       pickup_slot: str = "") -> dict:
    """Crea una reserva de insumos en un centro de acopio.
    - center_id: id del centro (de list_centers / nearby_centers)
    - full_name, phone: datos de contacto del solicitante
    - items_requested: texto con cantidades, ej. 'Agua x 3, Pañales x 1'
    - pickup_date: día para recoger (ej. '30/06/2026'); pickup_slot: franja horaria.
    Devuelve {'ok': true} si se registró."""
    payload = {
        "centro": str(center_id), "full_name": full_name, "phone": phone,
        "items_requested": items_requested, "pickup_date": pickup_date,
        "pickup_slot": pickup_slot,
    }
    r = requests.post("%s/reservar_api" % API_BASE, data=payload, timeout=20)
    try:
        return r.json()
    except Exception:
        return {"ok": False, "error": "respuesta no válida", "status": r.status_code}


# --- ASGI app (Streamable HTTP at /mcp) wrapped with a bearer-token gate --------
inner_app = mcp.streamable_http_app()


class BearerAuth:
    """Minimal ASGI middleware: require `Authorization: Bearer <TOKEN>` on HTTP."""

    def __init__(self, app, token):
        self.app = app
        self.token = token

    async def __call__(self, scope, receive, send):
        if self.token and scope.get("type") == "http":
            headers = dict(scope.get("headers") or [])
            auth = headers.get(b"authorization", b"").decode()
            if auth != "Bearer %s" % self.token:
                await send({"type": "http.response.start", "status": 401,
                            "headers": [(b"content-type", b"application/json")]})
                await send({"type": "http.response.body",
                            "body": b'{"error":"unauthorized"}'})
                return
        await self.app(scope, receive, send)


app = BearerAuth(inner_app, TOKEN)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=PORT)
