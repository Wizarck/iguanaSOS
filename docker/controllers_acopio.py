# -*- coding: utf-8 -*-
# Public reservations + centro-de-acopio self-registration for Red de Acopio.
# Plain web2py controllers: public functions are anonymous; management functions
# require login.
from collections import Counter

from gluon import current

SLOTS = ["Mañana (8am-12pm)", "Tarde (12pm-5pm)", "Noche (5pm-8pm)"]

# Distribution-update kinds (key -> label shown in the feed and the publish form).
KINDS = [
    ("salida", "🚚 Salida de camión"),
    ("compra", "🛒 Compra de insumos"),
    ("entrega", "✅ Entrega"),
    ("aviso", "📢 Aviso"),
]
KIND_MAP = dict(KINDS)
STATUS_MAP = {"programado": "Programado", "en_ruta": "En ruta", "entregado": "Entregado"}
PUBLIC_URL = "https://iguanasos.palafitofood.com/eden/acopio/novedades"


def _vet(dt):
    """ Format a UTC datetime in Venezuela time (UTC-4) for display. """
    import datetime
    if not dt:
        return ""
    return (dt - datetime.timedelta(hours=4)).strftime("%d/%m/%y %I:%M %p")


def _norm_phone(p):
    """ Normalise a phone for duplicate comparison (digits only). """
    return "".join(ch for ch in (p or "") if ch.isdigit())


def _level(q):
    """ Coarse public availability label (no exact stock counts). Mirrors the one
        in the Logistics home controller. """
    try:
        q = float(q)
    except Exception:
        return "Disponible"
    if q <= 0:
        return "Agotado"
    if q <= 10:
        return "Poco"
    return "Disponible"


def _centers():
    wtable = current.s3db.inv_warehouse
    rows = db(wtable.deleted != True).select(wtable.id, wtable.name, orderby=wtable.name)
    return [(str(r.id), r.name) for r in rows]


def _item_names():
    itable = current.s3db.supply_item
    rows = db(itable.deleted != True).select(itable.name, orderby=itable.name)
    return [r.name for r in rows if r.name]


def reservar():
    """ PUBLIC: a damnificado reserves supplies at a center. """
    centers = _centers()
    item_names = _item_names()
    if not centers:
        return dict(form=None, msg="Aún no hay centros de acopio registrados.",
                    item_names=item_names)
    cdict = dict(centers)
    form = SQLFORM.factory(
        Field("centro", requires=IS_IN_SET(cdict, zero="-- elige un centro --"),
              default=request.get_vars.center, label="Centro de acopio"),
        Field("full_name", label="Nombre completo", requires=IS_NOT_EMPTY()),
        Field("phone", label="Número telefónico", requires=IS_NOT_EMPTY()),
        Field("items_requested", "text", label="¿Qué insumos necesitas?",
              requires=IS_NOT_EMPTY()),
        Field("pickup_date", label="¿Qué día pasas a buscar? (ej. 30/06/2026)",
              requires=IS_NOT_EMPTY()),
        Field("pickup_slot", label="¿A qué hora puedes pasar?",
              requires=IS_IN_SET(SLOTS)),
        submit_button="Enviar reserva",
    )
    if form.process().accepted:
        db.acopio_reservation.insert(
            warehouse_id=int(form.vars.centro),
            center_name=cdict.get(form.vars.centro, ""),
            full_name=form.vars.full_name,
            phone=form.vars.phone,
            items_requested=form.vars.items_requested,
            pickup_date=form.vars.pickup_date,
            pickup_slot=form.vars.pickup_slot,
            status="pendiente",
        )
        db.commit()
        redirect(URL("reserva_ok"))
    return dict(form=form, msg=None, item_names=item_names)


def reserva_ok():
    return dict()


@auth.requires_login()
def reservas():
    """ Center/admin: list + manage reservations. """
    rt = db.acopio_reservation
    q = (rt.id > 0)
    fstatus = request.get_vars.status
    fcenter = request.get_vars.center
    if fstatus in ("pendiente", "entregado", "cancelado"):
        q &= (rt.status == fstatus)
    if fcenter:
        q &= (rt.warehouse_id == int(fcenter))
    rows = db(q).select(orderby=~rt.created_on)
    # Duplicate signal: a phone number with >1 non-cancelled reservation.
    active = db((rt.phone != None) & (rt.phone != "") &
                (rt.status != "cancelado")).select(rt.phone)
    counts = Counter(_norm_phone(r.phone) for r in active)
    dupe_phones = set(p for p, n in counts.items() if n > 1 and p)
    return dict(rows=rows, centers=_centers(),
                fstatus=fstatus or "", fcenter=fcenter or "",
                dupe_phones=dupe_phones, norm_phone=_norm_phone)


@auth.requires_login()
def set_status():
    rid = request.args(0)
    st = request.args(1)
    if rid and st in ("pendiente", "entregado", "cancelado"):
        db(db.acopio_reservation.id == rid).update(status=st)
        db.commit()
        session.flash = "Reserva marcada como %s" % st
    redirect(URL("reservas", vars=request.get_vars))


def registrar_centro():
    """ PUBLIC: register a new centro de acopio. It is created as PENDING and is
        NOT shown on the public map until an admin approves it (anti-fraud). """
    form = SQLFORM.factory(
        Field("center_name", label="Nombre del centro de acopio", requires=IS_NOT_EMPTY()),
        Field("contact_name", label="Nombre del responsable", requires=IS_NOT_EMPTY()),
        Field("phone", label="Teléfono de contacto", requires=IS_NOT_EMPTY()),
        Field("address", label="Dirección"),
        Field("lat", "double", label="Latitud (marca el mapa)",
              requires=IS_FLOAT_IN_RANGE(-90, 90, error_message="Marca el punto en el mapa")),
        Field("lon", "double", label="Longitud (marca el mapa)",
              requires=IS_FLOAT_IN_RANGE(-180, 180, error_message="Marca el punto en el mapa")),
        submit_button="Registrar centro",
    )
    if form.process().accepted:
        s3db = current.s3db
        org_id = s3db.org_organisation.insert(name=form.vars.center_name)
        loc_id = s3db.gis_location.insert(name=form.vars.center_name,
                                          lat=form.vars.lat, lon=form.vars.lon,
                                          addr_street=form.vars.address)
        wh_id = s3db.inv_warehouse.insert(name=form.vars.center_name,
                                          organisation_id=org_id,
                                          location_id=loc_id,
                                          phone1=form.vars.phone)
        s3db.update_super(s3db.inv_warehouse, dict(id=wh_id))
        # Mark as pending moderation.
        db.acopio_center.insert(warehouse_id=wh_id, approved=False,
                                contact_name=form.vars.contact_name)
        db.commit()
        redirect(URL("registro_ok"))
    return dict(form=form)


def registro_ok():
    return dict()


@auth.requires_login()
def centros():
    """ Admin: moderate self-registered centers (approve / reject pending ones). """
    ct = db.acopio_center
    wtable = current.s3db.inv_warehouse
    ltable = current.s3db.gis_location
    pending = db((ct.approved == False) & (ct.warehouse_id == wtable.id) &
                 (wtable.deleted != True) &
                 (wtable.location_id == ltable.id)).select(
        ct.id, ct.contact_name, ct.created_on,
        wtable.id, wtable.name, wtable.phone1,
        ltable.addr_street, ltable.lat, ltable.lon,
        orderby=~ct.created_on)
    return dict(pending=pending)


@auth.requires_login()
def set_center():
    """ Admin: approve or reject a pending center (args: <acopio_center.id> <action>). """
    cid = request.args(0)
    action = request.args(1)
    row = db(db.acopio_center.id == cid).select().first() if cid else None
    if row:
        if action == "approve":
            db(db.acopio_center.id == cid).update(approved=True)
            db.commit()
            session.flash = "Centro aprobado y publicado en el mapa."
        elif action == "reject":
            # Remove the warehouse (handles the org_site super-entity) + meta row.
            try:
                current.s3db.resource("inv_warehouse", id=row.warehouse_id).delete()
            except Exception:
                pass
            db(db.acopio_center.id == cid).delete()
            db.commit()
            session.flash = "Centro rechazado y eliminado."
    redirect(URL("centros"))


def centers_api():
    """ PUBLIC JSON: approved centers with coarse availability levels + location +
        phone. Backs the Telegram bot / MCP (same coarse policy as the public map:
        no exact stock counts). """
    import json
    response.headers["Content-Type"] = "application/json; charset=utf-8"
    response.headers["Access-Control-Allow-Origin"] = "*"
    s3db = current.s3db
    wt = s3db.inv_warehouse
    lt = s3db.gis_location
    iit = s3db.inv_inv_item
    sit = s3db.supply_item
    out = []
    q = (wt.deleted != True) & (wt.location_id == lt.id) & \
        (lt.lat != None) & (lt.lon != None)
    rows = db(q).select(wt.id, wt.name, wt.site_id, wt.phone1,
                        lt.lat, lt.lon, lt.addr_street, orderby=wt.name)
    for r in rows:
        wh = r.inv_warehouse
        loc = r.gis_location
        meta = db(db.acopio_center.warehouse_id == wh.id).select(
            db.acopio_center.approved, limitby=(0, 1)).first()
        if meta and not meta.approved:
            continue
        iq = (iit.site_id == wh.site_id) & (iit.deleted != True) & \
             (iit.quantity > 0) & (iit.item_id == sit.id)
        items = db(iq).select(sit.name, iit.quantity, orderby=sit.name)
        out.append({
            "id": wh.id, "name": wh.name,
            "lat": loc.lat, "lon": loc.lon,
            "addr": loc.addr_street or "", "phone": wh.phone1 or "",
            "items": [{"name": it.supply_item.name,
                       "level": _level(it.inv_inv_item.quantity)} for it in items],
        })
    return json.dumps({"centers": out})


def sw():
    """ PUBLIC: serve the service worker JS with a broad scope so it can control
        all /eden/ pages (the Service-Worker-Allowed header authorises this). """
    import os
    response.headers["Content-Type"] = "application/javascript; charset=utf-8"
    response.headers["Service-Worker-Allowed"] = "/eden/"
    response.headers["Cache-Control"] = "no-cache"
    path = os.path.join(request.folder, "static", "vendor", "pwa", "sw.js")
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        return "/* service worker unavailable */"


def reservar_api():
    """ PUBLIC JSON endpoint to create a reservation. Used by the offline queue to
        sync reservations made without connectivity once the internet returns. """
    import json
    response.headers["Content-Type"] = "application/json; charset=utf-8"
    # Prefer post_vars (form-encoded, what the offline client sends); fall back to
    # a raw JSON body (seek to 0: web2py may have already consumed the stream).
    data = dict(request.post_vars or {})
    if not data.get("centro"):
        try:
            body = request.body
            if body:
                body.seek(0)
                raw = body.read()
                if raw:
                    if isinstance(raw, bytes):
                        raw = raw.decode("utf-8")
                    data = json.loads(raw)
        except Exception:
            pass
    centro = data.get("centro")
    full_name = (data.get("full_name") or "").strip()
    phone = (data.get("phone") or "").strip()
    items = (data.get("items_requested") or "").strip()
    if not (centro and full_name and phone and items):
        return json.dumps({"ok": False, "error": "missing fields"})
    try:
        wid = int(centro)
    except Exception:
        return json.dumps({"ok": False, "error": "bad centro"})
    wt = current.s3db.inv_warehouse
    wh = db((wt.id == wid) & (wt.deleted != True)).select(wt.name, limitby=(0, 1)).first()
    if not wh:
        return json.dumps({"ok": False, "error": "centro not found"})
    db.acopio_reservation.insert(
        warehouse_id=wid, center_name=wh.name,
        full_name=full_name, phone=phone, items_requested=items,
        pickup_date=(data.get("pickup_date") or "").strip(),
        pickup_slot=(data.get("pickup_slot") or "").strip(),
        status="pendiente")
    db.commit()
    return json.dumps({"ok": True})


# ---------------------------------------------------------------------------
# Novedades: distribution updates feed (compras / salidas de camión / entregas)
# ---------------------------------------------------------------------------

def novedades():
    """ PUBLIC: read-only timeline of distribution updates. Optional ?kind= and
        ?center= filters. Pinned first, then newest first. """
    ut = db.acopio_update
    q = (ut.public == True)
    fkind = request.get_vars.kind
    fcenter = request.get_vars.center
    if fkind in KIND_MAP:
        q &= (ut.kind == fkind)
    if fcenter:
        try:
            q &= (ut.center_id == int(fcenter))
        except Exception:
            fcenter = ""
    rows = db(q).select(orderby=~ut.pinned | ~ut.created_on | ~ut.id, limitby=(0, 100))
    return dict(rows=rows, kinds=KINDS, kind_map=KIND_MAP, status_map=STATUS_MAP,
                fkind=fkind or "", fcenter=fcenter or "", centers=_centers(),
                vet=_vet, logged_in=(auth.user is not None))


def novedades_api():
    """ PUBLIC JSON: latest distribution updates. Backs the Telegram bot / MCP. """
    import json
    response.headers["Content-Type"] = "application/json; charset=utf-8"
    response.headers["Access-Control-Allow-Origin"] = "*"
    ut = db.acopio_update
    fcenter = request.get_vars.center
    q = (ut.public == True)
    if fcenter:
        try:
            q &= (ut.center_id == int(fcenter))
        except Exception:
            pass
    rows = db(q).select(orderby=~ut.pinned | ~ut.created_on | ~ut.id, limitby=(0, 30))
    out = [{
        "kind": r.kind, "label": KIND_MAP.get(r.kind, r.kind),
        "center": r.center_name or "", "cargo": r.cargo or "",
        "truck": r.truck_ref or "", "eta": r.eta or "",
        "status": STATUS_MAP.get(r.status or "", r.status or ""),
        "body": r.body or "", "when": _vet(r.created_on), "pinned": bool(r.pinned),
    } for r in rows]
    return json.dumps({"updates": out})


@auth.requires_login()
def publicar():
    """ Distribuidor/admin: publish a distribution update. Optionally broadcasts it
        to the public Telegram channel (no-op unless the env vars are configured). """
    cdict = dict(_centers())
    form = SQLFORM.factory(
        Field("kind", requires=IS_IN_SET(KIND_MAP, zero=None),
              default="salida", label="Tipo de novedad"),
        Field("center_id", requires=IS_EMPTY_OR(IS_IN_SET(cdict, zero="-- ninguno --")),
              label="Centro destino (opcional)"),
        Field("cargo", "text", label="Carga / insumos (ej. Agua 1.5L x500, Arroz x300)"),
        Field("truck_ref", label="Camión / placa (opcional)"),
        Field("eta", label="ETA / fecha (opcional, ej. mañana ~14:00)"),
        Field("status", requires=IS_EMPTY_OR(IS_IN_SET(STATUS_MAP)),
              label="Estado (opcional)"),
        Field("body", "text", label="Detalle (opcional)"),
        Field("pinned", "boolean", default=False, label="Destacar (fijar arriba)"),
        Field("notify", "boolean", default=True, label="Anunciar en Telegram"),
        submit_button="Publicar",
    )
    if form.process().accepted:
        cid = form.vars.center_id
        uid = db.acopio_update.insert(
            kind=form.vars.kind,
            center_id=(int(cid) if cid else None),
            center_name=(cdict.get(cid, "") if cid else ""),
            cargo=form.vars.cargo, truck_ref=form.vars.truck_ref,
            eta=form.vars.eta, status=form.vars.status, body=form.vars.body,
            public=True, pinned=bool(form.vars.pinned),
            created_by=(auth.user.id if auth.user else None))
        db.commit()
        flash = "Novedad publicada."
        if form.vars.notify:
            row = db(db.acopio_update.id == uid).select().first()
            if _broadcast_telegram(row):
                db(db.acopio_update.id == uid).update(notified=True)
                db.commit()
                flash += " Anunciada en Telegram."
            else:
                flash += " (Telegram no configurado: solo en la web.)"
        session.flash = flash
        redirect(URL("novedades"))
    recent = db(db.acopio_update.id > 0).select(
        orderby=~db.acopio_update.created_on, limitby=(0, 5))
    return dict(form=form, recent=recent, vet=_vet, kind_map=KIND_MAP)


def _h(s):
    """ Escape for Telegram HTML parse mode. """
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _broadcast_text(row):
    """ Render a distribution update as the message posted to the Telegram channel. """
    lines = ["<b>%s</b>" % KIND_MAP.get(row.kind, "📢 Novedad")]
    if row.center_name:
        arrow = "→ " if row.kind in ("salida", "entrega") else ""
        lines.append("%s<b>%s</b>" % (arrow, _h(row.center_name)))
    if row.cargo:
        lines.append("Carga: %s" % _h(row.cargo))
    bits = []
    if row.truck_ref:
        bits.append("Placa %s" % _h(row.truck_ref))
    if row.status:
        bits.append(STATUS_MAP.get(row.status, row.status))
    if row.eta:
        bits.append("ETA %s" % _h(row.eta))
    if bits:
        lines.append(" · ".join(bits))
    if row.body:
        lines.append(_h(row.body))
    lines.append("\nMás info: %s" % PUBLIC_URL)
    return "\n".join(lines)


def _broadcast_telegram(row):
    """ Best-effort broadcast to the public Telegram channel. Reads
        TELEGRAM_BOT_TOKEN + TELEGRAM_BROADCAST_CHAT from the environment; returns
        False (no-op) if either is missing or the API call fails. """
    import os
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat = os.environ.get("TELEGRAM_BROADCAST_CHAT")
    if not (token and chat):
        return False
    try:
        import requests
        r = requests.post(
            "https://api.telegram.org/bot%s/sendMessage" % token,
            json={"chat_id": chat, "text": _broadcast_text(row),
                  "parse_mode": "HTML", "disable_web_page_preview": True},
            timeout=10)
        return bool(r.ok and r.json().get("ok"))
    except Exception as e:
        try:
            current.log.error("Telegram broadcast failed: %s" % e)
        except Exception:
            pass
        return False
