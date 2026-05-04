# =============================================================================
#  GestEmp Pro — app/routes/pdf_routes.py
#  Routes PDF batch + routes d'impression navigateur
# =============================================================================

from datetime import datetime
from flask import Blueprint, request, redirect, url_for, render_template, Response
import os
from flask import current_app

from app.config import JOURS, CRENEAUX, HEURE_DUR
from app.services.db_service import load
from app.services.pdf_service import (
    _build_espaces_nom, _build_pdf_seances_idx, render_pdf_from_template
)

pdf_bp = Blueprint('pdf', __name__)


# ── PDF batch Groupes ─────────────────────────────────────────────────────────

@pdf_bp.route('/pdf/groupes')
def pdf_groupes():
    data  = load()
    codes = request.args.getlist('codes')
    groupes = [g for g in data['groupes'] if not codes or g['code'] in codes]

    espaces_nom     = _build_espaces_nom(data)
    seances_idx_all = _build_pdf_seances_idx(data['seances'], espaces_nom, 'groupe')

    items = [
        {
            'grp':     grp,
            'idx':     seances_idx_all.get(grp['code'], {}),
            'total_h': round(len(seances_idx_all.get(grp['code'], {})) * HEURE_DUR, 1),
        }
        for grp in groupes
    ]

    if not items:
        return 'Aucun groupe', 404

    pdf_bytes = render_pdf_from_template('pdf_batch_groupes.html', {
        'data':     data,
        'items':    items,
        'jours':    JOURS,
        'creneaux': CRENEAUX,
    })

    fname = f"EDT_Groupes_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
    return Response(
        pdf_bytes,
        mimetype='application/pdf',
        headers={'Content-Disposition': f'attachment; filename={fname}'}
    )


# ── PDF batch Formateurs ──────────────────────────────────────────────────────

@pdf_bp.route('/pdf/formateurs')
def pdf_formateurs():
    
    data = load()
    noms = request.args.getlist('noms')
    formateurs = [f for f in data['formateurs'] if not noms or f['nom'] in noms]

    espaces_nom      = _build_espaces_nom(data)
    seances_par_form = _build_pdf_seances_idx(data['seances'], espaces_nom, 'formateur')

    items = [
        {
            'form':    form,
            'idx':     seances_par_form.get(form['nom'], {}),
            'total_h': round(len(seances_par_form.get(form['nom'], {})) * HEURE_DUR, 1),
        }
        for form in formateurs
    ]

    if not items:
        return 'Aucun formateur', 404
    logo_path = os.path.join(current_app.root_path, 'static/logo/logo.png')
    logo_path = 'file:///' + logo_path.replace("\\", "/")
    pdf_bytes = render_pdf_from_template('pdf_batch_formateurs.html', {
        'data':     data,
        'items':    items,
        'jours':    JOURS,
        'creneaux': CRENEAUX,
        'logo_path': logo_path
    })

    fname = f"EDT_Formateurs_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf"
    return Response(
        pdf_bytes,
        mimetype='application/pdf',
        headers={'Content-Disposition': f'attachment; filename={fname}'}
    )


# ── Impression navigateur Groupe ──────────────────────────────────────────────

@pdf_bp.route('/print/groupe/<code>')
def print_groupe(code):
    data = load()
    idx  = {
        f"{s['jour']}|{s['creneau']}": s
        for s in data['seances'] if s['groupe'] == code
    }
    grp = next(
        (g for g in data['groupes'] if g['code'] == code),
        {'code': code, 'niveau': '', 'filiere': ''}
    )
    nb_s = len(idx)
    return render_template('print_groupe.html',
        data      = data,
        grp       = grp,
        idx       = idx,
        jours     = JOURS,
        creneaux  = CRENEAUX,
        nb_seances = nb_s,
        total_h   = round(nb_s * HEURE_DUR, 1),
    )


# ── Impression navigateur Formateur ──────────────────────────────────────────

@pdf_bp.route('/print/formateur/<nom>')
def print_formateur(nom):
    data = load()
    form = next(
        (f for f in data['formateurs'] if f['nom'] == nom),
        {'nom': nom, 'prenom': '', 'matricule': ''}
    )
    idx  = {
        f"{s['jour']}|{s['creneau']}": s
        for s in data['seances'] if s['formateur'] == nom
    }
    nb_s  = len(idx)
    items = [{'form': form, 'idx': idx, 'total_h': round(nb_s * HEURE_DUR, 1)}]
    return render_template('pdf_batch_formateurs.html',
        data     = data,
        items    = items,
        jours    = JOURS,
        creneaux = CRENEAUX,
    )


# ── Impression journal journalier ─────────────────────────────────────────────

@pdf_bp.route('/print/journal')
def print_journal():
    data    = load()
    jour    = request.args.get('jour',    'LUNDI')
    creneau = request.args.get('creneau', '')
    seances = [s for s in data['seances'] if s['jour'].upper() == jour.upper()]
    if creneau:
        seances = [s for s in seances if str(s['creneau']) == creneau]
    seances = sorted(seances, key=lambda s: (int(s['creneau']), s['groupe']))
    return render_template('print_journal.html',
        data     = data,
        jour     = jour,
        creneau  = creneau,
        seances  = seances,
        creneaux = CRENEAUX,
        jours    = JOURS,
    )
