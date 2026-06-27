# -*- coding: utf-8 -*-
"""Offline test of the LLM-agent bot: validates the tools (run_tool) and the
OpenAI-compatible tool-use loop (agent_reply) with the LLM client and the app API
mocked (no network, no key)."""
import json
import bot

CREATED = []
CENTERS = [
    {"id": 1, "name": "Centro La Vega", "lat": 10.40, "lon": -66.95,
     "addr": "Av. Principal La Vega", "phone": "0212-5550000",
     "items": [{"name": "Agua", "level": "Disponible"}, {"name": "Arroz", "level": "Poco"}]},
    {"id": 2, "name": "Centro Petare", "lat": 10.49, "lon": -66.80,
     "addr": "Calle Real Petare", "phone": "0212-5551111", "items": []},
]


def fake_centers():
    return [dict(c, items=list(c.get("items", []))) for c in CENTERS]


def fake_create(payload):
    CREATED.append(payload)
    return {"ok": True}


# --- fake OpenAI-compatible client -------------------------------------------
class FuncCall:
    def __init__(self, name, arguments):
        self.name = name
        self.arguments = arguments


class ToolCall:
    def __init__(self, id, name, arguments):
        self.id = id
        self.type = "function"
        self.function = FuncCall(name, arguments)


class Message:
    def __init__(self, content=None, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls


class Resp:
    def __init__(self, message):
        self.choices = [type("C", (), {"message": message})()]


class FakeCompletions:
    def __init__(self, queue):
        self.queue = queue
        self.calls = []

    def create(self, **kw):
        self.calls.append(kw)
        return self.queue.pop(0)


class FakeClient:
    def __init__(self, queue):
        self.chat = type("Chat", (), {"completions": FakeCompletions(queue)})()


def setup(queue):
    bot.api_get_centers = fake_centers
    bot.api_create_reservation = fake_create
    bot._client = FakeClient(queue)
    CREATED.clear()


def run():
    fails = []

    def check(name, cond):
        print(("PASS " if cond else "FAIL ") + name)
        if not cond:
            fails.append(name)

    # --- run_tool ---
    setup([])
    nb = bot.run_tool("nearby_centers", {"lat": 10.49, "lon": -66.80})
    check("nearby_sorted", nb["centers"][0]["name"] == "Centro Petare")
    check("nearby_has_distance", "distance_km" in nb["centers"][0])
    check("nearby_has_maps", "maps_url" in nb["centers"][0])
    inv = bot.run_tool("center_inventory", {"center": "la vega"})
    check("inventory_by_name", inv.get("name") == "Centro La Vega" and len(inv["items"]) == 2)
    res = bot.run_tool("create_reservation", {"center_id": 1, "full_name": "Ana",
                                              "phone": "0414", "items_requested": "Agua x 2"})
    check("create_calls_api", res.get("ok") and CREATED and CREATED[0]["centro"] == "1")

    # --- agent_reply: model asks for nearby_centers, then answers ---
    setup([
        Resp(Message(content="Déjame buscar.",
                     tool_calls=[ToolCall("t1", "nearby_centers",
                                          json.dumps({"lat": 10.49, "lon": -66.80, "limit": 3}))])),
        Resp(Message(content="El centro más cercano es Centro Petare, a 0 km.")),
    ])
    history = [{"role": "user", "content": "necesito ayuda cerca, lat 10.49 lon -66.80"}]
    reply = bot.agent_reply(history)
    check("agent_final_text", "Petare" in reply)
    check("agent_called_model_twice", len(bot._client.chat.completions.calls) == 2)
    check("history_has_tool_msg", any(m["role"] == "tool" for m in history))
    check("history_assistant_tool_calls",
          any(m["role"] == "assistant" and m.get("tool_calls") for m in history))

    # --- agent_reply: reservation tool-call path ---
    setup([
        Resp(Message(tool_calls=[ToolCall("r1", "create_reservation",
                                          json.dumps({"center_id": 1, "full_name": "Ana Pérez",
                                                      "phone": "0414-1112233", "items_requested": "Agua x 3",
                                                      "pickup_date": "30/06/2026",
                                                      "pickup_slot": "Mañana (8am-12pm)"}))])),
        Resp(Message(content="¡Listo! Tu reserva quedó registrada, te llamarán.")),
    ])
    history = [{"role": "user", "content": "confirmo la reserva"}]
    reply = bot.agent_reply(history)
    check("agent_reservation_created", len(CREATED) == 1 and CREATED[0]["full_name"] == "Ana Pérez")
    check("agent_reservation_reply", "registrada" in reply.lower() or "listo" in reply.lower())

    # --- empty content after tool -> retry without tools recovers ---
    setup([
        Resp(Message(tool_calls=[ToolCall("t9", "list_centers", "{}")])),
        Resp(Message(content="")),                                       # Flash-Lite flaky empty
        Resp(Message(content="Tenemos Centro La Vega con Agua y Arroz.")),  # retry w/o tools
    ])
    history = [{"role": "user", "content": "qué hay"}]
    reply = bot.agent_reply(history)
    check("empty_retry_recovers", "La Vega" in reply)
    check("empty_retry_made_3_calls", len(bot._client.chat.completions.calls) == 3)

    print("\n%d FAILURES" % len(fails))
    return 0 if not fails else 1


if __name__ == "__main__":
    raise SystemExit(run())
