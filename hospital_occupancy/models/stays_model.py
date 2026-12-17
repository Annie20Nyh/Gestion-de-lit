"""Accès à la table `sejours` et opérations atomiques d'admission."""

from datetime import datetime

from hospital_occupancy.models.common import BusinessRuleError, TableModel


class StayModel(TableModel):
    """Gère le cycle de vie des séjours et leurs affectations de lits."""

    def __init__(self, database, beds_model, movements_model):
        """Associe la gestion des séjours aux modèles lits et mouvements."""
        super().__init__(database)
        self.beds = beds_model
        self.movements = movements_model

    def list_stays(self, active_only=False):
        """Liste les séjours avec patient, service et dernier lit affecté."""
        query = """SELECT j.*,p.code_patient,s.nom AS service,m.id_lit,l.code_lit
                   FROM sejours j JOIN patients p ON p.id_patient=j.id_patient
                   JOIN services s ON s.id_service=j.id_service
                   LEFT JOIN mouvements m ON m.id_mouvement=(
                       SELECT MAX(m2.id_mouvement) FROM mouvements m2
                       WHERE m2.id_sejour=j.id_sejour)
                   LEFT JOIN lits l ON l.id_lit=m.id_lit"""
        if active_only:
            query += " WHERE j.statut='En cours'"
        query += " ORDER BY j.date_admission DESC"
        connection = self.database.connect()
        try:
            return self.all(connection, query)
        finally:
            connection.close()

    def admit(self, patient_id, bed_id, admitted_at=None):
        """Crée séjour, mouvement et état du lit dans une transaction."""
        admitted_at = admitted_at or datetime.now()
        with self.database.transaction() as connection:
            patient = self.one(
                connection, "SELECT * FROM patients WHERE id_patient=%s FOR UPDATE",
                (patient_id,),
            )
            bed = self.beds.get_for_assignment(connection, bed_id)
            if not patient or not bed:
                raise BusinessRuleError("Patient ou lit introuvable.")
            if not bed["actif"]:
                raise BusinessRuleError("Le service du lit est inactif.")
            if bed["etat"] != "Disponible":
                raise BusinessRuleError("Le lit choisi n'est pas disponible.")
            if self.one(
                connection,
                """SELECT id_indisponibilite FROM indisponibilites
                   WHERE id_lit=%s AND date_debut<=%s
                   AND (date_fin IS NULL OR date_fin>%s) FOR UPDATE""",
                (bed_id, admitted_at, admitted_at),
            ):
                raise BusinessRuleError("Le lit est indisponible à la date d'admission.")
            if self.one(
                connection,
                """SELECT id_sejour FROM sejours
                   WHERE id_patient=%s AND statut='En cours' FOR UPDATE""",
                (patient_id,),
            ):
                raise BusinessRuleError("Ce patient a déjà un séjour en cours.")
            cursor = connection.cursor()
            cursor.execute(
                """INSERT INTO sejours (id_patient,id_service,date_admission,statut)
                   VALUES (%s,%s,%s,'En cours')""",
                (patient_id, bed["id_service"], admitted_at),
            )
            stay_id = cursor.lastrowid
            self.movements.record(
                connection, stay_id, bed_id, bed["id_service"], admitted_at, "Admission"
            )
            self.beds.set_state(connection, bed_id, "Occupé")
            return stay_id

    def discharge(self, stay_id, discharged_at=None):
        """Termine séjour et affectation, puis libère le lit ou garde son indisponibilité."""
        discharged_at = discharged_at or datetime.now()
        with self.database.transaction() as connection:
            stay = self.one(
                connection, "SELECT * FROM sejours WHERE id_sejour=%s FOR UPDATE",
                (stay_id,),
            )
            if not stay or stay["statut"] != "En cours":
                raise BusinessRuleError("Séjour introuvable ou déjà terminé.")
            if discharged_at <= stay["date_admission"]:
                raise BusinessRuleError("La sortie doit être postérieure à l'admission.")
            movement = self.movements.active_for_stay(connection, stay_id)
            if not movement:
                raise BusinessRuleError("Affectation active incohérente : sortie annulée.")
            cursor = connection.cursor()
            self.movements.close(connection, movement["id_mouvement"], discharged_at)
            cursor.execute(
                "UPDATE sejours SET statut='Terminé',date_sortie=%s WHERE id_sejour=%s",
                (discharged_at, stay_id),
            )
            self.movements.record(
                connection, stay_id, movement["id_lit"], movement["id_service"],
                discharged_at, "Sortie", discharged_at,
            )
            self.beds.release_after_assignment(connection, movement["id_lit"], discharged_at)

    def transfer(self, stay_id, destination_bed_id, transferred_at=None):
        """Déplace un patient en fermant l'ancienne affectation dans la même transaction."""
        transferred_at = transferred_at or datetime.now()
        with self.database.transaction() as connection:
            stay = self.one(
                connection, "SELECT * FROM sejours WHERE id_sejour=%s FOR UPDATE",
                (stay_id,),
            )
            if not stay or stay["statut"] != "En cours":
                raise BusinessRuleError("Séjour introuvable ou terminé.")
            current = self.movements.active_for_stay(connection, stay_id)
            destination = self.beds.get_for_assignment(connection, destination_bed_id)
            if not current or not destination:
                raise BusinessRuleError("Affectation actuelle ou lit destination introuvable.")
            if destination_bed_id == current["id_lit"]:
                raise BusinessRuleError("Le lit de destination doit être différent.")
            if destination["etat"] != "Disponible" or not destination["actif"]:
                raise BusinessRuleError("Le lit de destination n'est pas disponible.")
            if self.one(
                connection,
                """SELECT id_indisponibilite FROM indisponibilites
                   WHERE id_lit=%s AND date_debut<=%s
                   AND (date_fin IS NULL OR date_fin>%s) FOR UPDATE""",
                (destination_bed_id, transferred_at, transferred_at),
            ):
                raise BusinessRuleError("Le lit de destination est indisponible à cette date.")
            if transferred_at <= current["date_debut"]:
                raise BusinessRuleError(
                    "Le transfert doit être postérieur au début de l'affectation."
                )
            cursor = connection.cursor()
            self.movements.close(connection, current["id_mouvement"], transferred_at)
            self.beds.release_after_assignment(connection, current["id_lit"], transferred_at)
            self.movements.record(
                connection, stay_id, destination_bed_id, destination["id_service"],
                transferred_at, "Transfert",
            )
            self.beds.set_state(connection, destination_bed_id, "Occupé")
            cursor.execute(
                "UPDATE sejours SET id_service=%s WHERE id_sejour=%s",
                (destination["id_service"], stay_id),
            )
