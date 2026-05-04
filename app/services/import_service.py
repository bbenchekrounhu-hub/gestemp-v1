# =============================================================================
#  GestEmp Pro — app/services/import_service.py
#  Import de données depuis un fichier Excel (.xlsx)
# =============================================================================

import openpyxl
from datetime import datetime

from app.services.db_service import get_conn
# FIX CRITIQUE — Import du service backup pour sauvegarde automatique avant import
from app.services.backup_service import create_backup


def importer_excel(filepath: str) -> int:
    """
    Importe toutes les données depuis un fichier Excel GestEmp.
    Efface et recharge : groupes, formateurs, espaces, seances, journal.
    Retourne le nombre de séances importées.
    """
    # FIX CRITIQUE — Sauvegarde automatique avant toute opération destructive
    # Si l'import échoue à mi-parcours, la restauration est possible depuis /admin/sauvegardes
    create_backup()
    wb = openpyxl.load_workbook(filepath, data_only=True)

    with get_conn() as conn:
        for t in ['groupes', 'formateurs', 'espaces', 'seances', 'journal']:
            conn.execute(f'DELETE FROM {t}')

        # ── Groupes ──────────────────────────────────────────────────────────
        if 'groupe' in wb.sheetnames:
            for row in wb['groupe'].iter_rows(min_row=2, values_only=True):
                if row[0]:
                    conn.execute(
                        'INSERT OR IGNORE INTO groupes(code,niveau,filiere) VALUES(?,?,?)',
                        (
                            str(row[0]).strip(),
                            str(row[1]).strip() if row[1] else '',
                            str(row[2]).strip() if row[2] else '',
                        )
                    )

        # ── Formateurs ────────────────────────────────────────────────────────
        if 'Formateurs' in wb.sheetnames:
            for row in wb['Formateurs'].iter_rows(min_row=2, values_only=True):
                if row[0]:
                    conn.execute(
                        'INSERT OR IGNORE INTO formateurs(nom,prenom,matricule) VALUES(?,?,?)',
                        (
                            str(row[0]).strip(),
                            str(row[1]).strip() if row[1] else '',
                            str(row[2]).strip() if row[2] else '',
                        )
                    )

        # ── Espaces ───────────────────────────────────────────────────────────
        if 'ESPACE' in wb.sheetnames:
            for row in wb['ESPACE'].iter_rows(min_row=2, values_only=True):
                if row[0]:
                    conn.execute(
                        'INSERT OR IGNORE INTO espaces(code,nom) VALUES(?,?)',
                        (
                            str(row[0]).strip(),
                            str(row[1]).strip() if row[1] else str(row[0]).strip(),
                        )
                    )

        # ── Séances ───────────────────────────────────────────────────────────
        if 'BD EMPLOI DU TEMPS' in wb.sheetnames:
            for row in wb['BD EMPLOI DU TEMPS'].iter_rows(min_row=2, values_only=True):
                if row[5]:
                    cr_local = row[11] if row[11] else (int(row[4] or 0) % 4 or 4)
                    conn.execute(
                        'INSERT OR IGNORE INTO seances'
                        '(groupe,jour,creneau,type,formateur,espace,date_modif) VALUES(?,?,?,?,?,?,?)',
                        (
                            str(row[5]).strip(),
                            str(row[3]).strip() if row[3] else '',
                            int(cr_local),
                            str(row[6]).strip() if row[6] else 'P',
                            str(row[7]).strip() if row[7] else '',
                            str(row[8]).strip() if row[8] else '',
                            datetime.now().strftime('%d/%m/%Y %H:%M'),
                        )
                    )

        # ── Journal (15 dernières feuilles Log_*) ─────────────────────────────
        log_sheets = sorted(
            [s for s in wb.sheetnames if s.startswith('Log_')],
            reverse=True
        )[:15]
        for ls in log_sheets:
            for row in wb[ls].iter_rows(min_row=2, values_only=True):
                if row[0] and row[2]:
                    dt     = row[0]
                    dt_str = (
                        dt.strftime('%d/%m/%Y %H:%M:%S')
                        if hasattr(dt, 'strftime') else str(dt)
                    )
                    conn.execute(
                        'INSERT INTO journal(date,action,detail) VALUES(?,?,?)',
                        (dt_str, str(row[2]) if row[2] else '', str(row[3]) if row[3] else '')
                    )

        conn.execute(
            'DELETE FROM journal WHERE id NOT IN '
            '(SELECT id FROM journal ORDER BY id DESC LIMIT 500)'
        )

    with get_conn() as conn:
        nb = conn.execute('SELECT COUNT(*) FROM seances').fetchone()[0]
    return nb
