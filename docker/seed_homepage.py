# -*- coding: utf-8 -*-
# Idempotent: publish the 3-role "Guia rapida" as the Eden homepage content
# (a cms_post linked to module=default, resource=index -- rendered by the
# Logistics custom index controller, visible to anonymous visitors).
# Run via: web2py.py -S eden -M -R applications/eden/private/seed_homepage.py

from gluon import current

s3db = current.s3db
db = current.db

BODY = '''<div style="max-width:920px;margin:0 auto;line-height:1.5;">
<p style="font-size:17px;margin:0 0 8px;"><b>&iquest;Necesitas ayuda?</b> Busca el centro de acopio m&aacute;s cercano en el mapa de abajo y reserva lo que necesitas. El centro te llamar&aacute; para coordinar la entrega.</p>
<details>
<summary style="cursor:pointer;color:#0b5fa4;font-weight:bold;">&iquest;C&oacute;mo funciona? (para centros y equipo de distribuci&oacute;n)</summary>
<div style="margin-top:8px;">
<h3>&#127968; Centros de acopio (Caracas)</h3>
<ul>
<li><b>Registra tu centro</b> para que aparezca en el mapa.</li>
<li>Carga lo que tienes disponible y atiende las reservas de la gente desde <b>Gestiona tus reservas</b>.</li>
</ul>
<h3>&#128666; Equipo de distribuci&oacute;n (Maracaibo)</h3>
<ul>
<li>Inicia sesi&oacute;n para ver todos los pedidos y organizar compras y env&iacute;os desde Maracaibo.</li>
<li>Da de alta nuevos centros y el cat&aacute;logo de art&iacute;culos.</li>
</ul>
</div>
</details>
</div>'''

table = s3db.cms_post
ltable = s3db.cms_post_module
q = (ltable.module == "default") & ((ltable.resource == None) | (ltable.resource == "index")) & \
    (ltable.post_id == table.id) & (table.deleted != True)
existing = db(q).select(table.id, limitby=(0, 1)).first()
if existing:
    db(table.id == existing.id).update(body=BODY)
    db.commit()
    print("[seed_homepage] updated post id=%s" % existing.id)
else:
    fields = {"body": BODY}
    if "name" in table.fields:  fields["name"] = "Guia rapida"
    if "title" in table.fields: fields["title"] = "Guia rapida"
    pid = table.insert(**fields)
    ltable.insert(post_id=pid, module="default", resource="index")
    db.commit()
    print("[seed_homepage] created post id=%s" % pid)
