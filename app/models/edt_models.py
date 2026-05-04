# =============================================================================
#  GestEmp Pro — app/models/edt_models.py
#  Modèles de données (dataclasses) et constantes du moteur EDT
# =============================================================================

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


# ── Constantes métier ─────────────────────────────────────────────────────────

JOURS_VALIDES        = ['LUNDI', 'MARDI', 'MERCREDI', 'JEUDI', 'VENDREDI', 'SAMEDI']
CRENEAUX_VALIDES     = [1, 2, 3, 4]
TYPES_SEANCE_VALIDES = ['P', 'D']  # P = Présentiel, D = Distanciel

# Matrice des conflits formateur :
#   D + D  → AUTORISÉ  (même formateur peut animer plusieurs groupes distanciels)
#   P + *  → BLOQUÉ
#   D + P  → BLOQUÉ
MATRICE_CONFLIT = {
    ('P', 'P'): True,   # conflit
    ('P', 'D'): True,   # conflit
    ('D', 'P'): True,   # conflit
    ('D', 'D'): False,  # autorisé
}


# ── Dataclasses ───────────────────────────────────────────────────────────────

@dataclass
class DemandeSeance:
    """
    Représente une demande de planification d'une séance.
    Utilisée comme entrée unique pour toutes les validations.
    """
    groupe:      str
    jour:        str
    creneau:     int
    formateur:   str  = ''
    espace:      str  = ''
    type_seance: str  = 'P'    # "P" = Présentiel, "D" = Distanciel
    exclude_id:  Optional[int] = None  # ID à exclure lors d'une modification

    def __post_init__(self):
        # Normalisation automatique à l'instanciation
        self.jour        = self.jour.upper().strip()
        self.formateur   = self.formateur.strip()
        self.espace      = self.espace.strip()
        self.type_seance = self.type_seance.upper().strip() or 'P'
        self.creneau     = int(self.creneau)
        # Si Distanciel → la salle n'a pas de sens
        if self.type_seance == 'D':
            self.espace = ''

    @property
    def est_distanciel(self) -> bool:
        return self.type_seance == 'D'


@dataclass
class ResultatValidation:
    """
    Résultat retourné par valider_demande().
    Compatible avec l'API JSON existante ({ok, conflits}).
    """
    ok:       bool        = True
    conflits: list[str]   = field(default_factory=list)
    # Détail par type de conflit (pour debug ou usage futur)
    conflits_formateur: list[str] = field(default_factory=list)
    conflits_salle:     list[str] = field(default_factory=list)
    conflits_groupe:    list[str] = field(default_factory=list)

    def ajouter(self, msg: str, type_conflit: str = 'general') -> None:
        """Ajoute un message de conflit en le classant par catégorie."""
        self.conflits.append(msg)
        self.ok = False
        if type_conflit == 'formateur':
            self.conflits_formateur.append(msg)
        elif type_conflit == 'salle':
            self.conflits_salle.append(msg)
        elif type_conflit == 'groupe':
            self.conflits_groupe.append(msg)

    def to_dict(self) -> dict:
        """Sérialisation JSON — rétrocompatible avec l'API existante."""
        return {'ok': self.ok, 'conflits': self.conflits}


@dataclass
class DisponibiliteCreneau:
    """Disponibilité d'un créneau horaire pour une combinaison donnée."""
    creneau:      int
    libre:        bool
    occupe_grp:   bool = False
    occupe_form:  bool = False
    occupe_salle: bool = False

    def to_dict(self) -> dict:
        return {
            'libre':        self.libre,
            'occupe_grp':   self.occupe_grp,
            'occupe_form':  self.occupe_form,
            'occupe_salle': self.occupe_salle,
        }
