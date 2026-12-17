"""Simulation de variations de demande et de capacité sans écriture métier."""

from hospital_occupancy.models.common import (
    BusinessRuleError,
    occupancy_rate,
)


class SimulationModel:
    #Estime les effets de scénarios à partir de la capacité actuelle."""

    def __init__(self, database, statistics_model, services_model):
        #Associe les simulations aux indicateurs et à la liste des services.
        self.database = database
        self.statistics = statistics_model
        self.services = services_model

    def simulate(self, scenario, service_id, amount, period_days=7):
        #Retourne la capacité et le taux estimés sans modifier les tables réelles.
        if amount < 0 or period_days <= 0:
            raise BusinessRuleError("Les paramètres de simulation doivent être positifs.")
        selected = next(
            (row for row in self.services.list_services()
             if row["id_service"] == int(service_id)),
            None,
        )
        if not selected or not selected["actif"]:
            raise BusinessRuleError("Sélectionnez un service actif.")
        snapshot = self.statistics.dashboard(service_id=service_id, synchronize=False)
        row = next(
            item for item in snapshot["services"]
            if item["id_service"] == int(service_id)
        )
        occupied = row["occupes"] or 0
        available = row["disponibles"] or 0
        unavailable = row["indisponibles"] or 0
        initial_capacity = occupied + available
        initial_rate = occupancy_rate(occupied, initial_capacity)
        if scenario == "Admissions supplémentaires":
            simulated_occupied = min(occupied + amount, initial_capacity)
            simulated_capacity = initial_capacity
            note = (
                f"{amount} admission(s) fictive(s), supposée(s) immédiate(s); "
                "les séjours réels restent inchangés."
            )
            alerts = ["Demande supérieure aux lits disponibles."] if amount > available else []
        elif scenario == "Indisponibilité de lits":
            if amount > available:
                raise BusinessRuleError(
                    "La simulation ne peut rendre indisponibles que des lits disponibles."
                )
            simulated_capacity = max(0, initial_capacity - amount)
            simulated_occupied = occupied
            note = f"{amount} lit(s) disponible(s) retiré(s) temporairement."
            alerts = (
                ["Risque de saturation."]
                if simulated_capacity == 0 or occupied >= simulated_capacity else []
            )
        elif scenario == "Réouverture de lits":
            if amount > unavailable:
                raise BusinessRuleError(
                    "Le nombre demandé dépasse les lits actuellement indisponibles."
                )
            simulated_capacity = initial_capacity + amount
            simulated_occupied = occupied
            note = f"{amount} lit(s) indisponible(s) remis en service (simulation uniquement)."
            alerts = []
        else:
            raise BusinessRuleError("Scénario inconnu.")
        rate = occupancy_rate(simulated_occupied, simulated_capacity)
        threshold = float(row["seuil_occupation"])
        if rate is not None and rate > threshold:
            alerts.append(f"Le seuil de {threshold} % est dépassé.")
        return {
            "scenario": scenario,
            "service": selected["nom"],
            "period_days": period_days,
            "initial_capacity": initial_capacity,
            "initial_rate": initial_rate,
            "simulated_capacity": simulated_capacity,
            "simulated_rate": rate,
            "capacity_difference": simulated_capacity - initial_capacity,
            "rate_difference": round(rate - initial_rate, 2)
            if rate is not None and initial_rate is not None else None,
            "alerts": alerts,
            "note": note,
            "unchanged": True,
        }
