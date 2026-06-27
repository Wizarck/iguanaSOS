# web2py URL routing: make Sahana Eden the default application,
# so https://<domain>/ goes straight to /eden instead of the web2py welcome app.
routers = dict(
    BASE=dict(
        default_application="eden",
    ),
)
