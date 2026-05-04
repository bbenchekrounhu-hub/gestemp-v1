# =============================================================================
#  GestEmp Pro — app/routes/main_routes.py
#  Routes principales : dashboard, setup, import, formateurs, salles, log
# =============================================================================

import os
import tempfile
from flask import (Blueprint, render_template, request,
                   redirect, url_for, session)

from app.config import JOURS, CRENEAUX, HEURE_DUR
from app.services.db_service import load, save_config, log_action
from app.services.import_service import importer_excel
from app.services import svc
from app.models.edt_models import DemandeSeance
from app.utils.helpers import build_groupes_info

main_bp = Blueprint('main', __name__)


# ── Dashboard ─────────────────────────────────────────────────────────────────

@main_bp.route('/')
def index():
    data = load()
    if not data['groupes']:
        return redirect(url_for('main.setup'))

    total_s = len(data['seances'])
    total_c = len(data['groupes']) * 24

    seen, conf_list = set(), []
    for s in data['seances']:
        _dem = DemandeSeance(
            groupe      = s['groupe'],
            jour        = s['jour'],
            creneau     = s['creneau'],
            formateur   = s['formateur'],
            espace      = s['espace'],
            type_seance = s.get('type', 'P'),
            exclude_id  = s['id'],
        )
        for msg in svc.valider_demande(_dem).conflits:
            if msg not in seen:
                conf_list.append({'seance': s, 'msg': msg})
                seen.add(msg)

    groupes_info = build_groupes_info(data['groupes'], data['seances'])

    return render_template('dashboard.html',
        data          = data,
        total_seances = total_s,
        total_slots   = total_c,
        nb_conflits   = len(conf_list),
        conflits      = conf_list[:5],
        nb_formateurs = len(data['formateurs']),
        nb_espaces    = len(data['espaces']),
        nb_groupes    = len(data['groupes']),
        groupes_info  = groupes_info,
    )


# ── Setup ─────────────────────────────────────────────────────────────────────

@main_bp.route('/setup', methods=['GET', 'POST'])
def setup():
    if request.method == 'POST':
        save_config(
            request.form.get('etablissement', 'ISTA SANIAT RMEL'),
            request.form.get('annee',         '2025/2026'),
            request.form.get('semestre',      'Semestre 2'),
        )
        return redirect(url_for('main.import_excel'))
    return render_template('setup.html')


# ── Import Excel ──────────────────────────────────────────────────────────────

@main_bp.route('/import', methods=['GET', 'POST'])
def import_excel():
    msg = ''
    if request.method == 'POST' and 'fichier' in request.files:
        f = request.files['fichier']
        if f.filename:
            ext      = os.path.splitext(f.filename)[1]
            tmp      = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
            tmp_path = tmp.name
            tmp.close()
            try:
                f.save(tmp_path)
                nb = importer_excel(tmp_path)
                log_action('Import Excel', f'{f.filename} - {nb} seances')
                return redirect(url_for('main.index'))
            except Exception as e:
                msg = f'Erreur : {e}'
            finally:
                try:
                    os.unlink(tmp_path)
                except Exception:
                    pass
    return render_template('import.html', data=load(), msg=msg)


# ── Vue EDT Formateurs ────────────────────────────────────────────────────────

@main_bp.route('/formateurs', methods=['GET', 'POST'])
def formateurs():
    data            = load()
    tous_formateurs = data['formateurs']

    if request.method == 'POST':
        if request.form.get('action') == 'reset':
            session.pop('form_filtres', None)
        else:
            session['form_filtres'] = request.form.getlist('formateurs_sel')
        return redirect(url_for('main.formateurs'))

    filtres = session.get('form_filtres', [])

    def fmt_id(f):
        return f"{f['nom']} {f.get('prenom', '') or ''}".strip()

    flist = [f for f in tous_formateurs if fmt_id(f) in filtres] if filtres else tous_formateurs

    q = request.args.get('q', '').strip()
    if q:
        flist = [f for f in flist if q.upper() in f['nom'].upper()]

    spf = {}
    for s in data['seances']:
        spf.setdefault(s['formateur'], []).append(s)

    idx = {
        f"{s['formateur']}|{s['jour']}|{s['creneau']}": s
        for s in data['seances']
    }

    return render_template('formateurs.html',
        data            = data,
        tous_formateurs = tous_formateurs,
        flist           = flist,
        seances_par_form = spf,
        seances_idx     = idx,
        jours           = JOURS,
        creneaux        = CRENEAUX,
        filtre          = q,
        heure_dur       = HEURE_DUR,
        filtres_form    = filtres,
    )


# ── Salles ────────────────────────────────────────────────────────────────────

@main_bp.route('/salles')
def salles():
    data = load()
    occ  = {}
    for s in data['seances']:
        occ.setdefault(f"{s['espace']}|{s['jour']}|{s['creneau']}", []).append(s['groupe'])
    return render_template('salles.html', data=data, occ=occ,
                           jours=JOURS, creneaux=CRENEAUX)


# ── Journal ───────────────────────────────────────────────────────────────────

@main_bp.route('/log')
def log():
    return render_template('log.html', data=load(), jours=JOURS)
