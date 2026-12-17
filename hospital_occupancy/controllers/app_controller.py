from datetime import datetime, timedelta

from hospital_occupancy.models.hospital_model import HospitalModel
from hospital_occupancy.models.demo_data import reset_demo_data


class AppController:
    #Transmet les actions de la vue vers le modèle métier.

    def __init__(self, database):
        #Construit le contrôleur avec la connexion à la base de données.
        self.model = HospitalModel(database)

    def services(self):
        #Retourne la liste des services.
        return self.model.list_services()

    def beds(self, service_id=None, state=None, code=None):
        #Recherche les lits par service, état et/ou fragment de code.
        return self.model.list_beds(service_id, state, code)

    def patients(self):
        #Retourne les patients fictifs enregistrés.
        return self.model.list_patients()

    def stays(self, active_only=False):
        #Retourne les séjours, éventuellement limités aux séjours en cours.
        return self.model.list_stays(active_only)

    def add_service(self, name, category, threshold, description, outage_threshold):
        #Demande au modèle d'enregistrer un nouveau service.
        return self.model.create_service(name, category, threshold, description, outage_threshold)

    def set_service_active(self, service_id, active):
        #Active ou désactive un service sans supprimer son historique.
        return self.model.set_service_active(service_id, active)

    def update_service(self, service_id, name, category, threshold, description, outage_threshold):
        #Transmet au modèle les nouvelles informations d'un service.
        return self.model.update_service(
            service_id, name, category, threshold, description, outage_threshold
        )

    def add_bed(self, code, service_id, description):
        #Demande au modèle de créer un lit dans un service actif.
        return self.model.create_bed(code, service_id, description)

    def update_bed(self, bed_id, code, service_id, description):
        #Transmet au modèle les informations modifiées d'un lit.
        return self.model.update_bed(bed_id, code, service_id, description)

    def add_patient(self, code):
        #Crée un patient fictif identifié par un code pseudonymisé.
        return self.model.create_patient(code)

    def admit(self, patient_id, bed_id):
        #Enregistre une admission après validation des règles métier.
        return self.model.admit(patient_id, bed_id)

    def discharge(self, stay_id):
        #Clôture un séjour et libère ou marque indisponible son lit.
        return self.model.discharge(stay_id)

    def transfer(self, stay_id, destination_bed_id):
        #Transfère un séjour vers un lit disponible.
        return self.model.transfer(stay_id, destination_bed_id)

    def set_bed_unavailable(self, bed_id, start, end, reason):
        #Enregistre une période d'indisponibilité pour un lit.
        return self.model.set_bed_unavailable(bed_id, start, end, reason)

    def reopen_bed(self, bed_id):
        #Clôture l'indisponibilité active du lit et le remet en service.
        return self.model.reopen_bed(bed_id)

    def movement_history(self, bed_id=None):
        #Retourne les mouvements de tous les lits ou d'un lit donné.
        return self.model.movement_history(bed_id)

    def dashboard(self, days=7, service_id=None):
        #Calcule les indicateurs pour les derniers jours et un service optionnel.
        end = datetime.now()
        return self.model.dashboard(end - timedelta(days=days), end, service_id)

    def alerts(self):
        #Met à jour les alertes calculées et retourne les alertes actives.
        return self.model.alerts()

    def simulate(self, scenario, service_id, amount, days):
        #Calcule un scénario sans enregistrer de modification dans la base.
        return self.model.simulate(scenario, service_id, amount, days)

    def reset_demo_data(self, confirmed=False):
        #Réinitialise le jeu fictif seulement si l'appel est explicitement confirmé.
        return reset_demo_data(self.model.database, force=confirmed)
