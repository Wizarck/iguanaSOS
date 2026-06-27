# -*- coding: utf-8 -*-
# Custom table: reservations made by damnificados to pick up supplies at a
# centro de acopio. Loaded as a web2py model (every request) so db.acopio_reservation
# is always available to controllers and the homepage.
db.define_table(
    "acopio_reservation",
    Field("warehouse_id", "integer"),       # inv_warehouse.id of the center
    Field("center_name"),                   # snapshot for display
    Field("full_name"),                     # nombre completo del damnificado
    Field("cedula"),                         # DEPRECATED/unused (removed from UI 2026-06-27); dedupe is by phone
    Field("phone"),                         # numero telefonico (required; dedupe key)
    Field("items_requested", "text"),       # insumos solicitados (con cantidades)
    Field("pickup_date"),                   # fecha para pasar a buscar (texto)
    Field("pickup_slot"),                   # franja horaria
    Field("status", default="pendiente"),   # pendiente | entregado | cancelado
    Field("created_on", "datetime", default=request.utcnow),
    migrate=True,
    redefine=True,
)

# Moderation metadata for self-registered centers. A center is shown on the public
# map only when approved. Admin-created or legacy warehouses (no row here) are
# treated as approved; only public self-registrations start as approved=False.
db.define_table(
    "acopio_center",
    Field("warehouse_id", "integer"),       # inv_warehouse.id
    Field("approved", "boolean", default=False),
    Field("contact_name"),                  # responsable (kept private, for admin)
    Field("created_on", "datetime", default=request.utcnow),
    migrate=True,
    redefine=True,
)

# Distribution updates feed ("Novedades"): the distributor team posts what they
# buy, which trucks leave Maracaibo and to which centers, and what gets delivered.
# Public, read-only timeline; only logged-in distributors/admins can create rows.
db.define_table(
    "acopio_update",
    Field("kind", default="aviso"),          # compra | salida | entrega | aviso
    Field("center_id", "integer"),           # inv_warehouse.id of the destination (optional)
    Field("center_name"),                    # snapshot for display (survives center edits)
    Field("cargo", "text"),                  # insumos / cantidades (ej. "Agua 1.5L x500")
    Field("truck_ref"),                      # placa / identificador del camión (optional)
    Field("eta"),                            # ETA / fecha en texto libre (optional)
    Field("status"),                         # programado | en_ruta | entregado (optional)
    Field("body", "text"),                   # detalle libre (optional)
    Field("public", "boolean", default=True),    # shown on the public feed
    Field("pinned", "boolean", default=False),   # keep at the top
    Field("notified", "boolean", default=False), # broadcast to Telegram succeeded
    Field("created_by", "integer"),          # auth_user.id of the author
    Field("created_on", "datetime", default=request.utcnow),
    migrate=True,
    redefine=True,
)
