from hospital_occupancy.models.common import BusinessRuleError, TableModel


class ServiceModel(TableModel):
    #Crée, lit, modifie et désactive les services hospitaliers."""

    def list_services(self):
        #Retourne les services actifs et inactifs, triés par nom."""
        connection = self.database.connect()
        try:
            return self.all(connection, "SELECT * FROM services ORDER BY nom")
        finally:
            connection.close()

    def create_service(self, name, category, threshold, description="", outage_threshold=2):
        #Valide puis enregistre un service avec ses seuils d'alerte."""
        normalized = " ".join((name or "").split())
        if not normalized:
            raise BusinessRuleError("Le nom du service est obligatoire.")
        if not category.strip():
            raise BusinessRuleError("La catégorie du service est obligatoire.")
        try:
            threshold = float(threshold)
            outage_threshold = int(outage_threshold)
        except (TypeError, ValueError) as exc:
            raise BusinessRuleError("Les seuils doivent être numériques.") from exc
        if not 1 <= threshold <= 100 or outage_threshold < 0:
            raise BusinessRuleError("Seuil d'occupation: 1–100 %; seuil de lits: au moins 0.")
        with self.database.transaction() as connection:
            try:
                cursor = connection.cursor()
                cursor.execute(
                    """INSERT INTO services
                       (nom,categorie,description,seuil_occupation,seuil_indisponibilite)
                       VALUES (%s,%s,%s,%s,%s)""",
                    (
                        normalized, category.strip(), description.strip(),
                        threshold, outage_threshold,
                    ),
                )
                return cursor.lastrowid
            except Exception as exc:
                if getattr(exc, "errno", None) == 1062:
                    raise BusinessRuleError("Un service avec ce nom existe déjà.") from exc
                raise

    def update_service(self, service_id, name, category, threshold, description, outage_threshold):
        #Modifie un service sans supprimer les séjours qui lui sont associés."""
        normalized = " ".join((name or "").split())
        if not normalized or not category.strip():
            raise BusinessRuleError("Le nom et la catégorie du service sont obligatoires.")
        try:
            threshold = float(threshold)
            outage_threshold = int(outage_threshold)
        except (TypeError, ValueError) as exc:
            raise BusinessRuleError("Les seuils doivent être numériques.") from exc
        if not 1 <= threshold <= 100 or outage_threshold < 0:
            raise BusinessRuleError("Seuil d'occupation: 1–100 %; seuil de lits: au moins 0.")
        with self.database.transaction() as connection:
            try:
                cursor = connection.cursor()
                cursor.execute(
                    """UPDATE services SET nom=%s,categorie=%s,description=%s,
                       seuil_occupation=%s,seuil_indisponibilite=%s
                       WHERE id_service=%s""",
                    (
                        normalized, category.strip(), description.strip(),
                        threshold, outage_threshold, service_id,
                    ),
                )
                if cursor.rowcount == 0 and not self.one(
                    connection, "SELECT id_service FROM services WHERE id_service=%s",
                    (service_id,),
                ):
                    raise BusinessRuleError("Service introuvable.")
            except Exception as exc:
                if getattr(exc, "errno", None) == 1062:
                    raise BusinessRuleError("Un service avec ce nom existe déjà.") from exc
                raise

    def set_service_active(self, service_id, active):
        #Active ou désactive un service, en conservant ses données historiques."""
        with self.database.transaction() as connection:
            cursor = connection.cursor()
            cursor.execute(
                "UPDATE services SET actif=%s WHERE id_service=%s",
                (int(active), service_id),
            )
            if cursor.rowcount == 0 and not self.one(
                connection, "SELECT id_service FROM services WHERE id_service=%s",
                (service_id,),
            ):
                raise BusinessRuleError("Service introuvable.")
