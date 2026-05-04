# app/services/__init__.py
# Instanciation unique du service EDT — partagée par toutes les routes
from app.services.db_service import get_conn
from app.services.edt_service import EdtService

svc = EdtService(get_conn)
