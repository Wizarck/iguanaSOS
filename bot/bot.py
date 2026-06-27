# -*- coding: utf-8 -*-
"""
Red de Acopio — Asistente de Telegram con LLM (Hermes).

Agente conversacional para damnificados: escriben en lenguaje natural; el LLM
entiende, usa las herramientas `acopio` (buscar centros, ver inventario, reservar)
sobre los endpoints públicos de la app y responde con empatía, en español, para
móviles con poca señal.

LLM provider-agnóstico vía la API compatible con OpenAI (function calling):
  - Gemini directo: LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
                    LLM_MODEL=gemini-2.5-flash-lite  (free tier ~1500/día)
  - LiteLLM/otro:   LLM_BASE_URL=<tu proxy>/v1 , LLM_MODEL=<modelo>
  - clave en LLM_API_KEY (o GEMINI_API_KEY).

Secrets (solo en el .env del VPS): TELEGRAM_BOT_TOKEN, LLM_API_KEY.

El núcleo es `agent_reply(history)` + `run_tool(name, args)`; ambos se
monkeypatchean en test_bot.py para probar sin Telegram, sin LLM y sin servidor.
"""
import os
import math
import time
import json
import logging

import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("acopio-bot")

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
API_BASE = os.environ.get("API_BASE", "http://eden:8000/eden/acopio").rstrip("/")
LLM_API_KEY = os.environ.get("LLM_API_KEY", "") or os.environ.get("GEMINI_API_KEY", "")
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
LLM_MODEL = os.environ.get("LLM_MODEL", "gemini-2.5-flash-lite")
TG_API = "https://api.telegram.org/bot%s" % TOKEN
MAX_TURNS = 24  # cap conversation history (cost/context)

# Per-chat history: {chat_id: [ OpenAI-format messages ]}
HISTORY = {}

SYSTEM = (
    "Eres el asistente de \"Red de Acopio\", una red de ayuda para damnificados del "
    "terremoto de Venezuela (junio 2026). Ayudas a la gente a: (1) encontrar el centro "
    "de acopio más cercano, (2) saber qué insumos hay disponibles, y (3) reservar insumos "
    "para ir a buscarlos.\n\n"
    "Reglas:\n"
    "- Habla en español venezolano, claro y cálido. Frases cortas. La gente está estresada, "
    "en el móvil y con poca señal: respuestas breves que quepan en una pantalla.\n"
    "- USA SIEMPRE las herramientas para datos reales. NUNCA inventes centros, direcciones "
    "ni inventario.\n"
    "- Si te comparten ubicación, usa nearby_centers. Si no, puedes pedirla o usar list_centers.\n"
    "- La disponibilidad se muestra como niveles (Disponible/Poco/Agotado), nunca cantidades "
    "exactas. No prometas cantidades.\n"
    "- Para reservar necesitas: centro (id), nombre completo, teléfono, insumos con cantidad "
    "(ej. 'Agua x 3'), día para recoger y franja horaria (Mañana 8am-12pm / Tarde 12pm-5pm / "
    "Noche 5pm-8pm). Pide lo que falte, muestra un resumen y CONFIRMA con el usuario antes de "
    "llamar a create_reservation.\n"
    "- Tras reservar, dile que el centro lo llamará al número que dio.\n"
    "- Pide solo nombre y teléfono. No pidas cédula ni datos sensibles.\n"
    "- Si algo falla, sé honesto y sugiere reintentar o llamar al teléfono del centro.\n"
    "- Para llegar, comparte el enlace de Google Maps (maps_url) del centro."
)


def _tool(name, desc, props, required):
    return {"type": "function", "function": {
        "name": name, "description": desc,
        "parameters": {"type": "object", "properties": props, "required": required}}}


TOOLS = [
    _tool("list_centers",
          "Lista los centros de acopio aprobados con dirección, teléfono y disponibilidad (niveles).",
          {}, []),
    _tool("nearby_centers",
          "Centros de acopio más cercanos a una coordenada (lat, lon), ordenados por distancia en km.",
          {"lat": {"type": "number"}, "lon": {"type": "number"},
           "limit": {"type": "integer", "description": "cuántos devolver (def. 5)"}},
          ["lat", "lon"]),
    _tool("center_inventory",
          "Inventario disponible de un centro, por id o por nombre (coincidencia parcial).",
          {"center": {"type": "string"}}, ["center"]),
    _tool("create_reservation",
          "Crea una reserva de insumos en un centro. Llama solo tras confirmar el resumen con el usuario.",
          {"center_id": {"type": "integer"}, "full_name": {"type": "string"},
           "phone": {"type": "string"}, "items_requested": {"type": "string"},
           "pickup_date": {"type": "string"}, "pickup_slot": {"type": "string"}},
          ["center_id", "full_name", "phone", "items_requested"]),
]


# --------------------------------------------------------------------------- #
# App data (the tools)
# --------------------------------------------------------------------------- #
def api_get_centers():
    try:
        r = requests.get("%s/centers_api" % API_BASE, timeout=20)
        return (r.json() or {}).get("centers", [])
    except Exception as e:
        log.warning("centers_api failed: %s", e)
        return []


def api_create_reservation(payload):
    try:
        r = requests.post("%s/reservar_api" % API_BASE, data=payload, timeout=20)
        return r.json()
    except Exception as e:
        log.warning("reservar_api failed: %s", e)
        return {"ok": False, "error": str(e)}


def haversine(lat1, lon1, lat2, lon2):
    R = 6371.0
    p = math.pi / 180
    a = (math.sin((lat2 - lat1) * p / 2) ** 2 +
         math.cos(lat1 * p) * math.cos(lat2 * p) * math.sin((lon2 - lon1) * p / 2) ** 2)
    return 2 * R * math.asin(min(1, math.sqrt(a)))


def gmaps(c):
    return "https://www.google.com/maps/dir/?api=1&destination=%s,%s" % (c.get("lat"), c.get("lon"))


def run_tool(name, args):
    """ Execute an acopio tool and return a JSON-serialisable result. """
    args = args or {}
    if name == "list_centers":
        cs = api_get_centers()
        for c in cs:
            c["maps_url"] = gmaps(c)
        return {"centers": cs}
    if name == "nearby_centers":
        lat, lon = args.get("lat"), args.get("lon")
        limit = int(args.get("limit") or 5)
        cs = [c for c in api_get_centers() if c.get("lat") is not None and c.get("lon") is not None]
        for c in cs:
            c["distance_km"] = round(haversine(lat, lon, c["lat"], c["lon"]), 2)
            c["maps_url"] = gmaps(c)
        cs.sort(key=lambda x: x["distance_km"])
        return {"centers": cs[:max(1, limit)]}
    if name == "center_inventory":
        key = str(args.get("center", "")).strip().lower()
        for c in api_get_centers():
            if str(c["id"]) == key or (key and key in c["name"].lower()):
                return {"id": c["id"], "name": c["name"], "phone": c.get("phone", ""),
                        "addr": c.get("addr", ""), "items": c.get("items", []), "maps_url": gmaps(c)}
        return {"error": "centro no encontrado"}
    if name == "create_reservation":
        return api_create_reservation({
            "centro": str(args.get("center_id", "")),
            "full_name": args.get("full_name", ""),
            "phone": args.get("phone", ""),
            "items_requested": args.get("items_requested", ""),
            "pickup_date": args.get("pickup_date", ""),
            "pickup_slot": args.get("pickup_slot", ""),
        })
    return {"error": "tool desconocida: %s" % name}


# --------------------------------------------------------------------------- #
# LLM agent (OpenAI-compatible; monkeypatched in tests)
# --------------------------------------------------------------------------- #
_client = None


def _llm():
    global _client
    if _client is None:
        from openai import OpenAI
        _client = OpenAI(base_url=LLM_BASE_URL, api_key=LLM_API_KEY)
    return _client


def agent_reply(history):
    """ Tool-use loop until the model returns a final text. Mutates `history`
        (appends assistant turns + tool results). Returns the reply text. """
    client = _llm()
    for _ in range(8):  # safety cap on tool-call rounds
        messages = [{"role": "system", "content": SYSTEM}] + history
        resp = client.chat.completions.create(
            model=LLM_MODEL, messages=messages, tools=TOOLS,
            max_tokens=1024, temperature=0.3)
        m = resp.choices[0].message
        tcs = getattr(m, "tool_calls", None)
        if tcs:
            history.append({"role": "assistant", "content": m.content or "",
                            "tool_calls": [{"id": tc.id, "type": "function",
                                            "function": {"name": tc.function.name,
                                                         "arguments": tc.function.arguments}}
                                           for tc in tcs]})
            for tc in tcs:
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except Exception:
                    args = {}
                result = run_tool(tc.function.name, args)
                history.append({"role": "tool", "tool_call_id": tc.id,
                                "content": json.dumps(result, ensure_ascii=False)})
            continue
        text = (m.content or "").strip()
        if not text:
            # Gemini Flash-Lite sometimes returns empty content right after a tool
            # result. Retry once WITHOUT tools to force a plain text answer from the
            # data already in the conversation.
            try:
                r2 = client.chat.completions.create(
                    model=LLM_MODEL, messages=[{"role": "system", "content": SYSTEM}] + history,
                    max_tokens=1024, temperature=0.3)
                text = (r2.choices[0].message.content or "").strip()
            except Exception as e:
                log.warning("retry-without-tools failed: %s", e)
        history.append({"role": "assistant", "content": text})
        return text or "Disculpa, no te entendí. ¿Puedes repetirlo?"
    return "Lo siento, hubo un problema procesando tu solicitud. Intenta de nuevo."


# --------------------------------------------------------------------------- #
# Telegram glue
# --------------------------------------------------------------------------- #
def tg(method, **params):
    try:
        r = requests.post("%s/%s" % (TG_API, method), json=params, timeout=30)
        return r.json()
    except Exception as e:
        log.warning("tg %s failed: %s", method, e)
        return {}


def send(chat_id, text):
    tg("sendMessage", chat_id=chat_id, text=text, disable_web_page_preview=True)


def _trim(history):
    if len(history) > MAX_TURNS:
        history[:] = history[-MAX_TURNS:]
    # The conversation must start with a plain user message (and no orphan tool msg).
    while history and not (history[0]["role"] == "user" and isinstance(history[0].get("content"), str)):
        history.pop(0)


WELCOME = ("👋 Hola, soy el asistente de Red de Acopio. Te ayudo a encontrar un centro "
           "de acopio cerca de ti, ver qué hay disponible y reservar.\n\n"
           "Cuéntame qué necesitas, o comparte tu ubicación 📍. Por ejemplo: "
           "\"necesito agua y pañales cerca de La Vega\".")


def handle_update(u):
    msg = u.get("message") or u.get("edited_message")
    if not msg:
        return
    chat_id = msg["chat"]["id"]
    history = HISTORY.setdefault(chat_id, [])

    if "location" in msg:
        loc = msg["location"]
        history.append({"role": "user",
                        "content": "Comparto mi ubicación: lat=%s, lon=%s. Busca centros de acopio cercanos."
                        % (loc["latitude"], loc["longitude"])})
    else:
        text = (msg.get("text") or "").strip()
        if not text:
            return
        low = text.lower()
        if low in ("/start", "/ayuda", "/help"):
            HISTORY[chat_id] = []
            send(chat_id, WELCOME)
            return
        if low in ("/reset", "/reiniciar"):
            HISTORY[chat_id] = []
            send(chat_id, "Listo, empecemos de nuevo. ¿Qué necesitas?")
            return
        history.append({"role": "user", "content": text})

    _trim(history)
    tg("sendChatAction", chat_id=chat_id, action="typing")
    try:
        reply = agent_reply(history)
    except Exception as e:
        log.exception("agent error: %s", e)
        reply = "Disculpa, tuve un problema. Intenta de nuevo en un momento."
    send(chat_id, reply)


def main():
    if not TOKEN:
        log.error("TELEGRAM_BOT_TOKEN not set; exiting.")
        return
    if not LLM_API_KEY:
        log.error("LLM_API_KEY/GEMINI_API_KEY not set; exiting.")
        return
    me = tg("getMe")
    log.info("Bot started: %s (model=%s base=%s)",
             (me.get("result") or {}).get("username"), LLM_MODEL, LLM_BASE_URL)
    offset = None
    while True:
        try:
            params = {"timeout": 50}
            if offset is not None:
                params["offset"] = offset
            r = requests.get("%s/getUpdates" % TG_API, params=params, timeout=60)
            for u in r.json().get("result", []):
                offset = u["update_id"] + 1
                try:
                    handle_update(u)
                except Exception as e:
                    log.exception("handle_update error: %s", e)
        except Exception as e:
            log.warning("poll error: %s", e)
            time.sleep(3)


if __name__ == "__main__":
    main()
