# -*- coding: utf-8 -*-
# Custom PUBLIC home page for Red de Acopio. Overrides the Logistics template's
# controllers.py in the image. Shows:
#   - an editable intro (CMS post, module=default / resource=index)
#   - action buttons (reservar insumos / registrar centro / gestionar reservas)
#   - a PUBLIC map of centros de acopio with their inventory, last-updated time,
#     and pending-reservation count (Leaflet)
#
# Centers/inventory/reservations are queried with raw DAL queries server-side, so
# they are visible to ANONYMOUS visitors regardless of the (policy 6) resource ACLs.
import json
import datetime

from gluon import current, URL, A, DIV, XML
from core import CustomController

THEME = "Logistics"


def _level(q):
    """ Coarse public availability label (hides exact stock counts: a public
        "120 aguas here" signals a center for looting/targeting). """
    try:
        q = float(q)
    except Exception:
        return "Disponible"
    if q <= 0:
        return "Agotado"
    if q <= 10:
        return "Poco"
    return "Disponible"


class index(CustomController):
    """ Custom Home Page with a public map of collection centers """

    def __call__(self):
        db = current.db
        s3db = current.s3db
        T = current.T
        settings = current.deployment_settings
        output = {}

        # ---- editable intro (CMS) ----
        item = ""
        if settings.has_module("cms"):
            try:
                roles = current.session.s3.roles or []
                is_admin = current.auth.get_system_roles().ADMIN in roles
                table = s3db.cms_post
                ltable = s3db.cms_post_module
                query = (ltable.module == "default") & \
                        ((ltable.resource == None) | (ltable.resource == "index")) & \
                        (ltable.post_id == table.id) & \
                        (table.deleted != True)
                row = db(query).select(table.body, table.id, limitby=(0, 1)).first()
                if row:
                    body = DIV(XML(row.body))
                    if is_admin:
                        item = DIV(body, A(T("Editar"),
                                           _href=URL(c="cms", f="post",
                                                     args=[row.id, "update"]),
                                           _class="action-btn"))
                    else:
                        item = body
            except Exception as e:
                current.log.error("Home intro (CMS) failed: %s" % e)
        output["item"] = item

        # action URLs (the custom acopio controller)
        output["reservar_url"] = URL(c="acopio", f="reservar")
        output["registrar_url"] = URL(c="acopio", f="registrar_centro")
        output["reservas_url"] = URL(c="acopio", f="reservas")

        # ---- public centers + inventory + freshness + pending reservations ----
        centers = []
        try:
            wtable = s3db.inv_warehouse
            ltable2 = s3db.gis_location
            iitable = s3db.inv_inv_item
            sitable = s3db.supply_item
            q = (wtable.deleted != True) & \
                (wtable.location_id == ltable2.id) & \
                (ltable2.lat != None) & (ltable2.lon != None)
            rows = db(q).select(wtable.id, wtable.name, wtable.site_id,
                                wtable.phone1, wtable.email,
                                ltable2.lat, ltable2.lon, ltable2.addr_street,
                                orderby=wtable.name)
            for r in rows:
                wh = r.inv_warehouse
                loc = r.gis_location
                # Hide self-registered centers still pending moderation. Legacy /
                # admin-created warehouses (no acopio_center row) stay visible.
                try:
                    meta = db(db.acopio_center.warehouse_id == wh.id).select(
                        db.acopio_center.approved, limitby=(0, 1)).first()
                    if meta and not meta.approved:
                        continue
                except Exception:
                    pass
                iq = (iitable.site_id == wh.site_id) & \
                     (iitable.deleted != True) & \
                     (iitable.quantity > 0) & \
                     (iitable.item_id == sitable.id)
                items = db(iq).select(sitable.name, iitable.quantity,
                                      orderby=sitable.name)
                # last-updated (VET = UTC-4)
                last = ""
                upd = db((iitable.site_id == wh.site_id) & (iitable.deleted != True)).select(
                    iitable.modified_on, orderby=~iitable.modified_on, limitby=(0, 1)).first()
                if upd and upd.modified_on:
                    vet = upd.modified_on - datetime.timedelta(hours=4)
                    last = vet.strftime("%d/%m/%y %I:%M %p")
                centers.append({
                    "id": wh.id,
                    "name": wh.name,
                    "lat": loc.lat,
                    "lon": loc.lon,
                    "addr": loc.addr_street or "",
                    "phone": wh.phone1 or "",
                    "updated": last,
                    # NOTE: exact quantities and pending-reservation counts are
                    # intentionally NOT exposed publicly (looting/targeting risk).
                    # Centers see real numbers in /acopio/reservas (login-gated).
                    "items": [{"name": it.supply_item.name,
                               "level": _level(it.inv_inv_item.quantity)} for it in items],
                })
        except Exception as e:
            current.log.error("Home centers query failed: %s" % e)
        # Script-safe JSON: escape <, >, & so an attacker-controlled center name
        # (anonymous registration) cannot break out of the inline <script> with
        # "</script>". \uXXXX is valid JSON and decodes back to the real chars at
        # runtime, so the client-side esc() still sees the true value.
        safe = json.dumps(centers).replace("<", "\\u003c") \
                                  .replace(">", "\\u003e") \
                                  .replace("&", "\\u0026")
        output["centers_json"] = XML(safe)
        output["n_centers"] = len(centers)

        # ---- latest distribution updates (home "Novedades" strip) ----
        output["novedades_url"] = URL(c="acopio", f="novedades")
        updates = []
        try:
            ut = db.acopio_update
            ico = {"salida": "\U0001F69A", "compra": "\U0001F6D2",
                   "entrega": "✅", "aviso": "\U0001F4E2"}
            sts = {"en_ruta": "en ruta", "programado": "programado",
                   "entregado": "entregado"}
            urows = db(ut.public == True).select(
                ut.kind, ut.center_name, ut.cargo, ut.status, ut.eta, ut.body,
                orderby=~ut.pinned | ~ut.created_on | ~ut.id, limitby=(0, 3))
            for u in urows:
                if u.kind == "salida":
                    txt = "Camión" + ((" → " + u.center_name) if u.center_name else "")
                    extra = []
                    if u.status:
                        extra.append(sts.get(u.status, u.status))
                    if u.eta:
                        extra.append("ETA " + u.eta)
                    if extra:
                        txt += " (" + " · ".join(extra) + ")"
                elif u.kind == "compra":
                    txt = "Compra: " + (u.cargo or u.body or "")
                elif u.kind == "entrega":
                    txt = "Entregado" + ((" en " + u.center_name) if u.center_name else "") \
                          + ((": " + u.cargo) if u.cargo else "")
                else:
                    txt = u.body or u.cargo or "Aviso"
                updates.append({"icon": ico.get(u.kind, "\U0001F4E2"),
                                "text": (txt or "")[:90]})
        except Exception as e:
            current.log.error("Home updates query failed: %s" % e)
        output["updates"] = updates

        self._view(THEME, "index.html")
        return output
