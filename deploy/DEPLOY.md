# Despliegue — Red de Acopio (Sahana Eden)

## Arquitectura

```
Usuario --> Cloudflare (TLS) --> cloudflared (túnel, ya instalado en el VPS)
                                      |  http://localhost:8000
                                      v
                          [ docker compose ]
                          eden (web2py + Sahana Eden)  <-->  db (PostgreSQL/PostGIS)
```

- El contenedor **eden** solo escucha en `127.0.0.1:8000` — no se abre ningún
  puerto público. Cloudflare Tunnel hace de entrada (TLS + dominio).
- Datos persistentes en volúmenes Docker: Postgres, metadatos de migración,
  uploads y sesiones.

## 1. Validar en local (antes del VPS)

```bash
cd d:/Projects/iguanaSOS
cp .env.example .env          # editar contraseñas
docker compose up --build     # primer arranque: prepopula 'Logistics' (varios min)
# abrir http://localhost:8000  -> login con EDEN_ADMIN_EMAIL / EDEN_ADMIN_PASSWORD
```

## 2. Desplegar en el VPS (cx43 / <VPS_IP>)

```bash
# en tu máquina: subir el repo (o git clone en el VPS)
ssh eligia-vps 'mkdir -p /opt/iguanaSOS'
# opción A (git): push a un repo privado y clonar en el VPS
# opción B (rsync):
rsync -av --exclude .git --exclude .env ./ eligia-vps:/opt/iguanaSOS/

ssh eligia-vps
cd /opt/iguanaSOS
cp .env.example .env && nano .env      # EDEN_PUBLIC_URL=https://acopio.nexandro.com + contraseñas
docker compose up -d --build           # primer arranque tarda (prepopulate)
docker compose logs -f eden            # seguir el init
```

## 3. Exponer por Cloudflare Tunnel

1. Editar `/etc/cloudflared/config.yml`, añadir el bloque de
   `deploy/cloudflared-ingress.snippet.yml` dentro de `ingress:` (antes del 404).
2. Ruta DNS: `cloudflared tunnel route dns <TUNNEL> acopio.nexandro.com`
   (o CNAME en el dashboard de Cloudflare).
3. `systemctl restart cloudflared`
4. Probar: `https://acopio.nexandro.com`

## 4. Post-arranque (endurecer)

- Cambiar `EDEN_MIGRATE` a `False` cuando el esquema esté estable (más rápido/seguro).
- Backups: `docker compose exec db pg_dump -U eden eden > backup.sql` (cron diario).
- El servidor web2py incorporado (Rocket) sirve para el MVP; si crece el tráfico,
  migrar a uWSGI/gunicorn detrás del túnel.

## Operación básica en Sahana Eden (mapeo al caso)

| Necesidad | Módulo Eden | Dónde |
|---|---|---|
| Centros de acopio (con contacto) | Organizations / Offices | Org > Organizations |
| Quién necesita qué | Requests (`req`) | Requests > New Request |
| Inventario compartido | Inventory (`inv`) + Supply Items | Inventory > Warehouse Stock |
| Camiones / flota | Assets (`asset`) | Assets |
| Mapa público | GIS (`gis`) | Map |
| Voluntarios / personas | Staff & Volunteers (`hrm`/`pr`) | Staff |
