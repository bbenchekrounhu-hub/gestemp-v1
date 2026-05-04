# =============================================================================
#  GestEmp Pro — app/routes/crud_routes.py
#  CRUD complet : Groupes, Formateurs, Espaces
# =============================================================================

from flask import Blueprint, render_template, request, redirect, url_for

from app.services.db_service import load, get_conn, log_action

crud_bp = Blueprint('crud', __name__)


# ══════════════════════════════════════════════════════════════════════════════
#  GROUPES
# ══════════════════════════════════════════════════════════════════════════════

@crud_bp.route('/groupes')
def liste_groupes():
    return render_template('crud_groupes.html', data=load())


@crud_bp.route('/groupes/ajouter', methods=['POST'])
def ajouter_groupe():
    code = request.form.get('code', '').strip().upper()
    if code:
        with get_conn() as conn:
            conn.execute(
                'INSERT OR IGNORE INTO groupes(code,niveau,filiere) VALUES(?,?,?)',
                (
                    code,
                    request.form.get('niveau',  '').strip(),
                    request.form.get('filiere', '').strip(),
                )
            )
        log_action('Ajout groupe', f'Groupe {code} ajoute')
    return redirect(url_for('crud.liste_groupes'))


@crud_bp.route('/groupes/modifier', methods=['POST'])
def modifier_groupe():
    code_old = request.form.get('code_old', '').strip()
    code_new = request.form.get('code',     '').strip().upper()
    with get_conn() as conn:
        if code_new and code_new != code_old:
            conn.execute(
                'UPDATE seances SET groupe=? WHERE groupe=?',
                (code_new, code_old)
            )
        conn.execute(
            'UPDATE groupes SET code=?,niveau=?,filiere=? WHERE code=?',
            (
                code_new or code_old,
                request.form.get('niveau',  '').strip(),
                request.form.get('filiere', '').strip(),
                code_old,
            )
        )
    log_action('Modification groupe', f'{code_old} -> {code_new}')
    return redirect(url_for('crud.liste_groupes'))


@crud_bp.route('/groupes/supprimer/<code>', methods=['POST'])  # FIX CRITIQUE — GET→POST (CSRF)
def supprimer_groupe(code):
    with get_conn() as conn:
        # FIX CRITIQUE — Suppression des séances orphelines avant suppression du groupe
        conn.execute('DELETE FROM seances WHERE groupe=?', (code,))
        conn.execute('DELETE FROM groupes WHERE code=?', (code,))
    log_action('Suppression groupe', f'Groupe {code} supprime (+ seances liees)')
    return redirect(url_for('crud.liste_groupes'))


# ══════════════════════════════════════════════════════════════════════════════
#  FORMATEURS
# ══════════════════════════════════════════════════════════════════════════════

@crud_bp.route('/formateurs/gestion')
def gestion_formateurs():
    return render_template('crud_formateurs.html', data=load())


@crud_bp.route('/formateurs/ajouter', methods=['POST'])
def ajouter_formateur():
    nom = request.form.get('nom', '').strip().upper()
    if nom:
        with get_conn() as conn:
            conn.execute(
                'INSERT OR IGNORE INTO formateurs(nom,prenom,matricule) VALUES(?,?,?)',
                (
                    nom,
                    request.form.get('prenom',    '').strip(),
                    request.form.get('matricule', '').strip(),
                )
            )
        log_action('Ajout formateur', f'{nom} ajoute')
    return redirect(url_for('crud.gestion_formateurs'))


@crud_bp.route('/formateurs/modifier', methods=['POST'])
def modifier_formateur():
    nom_old = request.form.get('nom_old', '').strip()
    nom_new = request.form.get('nom',     '').strip().upper()
    with get_conn() as conn:
        if nom_new and nom_new != nom_old:
            conn.execute(
                'UPDATE seances SET formateur=? WHERE formateur=?',
                (nom_new, nom_old)
            )
        conn.execute(
            'UPDATE formateurs SET nom=?,prenom=?,matricule=? WHERE nom=?',
            (
                nom_new or nom_old,
                request.form.get('prenom',    '').strip(),
                request.form.get('matricule', '').strip(),
                nom_old,
            )
        )
    log_action('Modification formateur', f'{nom_old} -> {nom_new}')
    return redirect(url_for('crud.gestion_formateurs'))


@crud_bp.route('/formateurs/supprimer/<nom>', methods=['POST'])  # FIX CRITIQUE — GET→POST (CSRF)
def supprimer_formateur(nom):
    with get_conn() as conn:
        # FIX CRITIQUE — Suppression des séances orphelines avant suppression du formateur
        conn.execute('DELETE FROM seances WHERE formateur=?', (nom,))
        conn.execute('DELETE FROM formateurs WHERE nom=?', (nom,))
    log_action('Suppression formateur', f'{nom} supprime (+ seances liees)')
    return redirect(url_for('crud.gestion_formateurs'))


# ══════════════════════════════════════════════════════════════════════════════
#  ESPACES
# ══════════════════════════════════════════════════════════════════════════════

@crud_bp.route('/espaces')
def liste_espaces():
    return render_template('crud_espaces.html', data=load())


@crud_bp.route('/espaces/ajouter', methods=['POST'])
def ajouter_espace():
    code = request.form.get('code', '').strip()
    if code:
        with get_conn() as conn:
            conn.execute(
                'INSERT OR IGNORE INTO espaces(code,nom) VALUES(?,?)',
                (code, request.form.get('nom', '').strip())
            )
        log_action('Ajout espace', f'Espace {code} ajoute')
    return redirect(url_for('crud.liste_espaces'))


@crud_bp.route('/espaces/modifier', methods=['POST'])
def modifier_espace():
    code_old = request.form.get('code_old', '').strip()
    code_new = request.form.get('code',     '').strip()
    nom_new  = request.form.get('nom',      '').strip()
    with get_conn() as conn:
        if code_new and code_new != code_old:
            conn.execute(
                'UPDATE seances SET espace=? WHERE espace=?',
                (code_new, code_old)
            )
        conn.execute(
            'UPDATE espaces SET code=?,nom=? WHERE code=?',
            (code_new or code_old, nom_new, code_old)
        )
    log_action('Modification espace', f'{code_old} -> {code_new}')
    return redirect(url_for('crud.liste_espaces'))


@crud_bp.route('/espaces/supprimer/<code>', methods=['POST'])  # FIX CRITIQUE — GET→POST (CSRF)
def supprimer_espace(code):
    with get_conn() as conn:
        # FIX CRITIQUE — Suppression des séances orphelines (espace=code) avant suppression
        conn.execute("UPDATE seances SET espace='' WHERE espace=?", (code,))
        conn.execute('DELETE FROM espaces WHERE code=?', (code,))
    log_action('Suppression espace', f'Espace {code} supprime (seances liees nettoyees)')
    return redirect(url_for('crud.liste_espaces'))
