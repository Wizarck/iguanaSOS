# -*- coding: utf-8 -*-
# Bootstrap a Sahana Eden ADMIN user from environment variables.
# Run via: web2py.py -S eden -M -R applications/eden/private/create_admin.py
# Idempotent: skips if the user already exists.
#
# NOTE: the exact Eden auth API is verified during local bring-up; this script
# uses the documented helpers with a couple of fallbacks.

import os

email = os.environ.get("EDEN_ADMIN_EMAIL", "admin@acopio.local")
password = os.environ.get("EDEN_ADMIN_PASSWORD", "ChangeMe123!")
first = os.environ.get("EDEN_ADMIN_FIRST", "Admin")
last = os.environ.get("EDEN_ADMIN_LAST", "Acopio")

row = db(db.auth_user.email == email).select().first()
if row:
    user_id = row.id
    print("[create_admin] User already exists: %s (id=%s)" % (email, user_id))
else:
    user_id = None
    # Preferred: web2py's bare registration (handles password hashing correctly).
    try:
        u = auth.register_bare(first_name=first, last_name=last,
                               email=email, password=password)
        if u:
            user_id = u.id if hasattr(u, "id") else u["id"]
    except Exception as exc:  # noqa
        print("[create_admin] register_bare failed: %s" % exc)
    # Fallback: manual insert using the password field's own validator.
    if not user_id:
        req = db.auth_user.password.requires
        validators = req if isinstance(req, (list, tuple)) else [req]
        hashed = validators[0](password)[0]
        user_id = db.auth_user.insert(first_name=first, last_name=last,
                                      email=email, password=hashed)
    db.commit()
    print("[create_admin] Created user %s (id=%s)" % (email, user_id))

# Approve the account (clear the registration key) and grant the ADMIN role.
db(db.auth_user.id == user_id).update(registration_key="")
db.commit()
try:
    sr = auth.get_system_roles()
    auth.add_membership(sr.ADMIN, user_id)
    db.commit()
    print("[create_admin] ADMIN role granted to id=%s" % user_id)
except Exception as exc:  # noqa
    print("[create_admin] role assignment failed: %s" % exc)
