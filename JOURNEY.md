# Journey Map — Red de Acopio (Sahana Eden)

Mapa de recorridos por tipo de usuario, con su equivalente en Sahana Eden y el
estado verificado en local (Playwright + REST API).

## Acceso

- **App:** https://iguanasos.palafitofood.com  (local: http://localhost:8000)
- **Admin:** `admin@example.com` (la contraseña se entrega aparte).
- Idioma: Español. Plantilla: **Logistics** (módulos org, inv, supply, req, asset, gis, pr, hrm, cms).

---

## 1. Distribuidor (equipo de Maracaibo) — rol Admin/Logística  ✅ verificado E2E

| Paso | Dónde | Estado |
|---|---|---|
| Iniciar sesión | `/eden/default/user/login` | ✅ login OK |
| Crear catálogo de insumos | Almacenes → Artículos (`supply/item`) | ✅ página OK (form requiere unidad/categoría) |
| Dar de alta una organización (centro) | Organizaciones (`org/organisation`) | ✅ **creado vía UI** |
| Dar de alta un almacén con ubicación | Almacenes (`inv/warehouse`) | ✅ creado (con lat/lon) |
| Cargar inventario | Stock en Almacén (`inv/inv_item`) | ✅ 100 uds sembradas |
| Ver todas las solicitudes | Requisiciones (`req/req`) | ✅ visible |
| Registrar camiones | Bienes (`asset/asset`) | ✅ página OK |
| Ver el mapa | Mapa (`gis/index`) | ✅ carga |

Menú superior verificado (ES): Almacenes, Requisiciones, Bienes, Mapa, Registro de
Personas, Organizaciones, Personal, Gestión de Contenido, Documentos, Vehículos.

## 2. Centro de acopio (Caracas) — usuario con rol de su organización  ✅ flujo verificado

Mismas pantallas que el distribuidor, pero un usuario de centro solo gestiona su
propio almacén (rol OrgAdmin, política de seguridad 6 = restricciones por sitio).

| Paso | Dónde | Estado |
|---|---|---|
| Cargar inventario disponible | su Almacén → Existencias → Añadir | ✅ modelo verificado |
| Publicar lo que necesita | Requisiciones → Nueva | ✅ request creada (item + cantidad) |

> Pendiente menor: crear los usuarios de cada centro y asignarles el rol de su
> organización (Administration → Users). El mecanismo es estándar de Eden.

## 3. Damnificado — público, sin login  ✅ verificado E2E (anónimo, dominio público)

| Paso | Dónde | Estado |
|---|---|---|
| Ver la guía "¿Cómo funciona?" | Home (`/`) | ✅ visible sin login |
| Ver el mapa de centros de acopio | Home (`/`) | ✅ **mapa Leaflet público con marcadores** |
| Ver insumos de cada centro | Home → clic en el marcador | ✅ **popup: dirección, teléfono e inventario** |
| Consultar/solicitar por Telegram | (próxima fase) | ⏳ vía MCP sobre la API REST |

El mapa público se renderiza en la portada con datos consultados en el **servidor**
(sin depender del GIS de Eden ni de login), así que cualquier damnificado anónimo ve
los centros y sus insumos. Verificado con Playwright como usuario anónimo contra
`https://iguanasos.palafitofood.com`.

---

## 4. Reservas de insumos + auto-registro de centros  ✅ verificado E2E (anónimo + admin, dominio público)

Funciones propias (controlador `acopio`), no dependen de los formularios internos de Eden.

| Flujo | Quién | Dónde | Estado |
|---|---|---|---|
| **Reservar insumos** | Damnificado (sin login) | Home → "Reservar insumos" / clic en un centro → "Reservar aquí" (`/eden/acopio/reservar`) | ✅ Nombre, teléfono, insumos, fecha + franja horaria |
| **Confirmación** | Damnificado | tras enviar | ✅ "Reserva registrada" |
| **Gestionar reservas** | Centro / admin (login) | `/eden/acopio/reservas` | ✅ lista con filtros (estado/centro) + marcar **Entregado / Pendiente / Cancelar** |
| **Registrar mi centro** | Centro (sin login) | Home → "Registrar mi centro de acopio" (`/eden/acopio/registrar_centro`) | ✅ nombre + contacto + **ubicación con clic en el mapa**; crea organización + almacén de una vez |
| **Frescura del inventario** | Todos | popup/lista del mapa | ✅ "Insumos disponibles registrados (dd/mm/aa hh AM/PM)" |
| **Insumos solicitados** | Todos | popup/lista del mapa | ✅ "N reserva(s) pendiente(s)" por centro |

> Organización vs Instalación/Almacén: el formulario "Registrar mi centro" crea ambas
> a la vez, así que un centro nuevo no tiene que entender la separación de Eden.
> Tabla propia `acopio_reservation` (model `models/zz_acopio.py`).

## API REST (base para el MCP / Telegram)  — validada con auth

| Operación MCP | Endpoint | Estado |
|---|---|---|
| Inventario de un centro | `GET /eden/inv/inv_item.json?~.site_id=<ID>` | ✅ devuelve stock |
| Lista de centros (datos) | `GET /eden/inv/warehouse.json` | ✅ |
| Solicitudes | `GET /eden/req/req.json` | ✅ |
| Crear solicitud | `POST /eden/req/req.s3json` | ⏳ por cablear |
| Centros en GeoJSON (proximidad) | `GET /eden/gis/location.geojson` | ❌ error interno (usar `warehouse.json` + haversine) |

Autenticación: HTTP Basic con un usuario de servicio (o MasterKey si se habilita).

## Datos de ejemplo sembrados (local)

- Organización: **Centro de Acopio La Vega**
- Almacén: **Almacén La Vega** (lat 10.4806, lon -66.9036)
- Insumo: **Agua embotellada 1.5L** — 100 uds en stock
- Solicitud: 200 uds de agua

## Pendientes (fase MCP/Telegram)

1. Construir el MCP `acopio` (3 tools) y conectarlo a Hermes/Telegram. API REST
   validada: `inv/inv_item.json?~.site_id=` e `req/req.json` (Basic auth).
2. Para "centro más cercano" el MCP usará `inv/warehouse.json` + haversine
   (el export GeoJSON de Eden falla; el mapa web NO lo usa — va por datos del servidor).
3. Crear usuarios por centro de acopio.
4. (Opcional) Botón público "solicitar recogida" para damnificados desde el mapa.

> Nota: hay un centro **"(ejemplo)"** sembrado en producción para que se vea el mapa.
> Bórralo (Organizaciones / Almacenes) cuando metas los centros reales.
