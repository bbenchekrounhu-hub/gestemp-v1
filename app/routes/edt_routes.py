# =============================================================================
#  GestEmp Pro — app/routes/edt_routes.py
#  Route /edt — grille avec pagination et filtres multi-groupes
# =============================================================================

import math
from flask import Blueprint, render_template, request, redirect, url_for, session

from app.config import JOURS, CRENEAUX, HEURE_DUR
from app.services.db_service import load, compute_group_stats

edt_bp = Blueprint('edt', __name__)


@edt_bp.route('/edt')
def edt():
    data = load()

    if request.args.get('reset') == '1':
        session.pop('edt_filtres_grp', None)
        return redirect(url_for('edt.edt'))

    if 'apply' in request.args or request.args.getlist('groupes'):
        filtres_grp = request.args.getlist('groupes')
        session['edt_filtres_grp'] = filtres_grp
    else:
        filtres_grp = session.get('edt_filtres_grp', [])

    try:    page     = max(1, int(request.args.get('page', 1)))
    except: page     = 1
    try:    per_page = max(5, min(100, int(request.args.get('per_page', 10))))
    except: per_page = 10

    groupes = data['groupes']
    if filtres_grp:
        groupes = [g for g in groupes if g['code'] in filtres_grp]

    total_groupes = len(groupes)
    total_pages   = max(1, math.ceil(total_groupes / per_page))
    page          = min(page, total_pages)
    offset        = (page - 1) * per_page
    groupes_page  = groupes[offset: offset + per_page]

    codes_page = {g['code'] for g in groupes_page}
    idx = {
        f"{s['groupe']}|{s['jour']}|{s['creneau']}": s
        for s in data['seances'] if s['groupe'] in codes_page
    }

    gstats    = compute_group_stats(data['seances'])
    masse_grp = {
        g['code']: gstats.get(g['code'], (0, 0, ''))[1]
        for g in groupes_page
    }

    window    = 2
    pages_vis = sorted(set(
        [1, total_pages] +
        list(range(max(1, page - window), min(total_pages, page + window) + 1))
    ))
    tous_codes = [g['code'] for g in data['groupes']]

    return render_template('edt.html',
        data          = data,
        groupes       = groupes_page,
        seances_idx   = idx,
        jours         = JOURS,
        creneaux      = CRENEAUX,
        filieres      = [],
        filtres_grp   = filtres_grp,
        tous_codes    = tous_codes,
        masse_grp     = masse_grp,
        heure_dur     = HEURE_DUR,
        page          = page,
        per_page      = per_page,
        total_groupes = total_groupes,
        total_pages   = total_pages,
        pages_vis     = pages_vis,
    )
