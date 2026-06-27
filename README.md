# iguanaSOS — Red de Acopio (Maracaibo → Caracas)

Despliegue dockerizado de **Sahana Eden** (plantilla *Logistics*) para coordinar
ayuda humanitaria: registrar **quién necesita qué** en Caracas, el **inventario**
de los centros de acopio, un **mapa** público de acopios, y la **logística** de
distribución desde Maracaibo (camiones, almacén).

## Por qué Sahana Eden + Logistics

La plantilla *Logistics* trae justo los módulos del caso:

| Necesidad | Módulo |
|---|---|
| Quién necesita qué (+ contacto) | `req` (Requests) + `pr` |
| Inventario por centro de acopio | `inv` + `supply` + `org` |
| Mapa público | `gis` |
| Camiones / flota | `asset` |
| Voluntarios / personal | `hrm` / `pr` |

## Estructura

```
docker/                 imagen de la app (web2py + Eden) + config + bootstrap
  Dockerfile
  000_config.py         config de Eden (lee variables de entorno)
  routes.py             '/' -> app eden
  entrypoint.sh         espera DB, init/prepopulate, arranca server
  create_admin.py       crea el usuario ADMIN inicial
docker-compose.yml      eden + postgres/postgis
.env.example            plantilla de variables (copiar a .env)
deploy/                 runbook del VPS + snippet de Cloudflare Tunnel
```

## Arranque rápido (local)

```bash
cp .env.example .env      # editar contraseñas
docker compose up --build
# http://localhost:8000
```

Producción: ver [deploy/DEPLOY.md](deploy/DEPLOY.md).

## Stack

- Sahana Eden (rama `master`, release 6.x, 2026) — Python 3.11 / web2py
- PostgreSQL + PostGIS 15
- Cloudflare Tunnel como entrada (sin puertos públicos)
- Licencia de Sahana Eden: MIT
