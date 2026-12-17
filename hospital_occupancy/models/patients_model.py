"""Accès à la table `patients`."""

from datetime import datetime

from hospital_occupancy.models.common import BusinessRuleError, TableModel


class PatientModel(TableModel):
    """Gère les fiches fictives pseudonymisées."""

    def list_patients(self):
        """Retourne les patients classés par code pseudonymisé."""
        connection = self.database.connect()
        try:
            return self.all(connection, "SELECT * FROM patients ORDER BY code_patient")
        finally:
            connection.close()

    def create_patient(self, code):
        """Crée un patient fictif identifié par un code unique."""
        code = (code or "").strip().upper()
        if not code:
            raise BusinessRuleError("Le code patient est obligatoire.")
        with self.database.transaction() as connection:
            try:
                cursor = connection.cursor()
                cursor.execute(
                    "INSERT INTO patients (code_patient,date_creation) VALUES (%s,%s)",
                    (code, datetime.now()),
                )
                return cursor.lastrowid
            except Exception as exc:
                if getattr(exc, "errno", None) == 1062:
                    raise BusinessRuleError("Ce code patient existe déjà.") from exc
                raise
