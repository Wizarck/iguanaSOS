# -*- coding: utf-8 -*-
# Build-time patch of Eden's bundled Spanish translation file (languages/es.py):
#   - fixes the upstream typo "Usario" -> "Usuario" (login link + import users)
#   - adds a Spanish translation for the masthead subtitle that Eden renders via
#     current.T("Humanitarian Management System") (no es.py entry upstream, so it
#     showed in English).
# es.py is a single Python dict literal ({ ... }); we substitute the typo strings
# in place and append the missing key before the closing brace.
import io

P = "/opt/eden/languages/es.py"
s = io.open(P, encoding="utf-8").read()

s = s.replace("'Crear Nuevo Usario'", "'Crear Nuevo Usuario'")
s = s.replace("'Importar Usarios'", "'Importar Usuarios'")

if "'Humanitarian Management System':" not in s:
    t = s.rstrip()
    assert t.endswith("}"), "es.py is not a dict literal; aborting patch"
    t = t[:-1].rstrip()
    t += "\n'Humanitarian Management System': 'Coordinación de ayuda humanitaria',\n}\n"
    s = t

io.open(P, "w", encoding="utf-8").write(s)
print("[patch_translations] es.py patched OK")
