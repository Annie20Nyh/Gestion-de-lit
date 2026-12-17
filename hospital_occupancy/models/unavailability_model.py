"""Accès à la table `indisponibilites`."""

from datetime import datetime

from hospital_occupancy.models.common import BusinessRuleError, TableModel


class UnavailabilityModel(TableModel):
    """Enregistre et clôt les périodes de maintenance des lits."""

    def set_unavailable(self, bed_id, start, end, reason):
        """Ajoute une indisponibilité et actualise l'état si elle est en cours."""
        if end and end <= start:
            raise BusinessRuleError("La fin de l'indisponibilité doit suivre son début.")
        if not (reason or "").strip():
            raise BusinessRuleError("Le motif est obligatoire.")
        with self.database.transaction() as connection:
            bed = self.one(connection, "SELECT * FROM lits WHERE id_lit=%s FOR UPDATE", (bed_id,))
            if not bed or bed["etat"] == "Occupé":
                raise BusinessRuleError("Lit introuvable ou occupé.")
            if self.one(
                connection,
                """SELECT id_indisponibilite FROM indisponibilites
                   WHERE id_lit=%s
                   AND date_debut<COALESCE(%s,'9999-12-31 23:59:59')
                   AND (date_fin IS NULL OR date_fin>%s) FOR UPDATE""",
                (bed_id, end, start),
            ):
                raise BusinessRuleError("Cette période chevauche une indisponibilité existante.")
            cursor = connection.cursor()
            cursor.execute(
                """INSERT INTO indisponibilites (id_lit,date_debut,date_fin,motif)
                   VALUES (%s,%s,%s,%s)""",
                (bed_id, start, end, reason.strip()),
            )
            now = datetime.now()
            if start <= now and (end is None or end > now):
                cursor.execute(
                    """UPDATE lits SET etat='Indisponible',motif_indisponibilite=%s
                       WHERE id_lit=%s""",
                    (reason.strip(), bed_id),
                )

    def reopen_bed(self, bed_id):
        """Clôt l'indisponibilité active et rend le lit disponible."""
        with self.database.transaction() as connection:
            bed = self.one(connection, "SELECT * FROM lits WHERE id_lit=%s FOR UPDATE", (bed_id,))
            if not bed or bed["etat"] != "Indisponible":
                raise BusinessRuleError("Le lit n'est pas indisponible.")
            now = datetime.now()
            cursor = connection.cursor()
            cursor.execute(
                """UPDATE indisponibilites SET date_fin=%s
                   WHERE id_lit=%s AND date_debut<=%s
                   AND (date_fin IS NULL OR date_fin>%s)""",
                (now, bed_id, now, now),
            )
            cursor.execute(
                """UPDATE lits SET etat='Disponible',motif_indisponibilite=NULL
                   WHERE id_lit=%s""",
                (bed_id,),
            )

    def reopen_beds(self, service_id, count):
        """Rouvre plusieurs lits indisponibles d'un service de façon atomique."""
        if count <= 0:
            raise BusinessRuleError("Le nombre de lits à rouvrir doit être supérieur à zéro.")
        with self.database.transaction() as connection:
            beds = self.all(
                connection,
                """SELECT * FROM lits WHERE id_service=%s AND etat='Indisponible'
                   ORDER BY id_lit LIMIT %s FOR UPDATE""",
                (service_id, count),
            )
            if len(beds) < count:
                raise BusinessRuleError("Le service ne contient pas assez de lits indisponibles.")
            cursor = connection.cursor()
            now = datetime.now()
            for bed in beds:
                cursor.execute(
                    """UPDATE indisponibilites SET date_fin=%s
                       WHERE id_lit=%s AND date_fin IS NULL""",
                    (now, bed["id_lit"]),
                )
                cursor.execute(
                    """UPDATE lits SET etat='Disponoible',motif_indisponibilite=NULL
                       WHERE id_lit=%s""",
                    (bed["id_lit"],),
                )
