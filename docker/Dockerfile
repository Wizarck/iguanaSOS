# Sahana Eden (Logistics template) — runtime image.
# Builds web2py + Sahana Eden as a web2py application, served on :8000.
# The repo's own Dockerfile only builds docs, so we assemble the app image here.
FROM python:3.11-slim

# web2py pinned to the commit documented by the eden-asp setup guide.
# Bump these if the upstream setup guide changes.
ARG WEB2PY_COMMIT=49bb23c4
ARG EDEN_REF=master

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DEBIAN_FRONTEND=noninteractive

# System deps: git (to clone web2py/eden), build-essential + libgeos (Shapely/GIS),
# libxml2/libxslt (lxml). psycopg2-binary and most wheels need no -dev headers.
RUN apt-get update && apt-get install -y --no-install-recommends \
        git ca-certificates build-essential \
        libgeos-dev libxml2-dev libxslt1-dev \
    && rm -rf /var/lib/apt/lists/*

# --- web2py (the framework Sahana Eden runs on) ---
WORKDIR /opt
RUN git clone https://github.com/web2py/web2py.git && \
    cd web2py && git reset --hard ${WEB2PY_COMMIT} && \
    git submodule update --init --recursive

# --- Sahana Eden mounted as a web2py application ---
RUN git clone --depth 1 --recursive --branch ${EDEN_REF} \
        https://github.com/sahana/eden.git /opt/eden && \
    ln -s /opt/eden /opt/web2py/applications/eden

# --- Python dependencies: core (requirements.txt) + the functional subset of
#     optional_requirements.txt. GDAL/selenium/tweepy/pyserial omitted for the MVP
#     (GDAL is only needed for shapefile import; Shapely covers core GIS). ---
RUN pip install --no-cache-dir \
        python-dateutil lxml requests \
        openpyxl geopy Shapely Pillow reportlab \
        xlwt xlrd pyparsing sgmllib3k \
        psycopg2-binary

# UTF-8 everywhere: Eden reads config + prepopulate CSVs with the default locale,
# and our data (Spanish, accented place names) is non-ASCII. Without this the
# first-run check fails with UnicodeDecodeError. Placed after the heavy layers so
# the build cache (web2py/eden clone + pip) is preserved.
ENV PYTHONUTF8=1 \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8

# --- our config + bootstrap helpers ---
COPY routes.py        /opt/web2py/routes.py
COPY 000_config.py    /opt/eden/models/000_config.py
COPY create_admin.py  /opt/eden/private/create_admin.py
COPY seed_homepage.py /opt/eden/private/seed_homepage.py
COPY seed_items.py    /opt/eden/private/seed_items.py
# Public homepage with a map of collection centers (overrides the Logistics template)
COPY Logistics_controllers.py /opt/eden/modules/templates/Logistics/controllers.py
COPY Logistics_index.html     /opt/eden/modules/templates/Logistics/views/index.html
# Custom reservations + center self-registration (model + controller + views)
COPY models_zz_acopio.py              /opt/eden/models/zz_acopio.py
COPY models_zz_security.py            /opt/eden/models/zz_security.py
COPY controllers_acopio.py            /opt/eden/controllers/acopio.py
COPY views_acopio_reservar.html          /opt/eden/views/acopio/reservar.html
COPY views_acopio_reserva_ok.html        /opt/eden/views/acopio/reserva_ok.html
COPY views_acopio_reservas.html          /opt/eden/views/acopio/reservas.html
COPY views_acopio_registrar_centro.html  /opt/eden/views/acopio/registrar_centro.html
COPY views_acopio_registro_ok.html       /opt/eden/views/acopio/registro_ok.html
COPY views_acopio_centros.html           /opt/eden/views/acopio/centros.html
COPY views_acopio_novedades.html         /opt/eden/views/acopio/novedades.html
COPY views_acopio_publicar.html          /opt/eden/views/acopio/publicar.html
# Self-hosted front-end assets, served at /eden/static/vendor/:
#  - leaflet/  : Leaflet (drops the unpkg CDN single-point-of-failure; unpkg can
#                be slow/blocked in Venezuela)
#  - pwa/      : service worker + manifest + client (offline-first for damnificados)
COPY vendor   /opt/eden/static/vendor
# Patch Eden's bundled Spanish file (typo "Usario"->"Usuario" + subtitle string).
COPY patch_translations.py /opt/patch_translations.py
RUN python3 /opt/patch_translations.py
COPY entrypoint.sh    /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

WORKDIR /opt/web2py
EXPOSE 8000
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
