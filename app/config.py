# =============================================================================
#  GestEmp Pro — app/config.py
#  Toutes les constantes globales de l'application
# =============================================================================

import os

# ── Chemins ──────────────────────────────────────────────────────────────────
BASE_DIR   = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DB_PATH    = os.path.join(BASE_DIR, 'data', 'gestemp.db')
BACKUP_DIR = os.path.join(BASE_DIR, 'backups')

# ── Métier EDT ────────────────────────────────────────────────────────────────
JOURS     = ['LUNDI', 'MARDI', 'MERCREDI', 'JEUDI', 'VENDREDI', 'SAMEDI']
CRENEAUX  = {
    1: ('08:30', '11:00'),
    2: ('11:00', '13:30'),
    3: ('13:30', '16:00'),
    4: ('16:00', '18:30'),
}
HEURE_DUR = 2.5  # durée d'un créneau en heures

# ── Sécurité ──────────────────────────────────────────────────────────────────
SECRET_KEY = os.environ.get('SECRET_KEY', 'gestemp_ista_2026_dev')

# ── Options wkhtmltopdf ───────────────────────────────────────────────────────
WKHTML_OPTS = {
    'page-size':               'A4',
    'orientation':             'Landscape',
    'margin-top':              '8mm',
    'margin-bottom':           '8mm',
    'margin-left':             '8mm',
    'margin-right':            '8mm',
    'encoding':                'UTF-8',
    'no-outline':              None,
    'quiet':                   '',
    'enable-local-file-access': None,
    
}
