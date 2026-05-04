# =============================================================================
#  GestEmp Pro — app/services/pdf_service.py
#  Génération PDF via wkhtmltopdf (pdfkit)
# =============================================================================

import os
import pdfkit
from flask import render_template, current_app
from flask import url_for

from app.config import WKHTML_OPTS


def _build_espaces_nom(data: dict) -> dict:
    """Dictionnaire code_espace → nom lisible, partagé par les 2 routes PDF."""
    return {
        e['code']: e['nom'] if e['nom'] else e['code']
        for e in data['espaces']
    }


def _build_pdf_seances_idx(seances: list, espaces_nom: dict, key_field: str) -> dict:
    """
    Construit l'index des séances par entité (groupe ou formateur).
    key_field : 'groupe' ou 'formateur'

    Cas Distanciel (type='D') : plusieurs groupes peuvent partager le même
    formateur + jour + créneau. On accumule les groupes au lieu d'écraser.

    Retourne : {valeur_key: {'JOUR|CR': seance_dict, ...}, ...}
    """
    idx_pres = {}
    idx_dist = {}

    for s in seances:
        s_pdf  = dict(s)
        s_pdf['espace'] = espaces_nom.get(s.get('espace', ''), s.get('espace', ''))
        entite = s[key_field]
        key    = f"{s['jour']}|{s['creneau']}"

        if (s.get('type') or 'P').upper() == 'D':
            if entite not in idx_dist:
                idx_dist[entite] = {}
            if key not in idx_dist[entite]:
                idx_dist[entite][key]            = dict(s_pdf)
                idx_dist[entite][key]['_groupes'] = [s.get('groupe', '')]
            else:
                idx_dist[entite][key]['_groupes'].append(s.get('groupe', ''))
        else:
            idx_pres.setdefault(entite, {})[key] = s_pdf

    # Fusionner : Présentiel de base + Distanciels regroupés
    result = {entite: dict(slots) for entite, slots in idx_pres.items()}

    for entite, slots in idx_dist.items():
        if entite not in result:
            result[entite] = {}
        for key, s in slots.items():
            s_final          = dict(s)
            groupes          = s_final.pop('_groupes', [])
            s_final['groupe'] = ', '.join(sorted(set(groupes)))
            s_final['espace'] = ''  # Distanciel = sans salle
            result[entite][key] = s_final

    return result


def render_pdf_from_template(template_name: str, context: dict) -> bytes:
    """
    Rend un template Jinja2 en HTML puis le convertit en PDF via pdfkit/wkhtmltopdf.
    Retourne les bytes du PDF.
    """
    logo_path = os.path.join(
        current_app.root_path,
        'static',
        'logo',
        'logo.png'
    ).replace('\\', '/')

    
    context = dict(context)  # copie propre
    context['logo_path'] = url_for(
    'static',
    filename='logo/logo.png',
    _external=True
    )

    html_str = render_template(template_name, **context)

    pdf_bytes = pdfkit.from_string(
        html_str,
        False,
        options=WKHTML_OPTS
    )

    return pdf_bytes
