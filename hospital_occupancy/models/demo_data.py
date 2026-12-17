from datetime import datetime, timedelta

from hospital_occupancy.database import Database
from hospital_occupancy.models.hospital_model import HospitalModel


SERVICES = [
    ("Médecine générale", "Médecine", 65, 2),
    ("Chirurgie", "Chirurgie", 75, 2),
    ("Pédiatrie", "Pédiatrie", 70, 2),
    ("Maternité", "Obstétrique", 80, 2),
]


def reset_demo_data(database: Database, force=False):
    """Crée les données fictives de démonstration.

    Les données préexistantes sont conservées sans ``force=True``. Avec force,
    les tables applicatives sont vidées puis remplies dans une transaction.
    """
    connection = database.connect()
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT COUNT(*) FROM services")
        has_data = cursor.fetchone()[0] > 0
    finally:
        connection.close()
    if has_data and not force:
        return False

    with database.transaction() as connection:
        cursor = connection.cursor()
        for table in (
            "alertes", "indisponibilites", "mouvements", "sejours", "patients", "lits", "services"
        ):
            cursor.execute(f"DELETE FROM `{table}`")

        cursor = connection.cursor()
        cursor.executemany(
            """INSERT INTO services (nom,categorie,seuil_occupation,seuil_indisponibilite)
               VALUES (%s,%s,%s,%s)""",
            SERVICES,
        )
        cursor.execute("SELECT id_service,nom FROM services")
        service_ids = {name: service_id for service_id, name in cursor.fetchall()}
        bed_records = []
        for service_id in service_ids.values():
            for number in range(1, 11):
                state = "Indisponible" if number == 10 else "Disponible"
                bed_records.append((f"S{service_id}-{number:02d}", service_id, state))
        cursor.executemany(
            "INSERT INTO lits (code_lit,id_service,etat) VALUES (%s,%s,%s)",
            bed_records,
        )
        now = datetime.now().replace(microsecond=0)
        patients = [
            (f"PAT-FICT-{number:03d}", now - timedelta(days=120 - number))
            for number in range(1, 21)
        ]
        cursor.executemany(
            "INSERT INTO patients (code_patient,date_creation) VALUES (%s,%s)",
            patients,
        )
        cursor.execute("SELECT id_patient,code_patient FROM patients")
        patient_ids = {code: patient_id for patient_id, code in cursor.fetchall()}
        cursor.execute("SELECT id_lit,code_lit FROM lits")
        bed_ids = {code: bed_id for bed_id, code in cursor.fetchall()}
        for service_id in service_ids.values():
            cursor.execute(
                """INSERT INTO indisponibilites (id_lit,date_debut,motif)
                   SELECT id_lit,%s,'Maintenance planifiée'
                   FROM lits WHERE id_service=%s AND etat='Indisponible'""",
                (now - timedelta(days=3), service_id),
            )
        for index in range(1, 21):
            service_name = SERVICES[(index - 1) % len(SERVICES)][0]
            service_id = service_ids[service_name]
            admitted = now - timedelta(days=25 + index, hours=index % 12)
            discharged = admitted + timedelta(days=2 + index % 6)
            cursor.execute(
                """INSERT INTO sejours
                   (id_patient,id_service,date_admission,date_sortie,statut)
                   VALUES (%s,%s,%s,%s,'Terminé')""",
                (patient_ids[f"PAT-FICT-{index:03d}"], service_id, admitted, discharged),
            )
            stay_id = cursor.lastrowid
            bed_number = ((index - 1) % 8) + 1
            bed_id = bed_ids[f"S{service_id}-{bed_number:02d}"]
            if index <= 5:
                transfer_at = admitted + (discharged - admitted) / 2
                cursor.execute(
                    """INSERT INTO mouvements
                       (id_sejour,id_lit,id_service,date_debut,date_fin,type_mouvement)
                       VALUES (%s,%s,%s,%s,%s,'Admission')""",
                    (stay_id, bed_id, service_id, admitted, transfer_at),
                )
                cursor.execute(
                    """INSERT INTO mouvements
                       (id_sejour,id_lit,id_service,date_debut,date_fin,type_mouvement)
                       VALUES (%s,%s,%s,%s,%s,'Transfert')""",
                    (
                        stay_id,
                        bed_ids[f"S{service_id}-{bed_number + 1:02d}"],
                        service_id,
                        transfer_at,
                        discharged,
                    ),
                )
                cursor.execute(
                    """INSERT INTO mouvements
                       (id_sejour,id_lit,id_service,date_debut,date_fin,type_mouvement)
                       VALUES (%s,%s,%s,%s,%s,'Sortie')""",
                    (stay_id, bed_ids[f"S{service_id}-{bed_number + 1:02d}"],
                     service_id, discharged, discharged),
                )
            else:
                cursor.execute(
                    """INSERT INTO mouvements
                       (id_sejour,id_lit,id_service,date_debut,date_fin,type_mouvement)
                       VALUES (%s,%s,%s,%s,%s,'Admission')""",
                    (stay_id, bed_id, service_id, admitted, discharged),
                )
                cursor.execute(
                    """INSERT INTO mouvements
                       (id_sejour,id_lit,id_service,date_debut,date_fin,type_mouvement)
                       VALUES (%s,%s,%s,%s,%s,'Sortie')""",
                    (stay_id, bed_id, service_id, discharged, discharged),
                )
        per_service = {service_id: 0 for service_id in service_ids.values()}
        for index in range(21, 31):
            position = index - 21
            service_index = 0 if position < 8 else position - 7
            service_name = SERVICES[service_index][0]
            service_id = service_ids[service_name]
            patient_number = ((index - 21) % 20) + 1
            patient_id = patient_ids[f"PAT-FICT-{patient_number:03d}"]
            admitted = now - timedelta(days=1 + (index % 4), hours=index % 8)
            per_service[service_id] += 1
            bed_id = bed_ids[f"S{service_id}-{per_service[service_id]:02d}"]
            cursor.execute(
                """INSERT INTO sejours (id_patient,id_service,date_admission,statut)
                   VALUES (%s,%s,%s,'En cours')""",
                (patient_id, service_id, admitted),
            )
            stay_id = cursor.lastrowid
            cursor.execute(
                """INSERT INTO mouvements
                   (id_sejour,id_lit,id_service,date_debut,type_mouvement)
                   VALUES (%s,%s,%s,%s,'Admission')""",
                (stay_id, bed_id, service_id, admitted),
            )
            cursor.execute("UPDATE lits SET etat='Occupé' WHERE id_lit=%s", (bed_id,))

    HospitalModel(database).alerts()
    return True
