# Production gunicorn settings.
bind = "0.0.0.0:8080"
workers = 4          # raised from 1 in release 2.6
threads = 2
timeout = 30
wsgi_app = "ledger.wsgi:app"
