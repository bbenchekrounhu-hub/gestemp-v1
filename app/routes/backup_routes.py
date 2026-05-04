# =============================================================================
#  GestEmp Pro — app/routes/backup_routes.py
#  Routes : /admin/sauvegardes + /create-backup
# =============================================================================

import os
from flask import (Blueprint, render_template, request,
                   redirect, url_for, flash, send_from_directory)

from app.config import BACKUP_DIR
from app.services.db_service import load
from app.services.backup_service import (
    create_backup, list_backups,
    restore_backup, delete_backup, upload_backup,
)

backup_bp = Blueprint('backup', __name__)


# ── Page de gestion ───────────────────────────────────────────────────────────

@backup_bp.route('/admin/sauvegardes')
def gestion_sauvegardes():
    return render_template('gestion_sauvegardes.html',
                           data=load(), backups=list_backups())


# ── Créer une sauvegarde ──────────────────────────────────────────────────────

@backup_bp.route('/create-backup')
def admin_create_backup():
    try:
        filename = create_backup()
        flash(f'Sauvegarde créée avec succès : {filename}', 'success')
    except Exception as e:
        flash(f'Erreur backup : {str(e)}', 'danger')
    return redirect(url_for('backup.gestion_sauvegardes'))


# ── Restaurer ─────────────────────────────────────────────────────────────────

@backup_bp.route('/admin/restore/<filename>', methods=['POST'])
def restore_backup_route(filename):
    safe_name       = os.path.basename(filename)
    success, msg    = restore_backup(safe_name)
    flash(msg, 'success' if success else 'danger')
    return redirect(url_for('backup.gestion_sauvegardes'))


# ── Supprimer ─────────────────────────────────────────────────────────────────

@backup_bp.route('/admin/backup/supprimer/<filename>', methods=['POST'])
def supprimer_backup(filename):
    safe_name    = os.path.basename(filename)
    success, msg = delete_backup(safe_name)
    flash(msg, 'success' if success else 'danger')
    return redirect(url_for('backup.gestion_sauvegardes'))


# ── Télécharger ───────────────────────────────────────────────────────────────

@backup_bp.route('/admin/backup/download/<filename>')
def download_backup(filename):
    safe_name = os.path.basename(filename)
    if not os.path.isfile(os.path.join(BACKUP_DIR, safe_name)):
        flash(f'Fichier introuvable : {safe_name}', 'danger')
        return redirect(url_for('backup.gestion_sauvegardes'))
    return send_from_directory(
        os.path.abspath(BACKUP_DIR),
        safe_name,
        as_attachment=True
    )


# ── Uploader ──────────────────────────────────────────────────────────────────

@backup_bp.route('/admin/backup/upload', methods=['POST'])
def upload_backup_route():
    f            = request.files.get('backup_file')
    success, msg = upload_backup(f)
    flash(msg, 'success' if success else ('warning' if 'sélectionné' in msg else 'danger'))
    return redirect(url_for('backup.gestion_sauvegardes'))
