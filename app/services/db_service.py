# =============================================================================
#  GestEmp Pro — app/services/db_service.py
#  Couche d'accès à la base de données SQLite
# =============================================================================

import os
import sqlite3
from datetime import datetime

from app.config import DB_PATH, HEURE_DUR


# ── Connexion ─────────────────────────────────────────────────────────────────

def get_conn():
    """Ouvre et retourne une connexion SQLite configurée (WAL, FK, busy_timeout)."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA journal_mode=WAL')
    conn.execute('PRAGMA foreign_keys=ON')
    conn.execute('PRAGMA busy_timeout=5000')   # attendre 5s si DB verrouillée
    return conn


# ── Initialisation ────────────────────────────────────────────────────────────

def init_db():
    """Crée les tables si elles n'existent pas et insère les valeurs par défaut."""
    with get_conn() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS config (
                cle   TEXT PRIMARY KEY,
                valeur TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS groupes (
                code    TEXT PRIMARY KEY,
                niveau  TEXT DEFAULT '',
                filiere TEXT DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS formateurs (
                nom       TEXT PRIMARY KEY,
                prenom    TEXT DEFAULT '',
                matricule TEXT DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS espaces (
                code TEXT PRIMARY KEY,
                nom  TEXT DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS seances (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                groupe      TEXT NOT NULL,
                jour        TEXT NOT NULL,
                creneau     INTEGER NOT NULL,
                type        TEXT DEFAULT 'P',
                formateur   TEXT DEFAULT '',
                espace      TEXT DEFAULT '',
                date_modif  TEXT DEFAULT '',
                UNIQUE(groupe, jour, creneau)
            );
            CREATE TABLE IF NOT EXISTS journal (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                date    TEXT NOT NULL,
                action  TEXT NOT NULL,
                detail  TEXT DEFAULT ''
            );
        """)
        for cle, val in [('etablissement', 'ISTA SANIAT RMEL'),
                         ('annee', '2025/2026'),
                         ('semestre', 'Semestre 2')]:
            conn.execute(
                'INSERT OR IGNORE INTO config(cle,valeur) VALUES(?,?)',
                (cle, val)
            )


# ── Chargement ────────────────────────────────────────────────────────────────

def load():
    """Charge l'intégralité des données depuis la DB en un seul appel."""
    with get_conn() as conn:
        cfg        = {r['cle']: r['valeur']
                      for r in conn.execute('SELECT cle,valeur FROM config')}
        groupes    = [dict(r) for r in conn.execute(
            'SELECT code,niveau,filiere FROM groupes ORDER BY code')]
        formateurs = [dict(r) for r in conn.execute(
            'SELECT nom,prenom,matricule FROM formateurs ORDER BY nom')]
        espaces    = [dict(r) for r in conn.execute(
            'SELECT code,nom FROM espaces ORDER BY code')]
        seances    = [dict(r) for r in conn.execute(
            'SELECT id,groupe,jour,creneau,type,formateur,espace,date_modif FROM seances')]
        log        = [dict(r) for r in conn.execute(
            'SELECT date,action,detail FROM journal ORDER BY id DESC LIMIT 500')]
    return {
        'groupes':       groupes,
        'formateurs':    formateurs,
        'espaces':       espaces,
        'seances':       seances,
        'log':           log,
        'annee':         cfg.get('annee',        '2025/2026'),
        'semestre':      cfg.get('semestre',      'Semestre 2'),
        'etablissement': cfg.get('etablissement', 'ISTA SANIAT RMEL'),
    }


# ── Configuration ─────────────────────────────────────────────────────────────

def save_config(etablissement: str, annee: str, semestre: str):
    """Enregistre ou met à jour les paramètres généraux."""
    with get_conn() as conn:
        for cle, val in [('etablissement', etablissement),
                         ('annee',         annee),
                         ('semestre',      semestre)]:
            conn.execute(
                'INSERT OR REPLACE INTO config(cle,valeur) VALUES(?,?)',
                (cle, val)
            )


# ── Journal ───────────────────────────────────────────────────────────────────

def log_action(action: str, detail: str):
    """Ajoute une entrée dans le journal d'audit (max 500 lignes conservées)."""
    with get_conn() as conn:
        conn.execute(
            'INSERT INTO journal(date,action,detail) VALUES(?,?,?)',
            (datetime.now().strftime('%d/%m/%Y %H:%M:%S'), action, detail)
        )
        conn.execute(
            'DELETE FROM journal WHERE id NOT IN '
            '(SELECT id FROM journal ORDER BY id DESC LIMIT 500)'
        )


# ── Helpers statistiques ──────────────────────────────────────────────────────

def info_groupe(code: str):
    """Retourne (nb_séances, masse_horaire, dernière_modif) pour un groupe donné."""
    with get_conn() as conn:
        rows = conn.execute(
            'SELECT date_modif FROM seances WHERE groupe=?', (code,)
        ).fetchall()
    nb    = len(rows)
    dates = [r['date_modif'] for r in rows if r['date_modif']]
    return nb, round(nb * HEURE_DUR, 1), max(dates) if dates else ''


def compute_group_stats(seances: list) -> dict:
    """
    Calcule les stats de tous les groupes en 1 seule passe sur les séances
    (évite N requêtes SQL en boucle).
    Retourne : {code_groupe: (nb, masse_h, dernier_date)}
    """
    raw = {}
    for s in seances:
        raw.setdefault(s['groupe'], []).append(s)
    result = {}
    for grp, lst in raw.items():
        nb    = len(lst)
        dates = [s['date_modif'] for s in lst if s['date_modif']]
        result[grp] = (nb, round(nb * HEURE_DUR, 1), max(dates) if dates else '')
    return result
