# -*- coding: utf-8 -*-
#
# Sahana Eden MACHINE configuration for the "Red de Acopio" project
# (Maracaibo -> Caracas humanitarian distribution).
#
# Secrets/host values come from environment variables (see .env.example).
#
# CRITICAL: this file MUST call settings.import_template(). That call is what
# runs the deployment template's config() (which enables modules, builds the
# menu, and sets the security policy). Eden does NOT call it automatically --
# the canonical modules/templates/000_config.py calls it at line 211, and a
# machine config that omits it boots with only the default modules and no menu.
# Branding/locale overrides go AFTER that call so they take precedence.

import os
from collections import OrderedDict

# -----------------------------------------------------------------------------
# Deployment template: "Logistics"
# Enables org, inv, supply, req, asset, gis, pr, hrm, cms, doc, msg.
# -----------------------------------------------------------------------------
settings.base.template = "Logistics"

# -----------------------------------------------------------------------------
# Database (PostgreSQL / PostGIS) -- machine-specific, set before template import.
# -----------------------------------------------------------------------------
settings.database.db_type = "postgres"
settings.database.host = os.environ.get("EDEN_DB_HOST", "db")
settings.database.port = int(os.environ.get("EDEN_DB_PORT", "5432"))
settings.database.database = os.environ.get("EDEN_DB_NAME", "eden")
settings.database.username = os.environ.get("EDEN_DB_USER", "eden")
settings.database.password = os.environ.get("EDEN_DB_PASSWORD", "eden")
settings.database.pool_size = int(os.environ.get("EDEN_DB_POOL", "20"))

# Run schema migrations (needed on first run and after upgrades).
settings.base.migrate = os.environ.get("EDEN_MIGRATE", "True") == "True"

# Public URL (used to build links/emails). Behind Cloudflare Tunnel = https domain.
settings.base.public_url = os.environ.get("EDEN_PUBLIC_URL", "http://127.0.0.1:8000")

# -----------------------------------------------------------------------------
# Load the deployment template's config() -- enables modules, menu, ACLs, etc.
# -----------------------------------------------------------------------------
settings.import_template()

# -----------------------------------------------------------------------------
# Our overrides -- AFTER import_template so they win over the template defaults.
# -----------------------------------------------------------------------------
# Branding
settings.base.system_name = os.environ.get("EDEN_SYSTEM_NAME",
                                           "Red de Acopio - Maracaibo a Caracas")
settings.base.system_name_short = os.environ.get("EDEN_SYSTEM_NAME_SHORT", "Acopio SOS")

# Localisation: Spanish ONLY (Venezuela). Offering "en" let browsers with an
# English Accept-Language negotiate English (the <html lang> is
# T.accepted_language), leaking an English UI/subtitle to many users. Pinning to
# a single language forces lang="es" for everyone and drops the language selector.
settings.L10n.default_language = "es"
settings.L10n.languages = OrderedDict([
    ("es", "Español"),
])
settings.L10n.utc_offset = "-0400"          # VET (Venezuela)
settings.L10n.default_country = "VE"
settings.L10n.default_languages = ["es"]

# -----------------------------------------------------------------------------
# Markers read by Eden's UpdateCheck (plain text scan of this file).
# -----------------------------------------------------------------------------
FINISHED_EDITING_CONFIG_FILE = True
VERSION = 1
