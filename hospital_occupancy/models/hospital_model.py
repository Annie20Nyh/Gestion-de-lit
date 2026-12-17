"""Façade qui assemble les modèles spécialisés de chaque table."""

from hospital_occupancy.models.alerts_model import AlertModel
from hospital_occupancy.models.beds_model import BedModel
from hospital_occupancy.models.common import (
    BusinessRuleError,
    occupancy_rate,
    overlap_hours,
)
from hospital_occupancy.models.movements_model import MovementModel
from hospital_occupancy.models.patients_model import PatientModel
from hospital_occupancy.models.services_model import ServiceModel
from hospital_occupancy.models.simulation_model import SimulationModel
from hospital_occupancy.models.statistics_model import StatisticsModel
from hospital_occupancy.models.stays_model import StayModel
from hospital_occupancy.models.unavailability_model import UnavailabilityModel


class HospitalModel:
    """Expose une API unique au contrôleur tout en séparant le code par table."""

    def __init__(self, database):
        """Construit les modèles spécialisés autour de la même base MySQL."""
        self.database = database
        self.services = ServiceModel(database)
        self.beds = BedModel(database)
        self.patients = PatientModel(database)
        self.movements = MovementModel(database)
        self.stays = StayModel(database, self.beds, self.movements)
        self.unavailabilities = UnavailabilityModel(database)
        self.statistics = StatisticsModel(database, self.beds)
        self.alerts_table = AlertModel(database, self.statistics)
        self.simulations = SimulationModel(database, self.statistics, self.services)

    def list_services(self):
        """Retourne les services depuis le modèle de la table services."""
        return self.services.list_services()

    def create_service(self, name, category, threshold, description="", outage_threshold=2):
        """Crée un service via son modèle spécialisé."""
        return self.services.create_service(name, category, threshold, description, outage_threshold)

    def update_service(self, service_id, name, category, threshold, description, outage_threshold):
        """Met à jour un service via son modèle spécialisé."""
        return self.services.update_service(
            service_id, name, category, threshold, description, outage_threshold
        )

    def set_service_active(self, service_id, active):
        """Active ou désactive un service sans supprimer son historique."""
        return self.services.set_service_active(service_id, active)

    def list_beds(self, service_id=None, state=None, code=None):
        """Retourne les lits filtrés via le modèle de la table lits."""
        return self.beds.list_beds(service_id, state, code)

    def create_bed(self, code, service_id, description=""):
        """Crée un lit via son modèle spécialisé."""
        return self.beds.create_bed(code, service_id, description)

    def update_bed(self, bed_id, code, service_id, description):
        """Modifie un lit via son modèle spécialisé."""
        return self.beds.update_bed(bed_id, code, service_id, description)

    def list_patients(self):
        """Retourne les patients fictifs enregistrés."""
        return self.patients.list_patients()

    def create_patient(self, code):
        """Crée un patient fictif pseudonymisé."""
        return self.patients.create_patient(code)

    def list_stays(self, active_only=False):
        """Retourne les séjours via le modèle des séjours."""
        return self.stays.list_stays(active_only)

    def admit(self, patient_id, bed_id, admitted_at=None):
        """Enregistre une admission complète dans une transaction."""
        return self.stays.admit(patient_id, bed_id, admitted_at)

    def discharge(self, stay_id, discharged_at=None):
        """Clôture un séjour et met à jour son lit."""
        return self.stays.discharge(stay_id, discharged_at)

    def transfer(self, stay_id, destination_bed_id, transferred_at=None):
        """Transfère un séjour tout en conservant l'historique."""
        return self.stays.transfer(stay_id, destination_bed_id, transferred_at)

    def set_bed_unavailable(self, bed_id, start, end, reason):
        """Enregistre une période d'indisponibilité."""
        return self.unavailabilities.set_unavailable(bed_id, start, end, reason)

    def reopen_bed(self, bed_id):
        """Réouvre un lit indisponible."""
        return self.unavailabilities.reopen_bed(bed_id)

    def reopen_beds(self, service_id, count):
        """Réouvre plusieurs lits indisponibles d'un service."""
        return self.unavailabilities.reopen_beds(service_id, count)

    def movement_history(self, bed_id=None):
        """Retourne l'historique de la table mouvements."""
        return self.movements.history(bed_id)

    def dashboard(self, start=None, end=None, service_id=None, synchronize=True):
        """Retourne les indicateurs calculés par le modèle des statistiques."""
        return self.statistics.dashboard(start, end, service_id, synchronize)

    def alerts(self):
        """Actualise et retourne les alertes actives."""
        return self.alerts_table.refresh_active()

    def simulate(self, scenario, service_id, amount, period_days=7):
        """Calcule un scénario sans modifier les données enregistrées."""
        return self.simulations.simulate(scenario, service_id, amount, period_days)
