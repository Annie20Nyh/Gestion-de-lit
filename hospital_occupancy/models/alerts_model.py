"""Accès à la table `alertes` et mise à jour des alertes actives."""

from datetime import datetime

from hospital_occupancy.models.common import TableModel


class AlertModel(TableModel):
    #Génère les alertes en comparant les indicateurs aux seuils configurés.

    def __init__(self, database, statistics_model):
        """Associe la table des alertes au calculateur d'indicateurs."""
        super().__init__(database)
        self.statistics = statistics_model

    def refresh_active(self):
        #rée, actualise ou clôt les alertes de seuil, saturation et indisponibilité.
        overview = self.statistics.dashboard()
        with self.database.transaction() as connection:
            for service in overview["services"]:
                service_id = service["id_service"]
                
                conditions = [
                    (
                        "Occupation élevée",
                        service["depassement"],
                        f"Taux actuel : {service['taux']} %, seuil : {service['seuil_occupation']} %.",
                        "Le taux d'occupation dépasse le seuil défini pour le service.",
                    ),
                    (
                        "Saturation",
                        service["disponibles"] == 0 and (service["total_lits"] or 0) > 0,
                        "Aucun lit opérationnel disponible dans ce service.",
                        "Aucun lit disponible alors que le service possède des lits.",
                    ),
                    (
                        "Indisponibilité importante",
                        (service["indisponibles"] or 0) > service["seuil_indisponibilite"],
                        f"{service['indisponibles']} lits indisponibles; "
                        f"seuil {service['seuil_indisponibilite']}.",
                        "Le nombre de lits indisponibles dépasse le seuil configuré.",
                    ),
                ]
                for kind, active, description, rule in conditions:
                    existing = self.one(
                        connection,
                        """SELECT id_alerte FROM alertes
                           WHERE id_service=%s AND type_alerte=%s AND active=1
                           ORDER BY id_alerte DESC LIMIT 1 FOR UPDATE""",
                        (service_id, kind),
                    )
                    cursor = connection.cursor()
                    if active and existing:
                        cursor.execute(
                            """UPDATE alertes SET description=%s,regle=%s
                               WHERE id_alerte=%s""",
                            (description, rule, existing["id_alerte"]),
                        )
                    elif active:
                        cursor.execute(
                            """INSERT INTO alertes
                               (id_service,type_alerte,description,regle,date_alerte,active)
                               VALUES (%s,%s,%s,%s,%s,1)""",
                            (service_id, kind, description, rule, datetime.now()),
                        )
                    elif existing:
                        cursor.execute(
                            "UPDATE alertes SET active=0 WHERE id_alerte=%s",
                            (existing["id_alerte"],),
                        )
        return self.list_active()

    def list_active(self, service_id=None):
        """Retourne les alertes actives, optionnellement pour un seul service."""
        query = """SELECT a.*,s.nom AS service FROM alertes a
                   LEFT JOIN services s ON s.id_service=a.id_service
                   WHERE a.active=1 AND (%s IS NULL OR a.id_service=%s)
                   ORDER BY a.date_alerte DESC"""
        connection = self.database.connect()
        try:
            return self.all(connection, query, (service_id, service_id))
        finally:
            connection.close()
