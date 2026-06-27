# -*- coding: utf-8 -*-
# Idempotent: seed the common supply items (insumos) so they're available for
# inventory and for the reservation autocomplete. Safe to re-run.
# Run via: web2py.py -S eden -M -R applications/eden/private/seed_items.py
from gluon import current

s3db = current.s3db
db = current.db

ITEMS = [
    "Agua",
    "Envoplast",
    "Brochas de cocina",
    "Paños",
    "Sal",
    "Onoto",
    "Cambros (bandejas de horno grandes)",
    "Toallín secante (papel absorbente)",
    "Azúcar",
    "Tirro de papel",
    "Tirro de embalaje",
    "Marcadores y bolígrafos",
    "Extensiones",
    "Vasos plásticos",
    "Papel aluminio",
    "Trapos de coleto",
]

itable = s3db.supply_item
ptable = s3db.supply_item_pack
created = 0
for nm in ITEMS:
    row = db(itable.name == nm).select(itable.id, limitby=(0, 1)).first()
    if row:
        iid = row.id
    else:
        iid = itable.insert(name=nm, um="piece")
        s3db.update_super(itable, dict(id=iid))
        created += 1
    # ensure a default pack exists (needed to put the item into inventory)
    if not db(ptable.item_id == iid).count():
        ptable.insert(item_id=iid, name="piece", quantity=1)
db.commit()
print("[seed_items] created=%s total_items=%s" % (created, db(itable.id > 0).count()))
