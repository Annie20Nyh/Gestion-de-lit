"""Accès à l'historique de la table `mouvements`."""

from hospital_occupancy.models.common import TableModel


class MovementModel(TableModel):
#Consulte les admissions, transferts et sorties historisés."""

    def active_for_stay(self, connection, stay_id):
        #Retourne l'affectation ouverte d'un séjour, verrouillée pour écriture."""
        return self.one(
            connection,
            """SELECT * FROM mouvements WHERE id_sejour=%s AND date_fin IS NULL
               FOR UPDATE""",
            (stay_id,),
        )

    def close(self, connection, movement_id, end_time):
        "Clôt une affectation existante dans la transaction fournie."""
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE mouvements SET date_fin=%s WHERE id_mouvement=%s",
            (end_time, movement_id),
        )

    def record(self, connection, stay_id, bed_id, service_id, start_time,
               movement_type, end_time=None):
        """Ajoute un événement d'admission, transfert ou sortie historisé."""
        cursor = connection.cursor()
        cursor.execute(
            """INSERT INTO mouvements
               (id_sejour,id_lit,id_service,date_debut,date_fin,type_mouvement)
               VALUES (%s,%s,%s,%s,%s,%s)""",
            (stay_id, bed_id, service_id, start_time, end_time, movement_type),
        )
        return cursor.lastrowid

    def history(self, bed_id=None):
        """Retourne l'historique complet ou celui du lit sélectionné."""
        query = """SELECT m.*,l.code_lit,p.code_patient,s.nom AS service
                   FROM mouvements m
                   JOIN lits l ON l.id_lit=m.id_lit
                   JOIN sejours j ON j.id_sejour=m.id_sejour
                   JOIN patients p ON p.id_patient=j.id_patient
                   JOIN services s ON s.id_service=m.id_service"""
        values = ()
        if bed_id:
            query += " WHERE m.id_lit=%s"
            values = (bed_id,)
        query += " ORDER BY m.date_debut DESC,m.id_mouvement DESC"
        connection = self.database.connect()
        try:
            return self.all(connection, query, values)
        finally:
            connection.close()
