# =============================================================================
#  GestEmp Pro — app/utils/helpers.py
#  Fonctions utilitaires partagées (pas de dépendance Flask)
# =============================================================================

from app.config import HEURE_DUR
from app.services.db_service import compute_group_stats


def build_groupes_info(groupes: list, seances: list) -> list:
    """
    Construit la liste enrichie des groupes avec leurs statistiques
    (nb séances, masse horaire, dernière modif).
    Utilisée par le dashboard.
    """
    gstats = compute_group_stats(seances)
    return [
        {
            'code':    g['code'],
            'niveau':  g.get('niveau', ''),
            'filiere': g.get('filiere', ''),
            'nb':      gstats.get(g['code'], (0, 0, ''))[0],
            'masse':   gstats.get(g['code'], (0, 0, ''))[1],
            'dernier': gstats.get(g['code'], (0, 0, ''))[2],
        }
        for g in groupes
    ]
