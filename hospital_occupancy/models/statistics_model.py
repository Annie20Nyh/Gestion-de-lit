"""Calculs des indicateurs de capacité et d'occupation."""

from datetime import datetime, timedelta

from hospital_occupancy.models.common import (
    BusinessRuleError,
    TableModel,
    occupancy_rate,
    overlap_hours,
)


class StatisticsModel(TableModel):
    """Calcule les métriques et les séries utilisées par le tableau de bord."""

    def __init__(self, database, beds_model):
        """Associe les métriques à la base et au synchroniseur des lits."""
        super().__init__(database)
        self.beds_model = beds_model

    def dashboard(self, start=None, end=None, service_id=None, synchronize=True):
        """Calcule les indicateurs globaux ou filtrés par service et période."""
        start = start or datetime.now() - timedelta(days=7)
        end = end or datetime.now()
        if end <= start:
            raise BusinessRuleError("La fin de période doit être après le début.")
        if synchronize:
            self.beds_model.synchronize_states()
        connection = self.database.connect()
        try:
            services = self.all(
                connection,
                """SELECT s.id_service,s.nom,s.seuil_occupation,s.seuil_indisponibilite,
                          COUNT(l.id_lit) AS total_lits,
                          SUM(l.etat='Occupé') AS occupes,
                          SUM(l.etat='Disponible') AS disponibles,
                          SUM(l.etat='Indisponible') AS indisponibles
                   FROM services s LEFT JOIN lits l ON l.id_service=s.id_service
                   WHERE s.actif=1
                   GROUP BY s.id_service ORDER BY s.nom""",
            )
            services = [
                row for row in services
                if service_id is None or row["id_service"] == int(service_id)
            ]
            for row in services:
                rate = occupancy_rate(
                    row["occupes"] or 0,
                    (row["occupes"] or 0) + (row["disponibles"] or 0),
                )
                row["taux"] = rate
                row["depassement"] = (
                    rate is not None and rate > float(row["seuil_occupation"])
                )
            totals = {
                "total": sum(row["total_lits"] or 0 for row in services),
                "occupied": sum(row["occupes"] or 0 for row in services),
                "available": sum(row["disponibles"] or 0 for row in services),
                "unavailable": sum(row["indisponibles"] or 0 for row in services),
            }
            events = self.one(
                connection,
                """SELECT SUM(type_mouvement='Admission') AS admissions,
                          SUM(type_mouvement='Sortie') AS sorties
                   FROM mouvements
                   WHERE date_debut>=%s AND date_debut<%s
                   AND (%s IS NULL OR id_service=%s)""",
                (start, end, service_id, service_id),
            )
            average = self.one(
                connection,
                """SELECT AVG(TIMESTAMPDIFF(SECOND,date_admission,date_sortie))/86400 AS moyenne
                   FROM sejours WHERE statut='Terminé'
                   AND date_sortie>=%s AND date_sortie<%s
                   AND (%s IS NULL OR id_service=%s)""",
                (start, end, service_id, service_id),
            )["moyenne"]
            active_alerts = self.all(
                connection,
                """SELECT a.*,s.nom AS service FROM alertes a
                   LEFT JOIN services s ON s.id_service=a.id_service
                   WHERE a.active=1 AND (%s IS NULL OR a.id_service=%s)
                   ORDER BY a.date_alerte DESC""",
                (service_id, service_id),
            )
            transfers = self.one(
                connection,
                """SELECT COUNT(*) AS n FROM mouvements
                   WHERE type_mouvement='Transfert'
                   AND date_debut>=%s AND date_debut<%s
                   AND (%s IS NULL OR id_service=%s)""",
                (start, end, service_id, service_id),
            )["n"]
            filters = (end, start, service_id, service_id)
            outage_rows = self.all(
                connection,
                """SELECT i.date_debut,i.date_fin FROM indisponibilites i
                   JOIN lits l ON l.id_lit=i.id_lit
                   JOIN services s ON s.id_service=l.id_service AND s.actif=1
                   WHERE i.date_debut<%s AND (i.date_fin IS NULL OR i.date_fin>%s)
                   AND (%s IS NULL OR l.id_service=%s)""",
                filters,
            )
            outage_hours = sum(
                overlap_hours(row["date_debut"], row["date_fin"] or end, start, end)
                for row in outage_rows
            )
            beds = self.all(
                connection,
                """SELECT l.id_lit FROM lits l JOIN services s ON s.id_service=l.id_service
                   WHERE s.actif=1 AND (%s IS NULL OR l.id_service=%s)""",
                (service_id, service_id),
            )
            duration_hours = (end - start).total_seconds() / 3600
            operational_hours = max(0.0, len(beds) * duration_hours - outage_hours)
            occupied_rows = self.all(
                connection,
                """SELECT m.date_debut,m.date_fin FROM mouvements m
                   JOIN services s ON s.id_service=m.id_service
                   WHERE m.date_debut<%s AND (m.date_fin IS NULL OR m.date_fin>%s)
                   AND s.actif=1 AND (%s IS NULL OR m.id_service=%s)""",
                (end, start, service_id, service_id),
            )
            occupied_hours = sum(
                overlap_hours(row["date_debut"], row["date_fin"] or end, start, end)
                for row in occupied_rows
            )
            period_rate = occupancy_rate(occupied_hours, operational_hours)
            series = self._occupancy_series(connection, services, start, end)
            highest = max(
                (row for row in services if row["taux"] is not None),
                key=lambda row: row["taux"],
                default=None,
            )
            thresholds = {
                row["nom"]: float(row["seuil_occupation"]) for row in services
            }
            exceeded = [
                point for point in series
                if point["taux"] is not None
                and point["taux"] > thresholds.get(point["service"], 100)
            ]
            return {
                "services": services,
                "totals": totals,
                "admissions": events["admissions"] or 0,
                "sorties": events["sorties"] or 0,
                "transfers": transfers or 0,
                "average_stay_days": round(float(average), 2) if average is not None else None,
                "alerts": active_alerts,
                "outage_hours": round(outage_hours, 2),
                "period_occupancy": period_rate,
                "top_service": highest,
                "threshold_periods": exceeded,
                "series": series,
                "period_start": start,
                "period_end": end,
            }
        finally:
            connection.close()

    def _occupancy_series(self, connection, services, start, end):
        """Construit une série d'occupation journalière pour chaque service."""
        points = []
        number_of_days = max(1, (end.date() - start.date()).days + 1)
        step_days = max(1, (number_of_days + 6) // 7)
        for day_offset in range(0, number_of_days, step_days):
            point = start + timedelta(days=day_offset)
            if point >= end:
                break
            point_end = min(point + timedelta(days=step_days), end)
            for service in services:
                movements = self.all(
                    connection,
                    """SELECT date_debut,date_fin FROM mouvements
                       WHERE id_service=%s AND date_debut<%s
                       AND (date_fin IS NULL OR date_fin>%s)""",
                    (service["id_service"], point_end, point),
                )
                occupied_hours = sum(
                    overlap_hours(
                        movement["date_debut"],
                        movement["date_fin"] or point_end,
                        point,
                        point_end,
                    )
                    for movement in movements
                )
                beds = self.all(
                    connection,
                    "SELECT id_lit FROM lits WHERE id_service=%s",
                    (service["id_service"],),
                )
                outages = self.all(
                    connection,
                    """SELECT date_debut,date_fin FROM indisponibilites
                       WHERE date_debut<%s AND (date_fin IS NULL OR date_fin>%s)
                       AND id_lit IN (SELECT id_lit FROM lits WHERE id_service=%s)""",
                    (point_end, point, service["id_service"]),
                )
                unavailable_hours = sum(
                    overlap_hours(
                        outage["date_debut"],
                        outage["date_fin"] or point_end,
                        point,
                        point_end,
                    )
                    for outage in outages
                )
                total_hours = (point_end - point).total_seconds() / 3600
                operational_hours = max(
                    0.0, len(beds) * total_hours - unavailable_hours
                )
                points.append({
                    "date": point,
                    "service": service["nom"],
                    "taux": occupancy_rate(occupied_hours, operational_hours),
                })
        return points
