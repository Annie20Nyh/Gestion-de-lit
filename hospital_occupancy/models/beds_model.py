"""Accès à la table `lits` et synchronisation des états."""

from datetime import datetime

from hospital_occupancy.models.common import BusinessRuleError, TableModel


class BedModel(TableModel):
    #Gère les lits, leurs services et leur état courant."""

    def get_for_assignment(self, connection, bed_id):
        #Lit le lit et le statut du service dans la transaction d'affectation
        return self.one(
            connection,
            """SELECT l.*,s.actif FROM lits l JOIN services s ON s.id_service=l.id_service
               WHERE l.id_lit=%s FOR UPDATE""",
            (bed_id,),
        )

    def set_state(self, connection, bed_id, state, reason=None):
        #Change l'état d'un lit dans une transaction déjà ouverte."""
        cursor = connection.cursor()
        cursor.execute(
            """UPDATE lits SET etat=%s,motif_indisponibilite=%s
               WHERE id_lit=%s""",
            (state, reason, bed_id),
        )

    def release_after_assignment(self, connection, bed_id, instant):
        "Libère un lit à une date donnée, sauf si une indisponibilité s'applique."""
        cursor = connection.cursor()
        cursor.execute(
            """UPDATE lits SET etat=IF(
                EXISTS(SELECT 1 FROM indisponibilites i
                       WHERE i.id_lit=%s AND i.date_debut<=%s
                       AND (i.date_fin IS NULL OR i.date_fin>%s)),
                'Indisponible','Disponible')
               WHERE id_lit=%s""",
            (bed_id, instant, instant, bed_id),
        )

    def list_beds(self, service_id=None, state=None, code=None):
        "echerche les lits par service, état ou fragment de code."""
        self.synchronize_states()
        query = """SELECT l.*,s.nom AS service FROM lits l
                   JOIN services s ON s.id_service=l.id_service WHERE 1=1"""
        values = []
        if service_id:
            query += " AND l.id_service=%s"
            values.append(service_id)
        if state:
            query += " AND l.etat=%s"
            values.append(state)
        if code:
            query += " AND l.code_lit LIKE %s"
            values.append(f"%{code}%")
        query += " ORDER BY s.nom,l.code_lit"
        connection = self.database.connect()
        try:
            return self.all(connection, query, tuple(values))
        finally:
            connection.close()

    def create_bed(self, code, service_id, description=""):
        #Crée un lit avec un code unique dans un service actif."""
        code = (code or "").strip().upper()
        if not code:
            raise BusinessRuleError("Le code du lit est obligatoire.")
        with self.database.transaction() as connection:
            service = self.one(
                connection, "SELECT actif FROM services WHERE id_service=%s FOR UPDATE",
                (service_id,),
            )
            if not service or not service["actif"]:
                raise BusinessRuleError("Un lit ne peut être créé que dans un service actif.")
            try:
                cursor = connection.cursor()
                cursor.execute(
                    "INSERT INTO lits (code_lit,id_service,description) VALUES (%s,%s,%s)",
                    (code, service_id, description.strip()),
                )
            except Exception as exc:
                if getattr(exc, "errno", None) == 1062:
                    raise BusinessRuleError("Ce code de lit existe déjà.") from exc
                raise

    def update_bed(self, bed_id, code, service_id, description):
        """Modifie un lit; empêche le déplacement d'un lit occupé."""
        code = (code or "").strip().upper()
        if not code:
            raise BusinessRuleError("Le code du lit est obligatoire.")
        with self.database.transaction() as connection:
            bed = self.one(connection, "SELECT * FROM lits WHERE id_lit=%s FOR UPDATE", (bed_id,))
            service = self.one(
                connection, "SELECT actif FROM services WHERE id_service=%s", (service_id,)
            )
            if not bed or not service or not service["actif"]:
                raise BusinessRuleError("Lit ou service introuvable/inactif.")
            if bed["etat"] == "Occupé" and bed["id_service"] != int(service_id):
                raise BusinessRuleError("Un lit occupé ne peut pas changer de service.")
            try:
                cursor = connection.cursor()
                cursor.execute(
                    """UPDATE lits SET code_lit=%s,id_service=%s,description=%s
                       WHERE id_lit=%s""",
                    (code, service_id, description.strip(), bed_id),
                )
            except Exception as exc:
                if getattr(exc, "errno", None) == 1062:
                    raise BusinessRuleError("Ce code de lit existe déjà.") from exc
                raise

    def synchronize_states(self):
        """Recalcule l'état des lits non occupés selon les périodes actives."""
        now = datetime.now()
        with self.database.transaction() as connection:
            cursor = connection.cursor()
            cursor.execute(
                """UPDATE lits l SET etat='Disponible',motif_indisponibilite=NULL
                   WHERE etat='Indisponible'
                   AND NOT EXISTS (
                       SELECT 1 FROM indisponibilites i
                       WHERE i.id_lit=l.id_lit AND i.date_debut<=%s
                       AND (i.date_fin IS NULL OR i.date_fin>%s)
                   )""",
                (now, now),
            )
            cursor.execute(
                """UPDATE lits l SET etat='Indisponible',motif_indisponibilite=(
                       SELECT i.motif FROM indisponibilites i
                       WHERE i.id_lit=l.id_lit AND i.date_debut<=%s
                       AND (i.date_fin IS NULL OR i.date_fin>%s)
                       ORDER BY i.date_debut DESC LIMIT 1
                   )
                   WHERE etat<>'Occupé' AND EXISTS (
                       SELECT 1 FROM indisponibilites i
                       WHERE i.id_lit=l.id_lit AND i.date_debut<=%s
                       AND (i.date_fin IS NULL OR i.date_fin>%s)
                   )""",
                (now, now, now, now),
            )
