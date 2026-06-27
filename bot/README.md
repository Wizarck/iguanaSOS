# Asistente de Telegram con IA — Red de Acopio (Hermes)

Agente conversacional para damnificados: escriben en lenguaje natural y un **LLM**
entiende, usa las herramientas `acopio` y responde con empatía, en español, para
móviles con poca señal.

- **Bot:** [@iguanasos_bot](https://t.me/iguanasos_bot)
- **LLM:** Gemini 2.5 Flash-Lite (free tier) por defecto. Provider-agnóstico vía API
  compatible con OpenAI: `LLM_BASE_URL` / `LLM_MODEL` / `LLM_API_KEY`.
- **Cómo corre:** servicio `bot` en `docker-compose.yml`, *long-polling* (sin puerto público), `restart: unless-stopped`.

## Herramientas que usa el LLM (function calling)

Sobre los endpoints JSON públicos de la app (`API_BASE` interno = `http://eden:8000/eden/acopio`):

- `list_centers` · `nearby_centers(lat,lon,limit)` · `center_inventory(center)` · `create_reservation(...)`
  → `GET /centers_api`, `POST /reservar_api`

## Secrets / config (solo en el `.env` del VPS, nunca en el repo)

```
TELEGRAM_BOT_TOKEN=...
LLM_API_KEY=...            # clave del LLM (Gemini); se obtiene del SOPS de Eligia (GEMINI_API_KEY)
LLM_MODEL=gemini-2.5-flash-lite
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
```

Para apuntar a otro proveedor (p. ej. tu LiteLLM): cambia `LLM_BASE_URL` (`.../v1`),
`LLM_MODEL` y `LLM_API_KEY`.

## Operación

```bash
cd /opt/iguanasos
docker compose build bot && docker compose up -d bot
docker compose logs -f bot
```

## Tests

```bash
cd bot && python test_bot.py     # 13 checks: tools + bucle de function-calling + reserva + retry
```

> Estado de conversación en memoria por chat (recortado a ~24 vueltas). Para
> persistencia o rate-limiting anti-abuso: mejoras futuras.
> Nota: Gemini Flash-Lite a veces devuelve contenido vacío tras una tool; el agente
> reintenta sin herramientas para forzar una respuesta de texto.
