# =============================================================================
#  GestEmp Pro — app/routes/api_routes.py
#  Endpoints JSON : /api/verifier, /api/seance, /api/creneaux_libres, /api/salles_libres
# =============================================================================

from datetime import datetime
from flask import Blueprint, request, jsonify

from app.services.db_service import get_conn, log_action
from app.services import svc
from app.models.edt_models import DemandeSeance

api_bp = Blueprint('api', __name__)


# ── Vérification live (modal saisie) ─────────────────────────────────────────

@api_bp.route('/api/verifier', methods=['POST'])
def api_verifier():
    # FIX CRITIQUE — get_json(silent=True) évite AttributeError si Content-Type absent
    d = request.get_json(silent=True)
    if not d:
        return jsonify({'ok': False, 'conflits': [], 'msg': 'JSON requis'}), 400

    demande = DemandeSeance(
        groupe      = d.get('groupe', ''),
        jour        = d.get('jour',   ''),
        creneau     = d.get('creneau', 0),
        formateur   = d.get('formateur', ''),
        espace      = d.get('espace', ''),
        type_seance = d.get('type', 'P'),
        exclude_id  = d.get('exclude_id'),
    )
    resultat = svc.valider_demande(demande)
    return jsonify({'conflits': resultat.conflits, 'ok': resultat.ok})


# ── Enregistrement d'une séance ───────────────────────────────────────────────

@api_bp.route('/api/seance', methods=['POST'])
def api_seance():
    # FIX CRITIQUE — get_json(silent=True) évite AttributeError si Content-Type absent
    d = request.get_json(silent=True)
    if not d:
        return jsonify({'ok': False, 'msg': 'JSON requis'}), 400

    # FIX CRITIQUE — .get() avec défauts, jamais d['clé'] (KeyError garanti sinon)
    groupe    = d.get('groupe',    '').strip()
    jour      = d.get('jour',      '').strip()
    creneau   = d.get('creneau',   0)
    formateur = d.get('formateur', '').strip()
    type_s    = str(d.get('type', 'P')).upper()
    espace    = '' if type_s == 'D' else d.get('espace', '')
    excl_id   = d.get('exclude_id')

    # FIX CRITIQUE — Validation des champs obligatoires avant traitement
    if not groupe or not jour or not creneau:
        return jsonify({'ok': False, 'msg': 'Champs obligatoires manquants (groupe, jour, creneau)'}), 400

    demande = DemandeSeance(
        groupe      = groupe,
        jour        = jour,
        creneau     = creneau,
        formateur   = formateur,
        espace      = espace,
        type_seance = type_s,
        exclude_id  = excl_id,
    )
    resultat = svc.valider_demande(demande)
    if not resultat.ok:
        return jsonify({'ok': False, 'conflits': resultat.conflits})

    with get_conn() as conn:
        conn.execute(
            'INSERT OR REPLACE INTO seances'
            '(groupe,jour,creneau,type,formateur,espace,date_modif) VALUES(?,?,?,?,?,?,?)',
            (
                groupe, jour, int(creneau),
                type_s, formateur, espace,
                datetime.now().strftime('%d/%m/%Y %H:%M'),
            )
        )

    salle_log = espace if espace else 'Distanciel (sans salle)'
    log_action(
        'Enregistrement seance',
        f'Groupe: {groupe} | {jour} Cr{creneau} | {formateur} | {salle_log}'
    )
    return jsonify({'ok': True})


# ── Suppression d'une séance ──────────────────────────────────────────────────

@api_bp.route('/api/seance/supprimer', methods=['POST'])
def api_supprimer():
    # FIX CRITIQUE — get_json(silent=True) évite AttributeError si Content-Type absent
    d = request.get_json(silent=True)
    if not d:
        return jsonify({'ok': False, 'msg': 'JSON requis'}), 400

    # FIX CRITIQUE — .get() avec défauts pour éviter KeyError
    groupe  = d.get('groupe',  '').strip()
    jour    = d.get('jour',    '').strip()
    creneau = d.get('creneau', 0)

    # FIX CRITIQUE — Validation champs obligatoires
    if not groupe or not jour or not creneau:
        return jsonify({'ok': False, 'msg': 'Champs obligatoires manquants'}), 400

    with get_conn() as conn:
        cur = conn.execute(
            'DELETE FROM seances WHERE groupe=? AND UPPER(jour)=? AND creneau=?',
            (groupe, jour.upper(), int(creneau))
        )
    if cur.rowcount > 0:
        log_action('Suppression seance', f'{groupe} | {jour} Cr{creneau}')
        return jsonify({'ok': True})
    return jsonify({'ok': False, 'msg': 'Introuvable'})


# ── Créneaux libres ───────────────────────────────────────────────────────────

@api_bp.route('/api/creneaux_libres')
def api_creneaux():
    groupe    = request.args.get('groupe',    '')
    jour      = request.args.get('jour',      '')
    formateur = request.args.get('formateur', '')
    espace    = request.args.get('espace',    '')
    type_s    = request.args.get('type',    'P').upper()
    result    = svc.creneaux_libres(groupe, jour, formateur, espace, type_s)
    return jsonify(result)


# ── Salles libres ─────────────────────────────────────────────────────────────

@api_bp.route('/api/salles_libres')
def api_salles_libres():
    jour    = request.args.get('jour',    '').upper()
    creneau = request.args.get('creneau', '')

    if not jour or not creneau:
        return jsonify([])

    with get_conn() as conn:
        salles_occupees = {
            row['espace']
            for row in conn.execute(
                'SELECT espace FROM seances WHERE UPPER(jour)=? AND creneau=?',
                (jour, int(creneau))
            ).fetchall()
        }
        salles_libres = [
            {'code': row['code'], 'nom': row['nom']}
            for row in conn.execute('SELECT code, nom FROM espaces ORDER BY code').fetchall()
            if row['code'] not in salles_occupees
        ]

    return jsonify(salles_libres)
