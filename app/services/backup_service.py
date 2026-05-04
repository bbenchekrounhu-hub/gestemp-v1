# =============================================================================
#  GestEmp Pro — app/services/backup_service.py
#  Gestion des sauvegardes de la base de données
# =============================================================================

import os
import re
import shutil
from datetime import datetime

from app.config import DB_PATH, BACKUP_DIR
from app.services.db_service import log_action


# ── Helpers ───────────────────────────────────────────────────────────────────

def _parse_backup_datetime(fname: str):
    """
    Extrait le datetime depuis le NOM du fichier de sauvegarde.
    Formats reconnus :
      - gestemp_backup_YYYYMMDD_HHMMSS.db
      - avant_restauration_YYYYMMDD_HHMMSS.db
      - upload_YYYYMMDD_HHMMSS_*.db
      - *_YYYY-MM-DD_HH-MM*.db  (ancien format avec tirets)
    Si aucun pattern → retourne None (fallback sur mtime).
    """
    m = re.search(r'(\d{8})_(\d{6})', fname)
    if m:
        try:
            return datetime.strptime(m.group(1) + m.group(2), '%Y%m%d%H%M%S')
        except ValueError:
            pass
    m = re.search(r'(\d{4}-\d{2}-\d{2})_(\d{2}-\d{2}(?:-\d{2})?)', fname)
    if m:
        try:
            raw = m.group(1) + ' ' + m.group(2).replace('-', ':')
            fmt = '%Y-%m-%d %H:%M:%S' if raw.count(':') == 2 else '%Y-%m-%d %H:%M'
            return datetime.strptime(raw, fmt)
        except ValueError:
            pass
    return None


# ── API publique ──────────────────────────────────────────────────────────────

def create_backup() -> str:
    """Crée une sauvegarde datée de la base active dans BACKUP_DIR."""
    os.makedirs(BACKUP_DIR, exist_ok=True)
    timestamp       = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_filename = f'gestemp_backup_{timestamp}.db'
    backup_path     = os.path.join(BACKUP_DIR, backup_filename)
    shutil.copy(DB_PATH, backup_path)
    os.utime(backup_path, None)
    cleanup_backups()
    return backup_filename


def cleanup_backups(max_files: int = 20):
    """Supprime les sauvegardes les plus anciennes au-delà de max_files."""
    try:
        backups = list_backups()
        for bk in backups[max_files:]:
            fpath = os.path.join(BACKUP_DIR, bk['nom'])
            try:
                os.remove(fpath)
            except OSError:
                pass
    except Exception:
        pass


def list_backups() -> list:
    """
    Retourne la liste des fichiers .db du dossier BACKUP_DIR,
    triée par date (extraite du nom en priorité, sinon mtime),
    du plus récent au plus ancien.
    """
    backups = []
    if not os.path.isdir(BACKUP_DIR):
        return backups

    now = datetime.now()

    for fname in os.listdir(BACKUP_DIR):
        if not fname.lower().endswith('.db'):
            continue
        fpath = os.path.join(BACKUP_DIR, fname)
        try:
            stat   = os.stat(fpath)
            size_b = stat.st_size

            dt = _parse_backup_datetime(fname)
            if dt is None:
                dt = datetime.fromtimestamp(stat.st_mtime)

            age = (now - dt).days

            if size_b < 1024:
                size_str = f'{size_b} o'
            elif size_b < 1_048_576:
                size_str = f'{size_b / 1024:.1f} Ko'
            else:
                size_str = f'{size_b / 1_048_576:.2f} Mo'

            backups.append({
                'nom':          fname,
                'date':         dt.strftime('%d/%m/%Y  %H:%M:%S'),
                'date_iso':     dt.strftime('%Y-%m-%d %H:%M:%S'),
                '_dt':          dt,
                'taille':       size_str,
                'taille_bytes': size_b,
                'age_days':     max(age, 0),
                'recent':       age <= 7,
            })
        except Exception:
            continue

    backups.sort(key=lambda x: x['_dt'], reverse=True)

    for i, bk in enumerate(backups, 1):
        bk['id'] = i
        del bk['_dt']

    return backups


def restore_backup(safe_name: str) -> tuple[bool, str]:
    """
    Restaure une sauvegarde.
    Retourne (success: bool, message: str).
    """
    src = os.path.join(BACKUP_DIR, safe_name)
    if not os.path.isfile(src):
        return False, f'Erreur : fichier introuvable ({safe_name})'

    try:
        ts       = datetime.now().strftime('%Y%m%d_%H%M%S')
        pre_name = f'avant_restauration_{ts}.db'
        pre_path = os.path.join(BACKUP_DIR, pre_name)
        shutil.copy(DB_PATH, pre_path)
        os.utime(pre_path, None)

        shutil.copy(src, DB_PATH)
        os.utime(DB_PATH, None)

        log_action(
            'Restauration DB',
            f'Restauré depuis : {safe_name} | Sauvegarde auto créée : {pre_name}'
        )
        return True, (
            f'✅ Restauration réussie depuis « {safe_name} ». '
            f'Sauvegarde de sécurité créée : {pre_name}'
        )
    except Exception as e:
        return False, f'❌ Erreur lors de la restauration : {e}'


def delete_backup(safe_name: str) -> tuple[bool, str]:
    """Supprime définitivement un fichier de sauvegarde."""
    fpath = os.path.join(BACKUP_DIR, safe_name)
    if not os.path.isfile(fpath):
        return False, f'Fichier introuvable : {safe_name}'
    try:
        os.remove(fpath)
        log_action('Suppression backup', f'Fichier supprimé : {safe_name}')
        return True, f'🗑️ Sauvegarde « {safe_name} » supprimée.'
    except Exception as e:
        return False, f'❌ Erreur suppression : {e}'


def upload_backup(file_storage) -> tuple[bool, str]:
    """
    Importe un fichier .db externe dans le dossier backups.
    file_storage : objet werkzeug FileStorage.
    """
    if not file_storage or not file_storage.filename:
        return False, 'Aucun fichier sélectionné.'
    if not file_storage.filename.lower().endswith('.db'):
        return False, 'Format invalide. Seuls les fichiers .db sont acceptés.'
    try:
        os.makedirs(BACKUP_DIR, exist_ok=True)
        ts        = datetime.now().strftime('%Y%m%d_%H%M%S')
        orig_name = os.path.splitext(os.path.basename(file_storage.filename))[0][:40]
        safe_name = f'upload_{ts}_{orig_name}.db'
        dest      = os.path.join(BACKUP_DIR, safe_name)
        file_storage.save(dest)
        os.utime(dest, None)
        log_action('Upload backup', f'Fichier importé : {safe_name}')
        return True, f'✅ Fichier importé avec succès : {safe_name}'
    except Exception as e:
        return False, f'❌ Erreur upload : {e}'
