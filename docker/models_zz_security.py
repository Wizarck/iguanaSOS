# -*- coding: utf-8 -*-
# Baseline transport hardening. The app runs behind Cloudflare (TLS terminates at
# the edge; origin is plain HTTP on 127.0.0.1:8000), so we set these at the app
# layer to be sure they reach the browser regardless of edge config.
#
# Runs on every request (web2py loads models/*.py alphabetically; this is last).
try:
    # Mark the session cookie Secure (only sent over HTTPS).
    session.secure()
except Exception:
    pass

_h = response.headers
_h["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
_h["X-Content-Type-Options"] = "nosniff"
_h["X-Frame-Options"] = "SAMEORIGIN"
_h["Referrer-Policy"] = "strict-origin-when-cross-origin"
