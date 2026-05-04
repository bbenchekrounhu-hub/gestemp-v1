# =============================================================================
#  GestEmp Pro — app/services/edt_service.py
#  Moteur de validation de l'Emploi du Temps
# =============================================================================

from __future__ import annotations
from typing import Callable, Optional

from app.models.edt_models import (
    DemandeSeance, ResultatValidation, DisponibiliteCreneau,
    CRENEAUX_VALIDES, TYPES_SEANCE_VALIDES, MATRICE_CONFLIT,
)


class EdtService:
    """
    Moteur de validation de l'Emploi du Temps.

    Toute la logique métier de GestEmp Pro est centralisée ici.
    La classe ne connaît pas Flask — elle reçoit juste une fonction
    get_conn() qui retourne une connexion SQLite.

    Utilisation :
        from app.services.db_service import get_conn
        svc = EdtService(get_conn)
        resultat = svc.valider_demande(demande)
    """

    def __init__(self, get_conn: Callable):
        self._get_conn = get_conn

    # ── Point d'entrée rétrocompatible ────────────────────────────────────────

    def verifier_conflit(
        self,
        jour:        str,
        creneau:     int,
        formateur:   str,
        espace:      str,
        groupe:      str,
        excl_id:     Optional[int] = None,
        type_seance: str = 'P',
    ) -> list[str]:
        """
        Signature préservée à 100% pour rétrocompatibilité.
        Retourne : liste de messages de conflit ([] = aucun conflit).
        """
        demande = DemandeSeance(
            groupe=groupe, jour=jour, creneau=creneau,
            formateur=formateur, espace=espace,
            type_seance=type_seance, exclude_id=excl_id,
        )
        return self._valider(demande).conflits

    def verifier_conflit_complet(
        self,
        jour:        str,
        creneau:     int,
        formateur:   str,
        espace:      str,
        groupe:      str,
        excl_id:     Optional[int] = None,
        type_seance: str = 'P',
    ) -> ResultatValidation:
        """Version enrichie qui retourne un ResultatValidation détaillé."""
        demande = DemandeSeance(
            groupe=groupe, jour=jour, creneau=creneau,
            formateur=formateur, espace=espace,
            type_seance=type_seance, exclude_id=excl_id,
        )
        return self._valider(demande)

    # ── Disponibilités ────────────────────────────────────────────────────────

    def creneaux_libres(
        self,
        groupe:    str,
        jour:      str,
        formateur: str = '',
        espace:    str = '',
        type_s:    str = 'P',
    ) -> dict[str, dict]:
        """
        Retourne la disponibilité des 4 créneaux d'un jour donné.
        Rétrocompatible avec /api/creneaux_libres.
        """
        est_dist = type_s.upper() == 'D'
        result   = {}
        with self._get_conn() as conn:
            for cr in CRENEAUX_VALIDES:
                dispo = self._disponibilite_creneau(
                    conn, groupe, jour, formateur, espace, cr, est_dist
                )
                result[str(cr)] = dispo.to_dict()
        return result

    def salles_libres(self, jour: str, creneau: int) -> list[str]:
        """Retourne les codes des salles libres pour un jour/créneau donné."""
        jour_up = jour.upper()
        cr      = int(creneau)
        with self._get_conn() as conn:
            occupees = {
                r[0].upper()
                for r in conn.execute(
                    "SELECT espace FROM seances "
                    "WHERE UPPER(jour)=? AND creneau=? AND espace!=''",
                    (jour_up, cr)
                ).fetchall()
            }
            toutes = [
                r[0] for r in conn.execute(
                    'SELECT code FROM espaces ORDER BY code'
                ).fetchall()
            ]
        return [s for s in toutes if s.upper() not in occupees]

    # ── Validation complète ───────────────────────────────────────────────────

    def valider_demande(self, demande: DemandeSeance) -> ResultatValidation:
        """
        Valide une DemandeSeance complète : champs obligatoires + conflits.
        """
        resultat = ResultatValidation()

        # Validation des champs obligatoires
        if not demande.groupe:
            resultat.ajouter('Groupe obligatoire')
        if not demande.jour:
            resultat.ajouter('Jour obligatoire')
        if demande.creneau not in CRENEAUX_VALIDES:
            resultat.ajouter(f'Créneau invalide (attendu 1–4, reçu {demande.creneau})')
        if not demande.formateur:
            resultat.ajouter('Formateur obligatoire')
        if demande.type_seance not in TYPES_SEANCE_VALIDES:
            resultat.ajouter(f'Type de séance invalide ({demande.type_seance})')
        if not demande.est_distanciel and not demande.espace:
            resultat.ajouter('Salle obligatoire pour une séance présentielle')

        # Si champs OK → vérifier les conflits
        if resultat.ok:
            resultat = self._valider(demande)

        return resultat

    # ── Méthodes privées ──────────────────────────────────────────────────────

    def _valider(self, d: DemandeSeance) -> ResultatValidation:
        resultat = ResultatValidation()
        with self._get_conn() as conn:
            self._verif_formateur(conn, d, resultat)
            self._verif_salle(conn, d, resultat)
            self._verif_groupe(conn, d, resultat)
        return resultat

    def _verif_formateur(self, conn, d: DemandeSeance, resultat: ResultatValidation) -> None:
        if not d.formateur:
            return
        q      = ("SELECT groupe, type FROM seances "
                  "WHERE UPPER(jour)=? AND creneau=? "
                  "AND UPPER(formateur)=? AND UPPER(groupe)!=?")
        params = (d.jour, d.creneau, d.formateur.upper(), d.groupe.upper())
        if d.exclude_id:
            q     += ' AND id!=?'
            params = params + (d.exclude_id,)
        for row in conn.execute(q, params).fetchall():
            type_exist  = (row['type'] or 'P').upper()
            est_conflit = MATRICE_CONFLIT.get((d.type_seance, type_exist), True)
            if est_conflit:
                detail = ('(Présentiel — conflit)' if type_exist == 'P'
                          else '(mixte Présentiel/Distanciel — conflit)')
                msg = f"Formateur {d.formateur} deja affecte a {row['groupe']} {detail}".strip()
                resultat.ajouter(msg, type_conflit='formateur')

    def _verif_salle(self, conn, d: DemandeSeance, resultat: ResultatValidation) -> None:
        if d.est_distanciel or not d.espace:
            return
        q      = ("SELECT groupe FROM seances "
                  "WHERE UPPER(jour)=? AND creneau=? "
                  "AND UPPER(espace)=? AND UPPER(groupe)!=? AND espace!=''")
        params = (d.jour, d.creneau, d.espace.upper(), d.groupe.upper())
        if d.exclude_id:
            q     += ' AND id!=?'
            params = params + (d.exclude_id,)
        for row in conn.execute(q, params).fetchall():
            resultat.ajouter(
                f"Salle {d.espace} deja occupee par {row['groupe']}",
                type_conflit='salle'
            )

    def _verif_groupe(self, conn, d: DemandeSeance, resultat: ResultatValidation) -> None:
        q      = ("SELECT formateur FROM seances "
                  "WHERE UPPER(jour)=? AND creneau=? AND UPPER(groupe)=?")
        params = (d.jour, d.creneau, d.groupe.upper())
        if d.exclude_id:
            q     += ' AND id!=?'
            params = params + (d.exclude_id,)
        for row in conn.execute(q, params).fetchall():
            resultat.ajouter(
                f"Groupe {d.groupe} deja planifie ({row['formateur']})",
                type_conflit='groupe'
            )

    def _disponibilite_creneau(
        self,
        conn,
        groupe:    str,
        jour:      str,
        formateur: str,
        espace:    str,
        creneau:   int,
        est_dist:  bool,
    ) -> DisponibiliteCreneau:
        jour_up = jour.upper()

        # Conflit GROUPE (toujours vérifié)
        og = conn.execute(
            'SELECT 1 FROM seances WHERE groupe=? AND UPPER(jour)=? AND creneau=?',
            (groupe, jour_up, creneau)
        ).fetchone() is not None

        # Conflit FORMATEUR (D+D autorisé)
        of = False
        if formateur:
            rows_f = conn.execute(
                'SELECT type FROM seances '
                'WHERE UPPER(formateur)=? AND UPPER(jour)=? AND creneau=?',
                (formateur.upper(), jour_up, creneau)
            ).fetchall()
            if rows_f:
                all_dist = all((r['type'] or 'P').upper() == 'D' for r in rows_f)
                of = not (est_dist and all_dist)

        # Conflit SALLE (ignoré si Distanciel)
        oe = False
        if not est_dist and espace:
            oe = conn.execute(
                "SELECT 1 FROM seances "
                "WHERE UPPER(espace)=? AND UPPER(jour)=? AND creneau=? AND espace!=''",
                (espace.upper(), jour_up, creneau)
            ).fetchone() is not None

        return DisponibiliteCreneau(
            creneau=creneau,
            libre=not (og or of or oe),
            occupe_grp=og,
            occupe_form=of,
            occupe_salle=oe,
        )
