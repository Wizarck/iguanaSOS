# Triage SME — Red de Acopio (Maracaibo → Caracas)

Fecha: 2026-06-27 · Sitio: https://iguanasos.palafitofood.com
Método: 13 capturas Playwright (desktop 1280 + móvil 390) de cada pantalla, revisadas por
un panel de 6 SME (UX/UI, operaciones humanitarias, accesibilidad WCAG, móvil/baja
conectividad, privacidad/protección, copy/localización) + verificación de backend por curl.

Capturas en `e2e/shots/triage/` · Script `e2e/run-capture.js`.

---

## 0. Verificado en backend (hechos, no opiniones)

- ✅ **Sin fuga de PII por REST.** `/acopio/reservas`, `reservas.json`, `set_status` → 303 a login.
  `pr/person.json`, `org/organisation.json`, `inv/inv_item.json` → 401. `acopio_reservation`
  es tabla custom (no recurso Eden) → no tiene endpoint REST. El supuesto BLOQUEANTE no existe.
- ✅ HTTP→HTTPS 301. Cookie `HttpOnly` + `SameSite=Lax`.
- ⚠️ Cookie de sesión **sin `Secure`**; **sin HSTS/CSP/X-Frame-Options/X-Content-Type-Options**.
- ℹ️ `inv/inv_item.json` ahora exige auth (401) — relevante para la fase MCP (usará Basic auth).

## 0-bis. Bug corregido en esta sesión

- 🐞 **`) }}` filtrándose en el form de reservar.** Causa: el comentario `{{# ... {{=}} ... }}`
  cerraba antes por el `}}` anidado, volcando `) }}` como texto. **Corregido en
  `docker/views_acopio_reservar.html`** (pendiente de desplegar).

---

## P1 — Riesgo operativo estructural (lo que decide si la app sirve de verdad)

| # | Tema | Sev | Problema | Recomendación |
|---|---|---|---|---|
| O1 | Reserva vs stock | **Alta** | La reserva NO descuenta ni bloquea stock, y el popup público muestra cantidades exactas en vivo. N personas reservan las mismas 40 unidades → colas, viajes en balde (sin transporte ni dinero), fricción en la puerta. | Mín. viable: quitar cantidades exactas del popup → mostrar **Disponible / Limitado / Agotado**. Completo: stock "reservado" = existencias − reservas activas. |
| O2 | Cantidad por insumo | **Alta** | "¿Qué necesitas?" es texto libre sin cantidad. El centro no puede planificar ni cuadrar contra stock ni reportar. | Cada insumo con **cantidad + unidad** (estructurado). Texto libre = solo "observaciones". |
| O3 | Centros falsos | **Alta** | Auto-registro anónimo → mapa público al instante. Vector de fraude, suplantación, direcciones-trampa, targeting de población vulnerable. | Registro entra **"pendiente"** (no visible hasta aprobar admin). Verificar teléfono (OTP/llamada). Badge "verificado". Rate-limit + CAPTCHA + "reportar centro". |
| O4 | Duplicación / acaparamiento | **Alta** | Sin identificador (cédula). Una persona reserva en varios centros o varias veces. Sin dedupe entre centros. | Capturar **cédula** y deduplicar a nivel de red. Regla: 1 reserva activa por hogar/ventana. |
| O5 | Tamaño del hogar | Media | Se reserva por individuo; imposible dimensionar raciones ni cobertura. | Campo "personas en el hogar" (+ menores/embarazadas/adultos mayores/discapacidad). |
| O6 | Priorización por vulnerabilidad | Media | Atención FIFO (orden de llegada) penaliza a quien no pudo reservar primero. Contradice atención por necesidad. | Marcadores de vulnerabilidad + ordenar/filtrar la cola por prioridad. |
| O7 | Sector/barrio del solicitante | Media | No se capta parroquia/sector → no se detectan zonas desatendidas ni se equilibra carga. | Catálogo cerrado de parroquias de Caracas en el form. Habilita mapas de calor de demanda. |
| O8 | Trazabilidad Maracaibo→centro | Media | Reservas no alimentan Requisiciones/Distribuciones de Eden. El equipo de camiones no ve qué centro va a agotarse. | Reporte "necesidad de reposición por centro" = disponible vs demanda pendiente, con umbral de alerta. |
| O9 | Demanda insatisfecha | Media | Si un insumo está agotado, el damnificado se va y esa demanda no queda registrada. Se pierde la mejor señal para reabastecer. | "Solicitar aunque esté agotado" → backlog por insumo/centro = input directo para rutas y donantes. |
| O10 | Confirmación de entrega | Media | Solo entregado/pendiente/cancelado; no registra cantidad real ni descuenta stock ni quién verificó. | Al "entregado": capturar cantidad real + descontar de existencias + usuario/fecha. |

## P1 — Privacidad y protección (población vulnerable, contexto Venezuela)

| # | Tema | Sev | Problema | Recomendación |
|---|---|---|---|---|
| PR1 | Aviso de privacidad | **Alta** | Form recoge nombre+teléfono+necesidades+cuándo/dónde, sin aviso ni consentimiento. | Microaviso de 2-3 líneas sobre el form + checkbox de consentimiento. Lenguaje llano, no legalés. |
| PR2 | Targeting/saqueo | **Alta** | Dirección exacta + stock con cantidades + "reservas pendientes" públicos señalan "aquí hay mucho". Predecibilidad de cuándo/dónde estará un damnificado. | Niveles en vez de cantidades (ver O1); ocultar conteo de pendientes al público; no exponer fecha/franja en público. |
| PR3 | Retención/borrado | **Alta** | PII de emergencia puntual quedará indefinidamente. En VE, listas de beneficiarios son sensibles. | TTL automático (purgar N días tras recogida / al cerrar operación). Documentarlo. |
| PR4 | Aislamiento por centro | Alta (verificar) | ¿Cada cuenta de centro ve solo SUS reservas o el pool global? Si es global = sobreexposición. | Revisar roles Eden: cada centro ve solo lo suyo; admin global como excepción auditada. |
| PR5 | Identidad/confianza | Media | Solo "Desarrollado por Sahana"; sin operador responsable ni contacto verificable ni canal para reportar abuso/borrado. | Pie "quiénes somos" + contacto real + "reportar centro/solicitar borrado". |
| PR6 | Texto libre de insumos | Media | Invita a volcar datos sensibles (salud, dirección de casa, nº de niños). | Aviso "no incluyas datos personales/de salud"; preferir chips cerrados. |
| PR7 | Hardening HTTP | Media | Cookie sin `Secure`; sin HSTS/CSP. | `Secure` en cookie de sesión + HSTS (en web2py o Cloudflare). |

## P2 — UX / conversión (damnificado, móvil, estresado)

| # | Pantalla | Sev | Problema | Recomendación |
|---|---|---|---|---|
| U1 | Home | **Alta** | Muro de texto con instrucciones de los 3 roles antes de nada útil; mapa y CTA bajo el fold en móvil. | Para el público: arriba "Encuentra tu centro" + mapa/lista + acción. Documentación de roles colapsada o en "Ayuda". |
| U2 | Home CTAs | **Alta** | 3 botones verdes del mismo peso; un damnificado puede pulsar "Registrar centro" o "Gestionar reservas". | Jerarquía: "Reservar" primario grande; acciones de centro como secundarias bajo "¿Eres un centro?". |
| U3 | Reservar | **Alta** | Layout Eden tabla: en 390px las labels se parten en 3-4 líneas; campos estrechos; mucho scroll. | Una columna full-width (label arriba, campo 100%). `type=tel`, `type=date`. Labels cortas. |
| U4 | Reservar | **Alta** | Selección de insumos confusa: input + "+Agregar" + textarea + nota, 3 mecanismos sin feedback de lo añadido. | Chips seleccionables del stock del centro + "Otro". Lista de chips removibles. |
| U5 | Reservar | Alta | El centro no se preselecciona aunque vengas del botón "Reservar" de un centro. | Preseleccionar y fijar el centro (con opción a cambiar). |
| U6 | Eden Almacenes/Stock | **Alta** | UI cruda: menú lateral ~40 ítems irrelevantes (Monetization Report, Armado de Kits…), columnas vacías en inglés. | Recortar menú a lo esencial (Stock, Añadir). Ocultar columnas vacías. Completar traducción. |
| U7 | Reservar/Registrar | Media | Botón de envío pequeño, gris, no full-width, perdido al final. | CTA primario verde full-width, ≥44px. |
| U8 | Registrar | Media | Exige entender lat/long y clic preciso en mapa pequeño; campos lat/long visibles = ruido. | Botón "Usar mi ubicación" (geolocalización); ocultar lat/long; marcador arrastrable. |
| U9 | Reservas | Media | Estado vacío "No hay reservas." seco; tabla vacía deja 80% en blanco. | Estado vacío con guía ("aparecerán aquí cuando reserven; comparte el enlace"). |
| U10 | Branding | Media | Pantallas custom móviles sin la barra verde; "Humanitarian Management System"/"Sahana" en inglés. | Header unificado; subtítulo en español; minimizar crédito Sahana. |

## P2 — Accesibilidad (WCAG)

| # | Sev | Problema | Recomendación |
|---|---|---|---|
| A1 | **Alta** | `<html lang>` probablemente no es `es` (subtítulo en inglés) → lector de pantalla lee español con fonética inglesa. | Fijar `lang="es"`. Una línea, altísimo impacto. |
| A2 | **Alta** | Encontrar un centro depende solo del mapa visual; sin alternativa textual robusta excluye a ciegos/baja visión/sin GPS. | Lista textual completa de centros como contenido primario (no solo bajo el mapa). |
| A3 | **Alta** | Mapa Leaflet inaccesible por teclado/lector (marcadores y popups no enfocables/anunciados). | Marcadores enfocables + popups con foco; reforzado por A2. |
| A4 | **Alta** | Defecto sistémico: forms sobre tablas de layout, sin `<label for>` asociado. | Asociar labels a controles en la plantilla (arregla varios hallazgos a la vez). |
| A5 | Media | Contraste gris insuficiente en header/footer/ayudas (~3:1 < 4.5:1). | Oscurecer grises a ≥4.5:1. |
| A6 | Media | Fecha como texto libre. | `<input type="date">`. |
| A7 | Baja | Typo "Crear Nuevo Usario"; emojis informativos sin `aria-hidden`; tap targets pequeños; títulos duplicados. | Correcciones puntuales. |

## P2 — Móvil / baja conectividad (Venezuela: 2G, datos caros, apagones)

| # | Sev | Problema | Recomendación |
|---|---|---|---|
| M1 | **Alta** | Leaflet js/css desde `unpkg.com` (tercero): lento/bloqueado/sancionado/caído → mapa no carga. | **Self-host de Leaflet** (~150KB en el servidor). 2 URLs. Coste cero. |
| M2 | **Alta** | Tiles OSM pesan; home ~1MB. A 2G real son decenas de segundos y saldo gastado. | Lista textual primero; mapa diferido ("Ver mapa" bajo demanda); limitar zoom inicial. |
| M3 | **Alta** | Sin PWA/offline/Service Worker; no se puede reabrir ni guardar un centro sin red (apagones). | Service Worker mínimo + `manifest.json`; botón "Guardar este centro" en `localStorage`. |
| M4 | **Alta** | Telegram figura "Próximamente"; hoy no hay canal de bajo ancho de banda. | Publicar **ya** un WhatsApp/Telegram humano (`wa.me`/`t.me`) en el home. Cero desarrollo. |
| M5 | Media | "Cómo llegar"/autocompletar dependen de red/JS. | Degradación elegante: dirección+coords en texto, `geo:` URI; campos nativos si el JS falla. |

## P3 — Copy / localización (español venezolano, lenguaje claro)

- **Inglés residual de Eden:** "Humanitarian Management System", "Warehouse Type", "Monetization
  Report", "Stock", columnas geográficas, "Menu", "Developed by Sahana". → traducir/ocultar.
- **Jerga a humanizar (cara al damnificado):** insumos→ayuda/cosas · existencias→lo disponible ·
  requisiciones/solicitudes→pedidos · franja horaria→"¿a qué hora puedes pasar?" · almacén→centro de acopio.
- **Errata:** "Crear Nuevo Usario" → "Usuario".
- **Inconsistencia:** intro dice "Mercadeo" (desktop) vs "Maracaibo" (móvil) — debe ser **Maracaibo**.
- **Falta confirmar (no visible en capturas):** microcopy de éxito de Reservar y Registrar.
- **Reescritura de la intro orientada a damnificado-primero** (ver propuesta abajo).

### Reescritura sugerida de la intro (CMS home)

> **¿Necesitas ayuda?** Busca un centro de acopio cerca de ti en el mapa y reserva lo que
> necesitas. El centro te llamará para coordinar la entrega.
>
> **¿Tienes un centro de acopio?** Regístralo para que aparezca en el mapa y la gente pueda
> pedirte lo que tienes disponible.
>
> **¿Eres del equipo de distribución (Maracaibo)?** Inicia sesión para ver todos los pedidos
> y organizar compras y envíos.

---

## Plan recomendado (por orden de ataque)

**Lote A — Quick wins seguros (bajo riesgo, alto impacto, ~1 sesión):**
desplegar fix `) }}` · `lang="es"` · self-host Leaflet (M1) · subtítulo/columnas/menús al
español + typo "Usuario" · corregir "Mercadeo"→"Maracaibo" · jerarquía de CTAs · cantidades
públicas → Disponible/Limitado/Agotado (O1 mín.) · ocultar "reservas pendientes" del público ·
microaviso de privacidad en el form (PR1) · cookie `Secure` + HSTS (PR7).

**Lote B — Cambios de producto (requieren decisiones de negocio):**
moderación/verificación de centros (O3) · cédula + dedupe (O4) · cantidad por insumo (O2) ·
campos de hogar/vulnerabilidad/sector (O5-O7) · reescritura del form de reserva a 1 columna +
chips (U3/U4) · "Usar mi ubicación" en registro (U8).

**Lote C — Resiliencia y reporting (mayor esfuerzo):**
PWA/offline + "Guardar centro" (M3) · canal WhatsApp humano ya (M4, barato) · stock "reservado"
real + descuento al entregar (O1/O10) · reporte de reposición Maracaibo (O8) · backlog de
demanda insatisfecha (O9) · reporte a donantes.

---

## Estado de implementación

### ✅ Lote A — DESPLEGADO y validado en producción (2026-06-27)
- Bug `) }}` del form de reservar — corregido.
- `lang="es"` forzado (deployment Spanish-only) → fin del subtítulo/UI en inglés.
- Subtítulo traducido: "Coordinación de ayuda humanitaria". Typo "Usario"→"Usuario".
- Self-host de Leaflet (`/eden/static/vendor/leaflet/`) — sin dependencia de unpkg.
- Home: intro reescrita (damnificado-primero, jerga fuera, roles colapsados, sin "Telegram próximamente"); jerarquía de CTAs (Reservar primario).
- Stock público → **Disponible/Poco/Agotado** (sin cantidades exactas); conteo de reservas pendientes retirado del público.
- Microaviso de privacidad en reservar; aviso de "datos públicos" en registrar; "su"→"tu".
- Hardening: cookie `Secure`, HSTS, X-Frame-Options, X-Content-Type-Options, Referrer-Policy.
- Verificado por curl + 13 capturas Playwright post-deploy (`e2e/shots/triage2/`). Login admin sigue OK tras cookie `Secure`.

**Diferido de A → hecho en B:** quitado el `<h2>` de título duplicado del home.

### ✅ Lote B — DESPLEGADO y validado (2026-06-27)
- **Moderación de centros:** el auto-registro entra como *pendiente* y NO aparece en el mapa hasta que un admin lo aprueba en `/acopio/centros` (Aprobar / Rechazar). Centros legacy/creados por admin siguen visibles.
- **Detección de duplicados por TELÉFONO** (no cédula — decisión del usuario: la cédula es sensible en VE). Normaliza el teléfono (solo dígitos) y marca `⚠ duplicado` en la gestión. **Cédula eliminada del formulario** (columna DB latente, sin migración destructiva).
- **Cantidad por insumo:** widget con cantidad → "Agua x 3".
- Layout de formularios a una columna en móvil; "Usar mi ubicación" (geolocalización) en el registro.
- E2E Playwright: pending→approve, dedupe por teléfono, widget de cantidad (`e2e/run-loteB.js`, `run-phone.js`).

### ✅ Lote C — DESPLEGADO y validado (2026-06-27) — OFFLINE-FIRST (prioridad del usuario)
- **PWA + Service Worker** (`/eden/acopio/sw`, scope `/eden/`): tras la 1ª carga, el home + la lista de centros + el formulario de reserva + Leaflet se sirven de caché **sin conexión**. Tiles vistos se cachean (áreas ya vistas se ven offline). Validado: con red OFF el home muestra los centros y "Cómo llegar".
- **Reservas offline con sincronización:** si no hay internet, la reserva se **encola** en `localStorage` y se envía sola al endpoint JSON `/eden/acopio/reservar_api` cuando vuelve la conexión. Validado E2E: cola→sync→inserción en servidor confirmada.
- **Telegram:** botón "Consultar por Telegram" (`t.me/iguanasos_bot`) en el home. (Token del bot: NO en el repo; irá en `.env` de cx53 en la fase del bot. El usuario decidió no revocarlo.)
- Manifest + iconos (instalable). `e2e/run-offline.js`, `e2e/run-capture.js`.

### Pendiente / diferido (no bloqueante)
- Columnas en inglés de las pantallas NATIVAS de Eden (Almacenes/Stock): traducción/ocultar (mayor esfuerzo, baja prioridad).
- Tiles del mapa offline solo para áreas ya vistas (limitación inherente; la lista textual + "Cómo llegar" es el camino offline fiable).
- `reservar_api` es público sin auth (igual que el formulario público) — añadir rate-limit/anti-abuso más adelante.
- Selector de idioma de una sola opción sigue visible (cosmético).
- Lote B opcional no elegido: campos de hogar/vulnerabilidad/sector; stock "reservado" real con descuento; reportes a donantes.
