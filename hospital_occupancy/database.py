import os
import re
from contextlib import contextmanager

import mysql.connector
from mysql.connector import Error


class DatabaseError(RuntimeError):
    """Erreur de connexion ou d'initialisation MySQL."""


class Database:
    #Gère la connexion MySQL, les transactions et la création du schéma

    def __init__(self, host, port, user, password, database):
        #Mémorise les paramètres MySQL et vérifie le nom de la base.
        if not re.fullmatch(r"[A-Za-z0-9_]+", database):
            raise DatabaseError("Le nom de base MySQL ne peut contenir que lettres, chiffres et _.")
        self.config = {
            "host": host,
            "port": port,
            "user": user,
            "password": password,
            "database": database,
            "charset": "utf8mb4",
            "use_unicode": True,
        }

    @classmethod
    def from_environment(cls):
        """Construit la configuration depuis les variables HOSPITAL_DB_*."""
        return cls(
            os.getenv("HOSPITAL_DB_HOST", "127.0.0.1"),
            int(os.getenv("HOSPITAL_DB_PORT", "3306")),
            os.getenv("HOSPITAL_DB_USER", "root"),
            os.getenv("HOSPITAL_DB_PASSWORD", ""),
            os.getenv("HOSPITAL_DB_NAME", "hospital_lits"),
        )

    def connect(self, include_database=True):
        """Ouvre une connexion MySQL et transforme les erreurs en message explicite."""
        config = dict(self.config)
        if not include_database:
            config.pop("database")
        try:
            return mysql.connector.connect(**config)
        except Error as exc:
            raise DatabaseError(
                f"Connexion MySQL impossible : {exc}. Vérifiez que MySQL est démarré "
                "et que les paramètres HOSPITAL_DB_* sont corrects."
            ) from exc

    @contextmanager
    def transaction(self):
        #Fournit une connexion transactionnelle et annule les écritures en cas d'erreur.
        connection = self.connect()
        try:
            connection.start_transaction()
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self):
        #Crée les tables de l'application si elles n'existent pas déjà.
        schema = [
            """CREATE TABLE IF NOT EXISTS services (
                id_service INT AUTO_INCREMENT PRIMARY KEY,
                nom VARCHAR(120) NOT NULL UNIQUE,
                categorie VARCHAR(120) NOT NULL,
                description TEXT NULL,
                seuil_occupation DECIMAL(5,2) NOT NULL DEFAULT 80,
                actif TINYINT(1) NOT NULL DEFAULT 1,
                seuil_indisponibilite INT NOT NULL DEFAULT 2,
                CHECK (seuil_occupation BETWEEN 1 AND 100),
                CHECK (seuil_indisponibilite >= 0)
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS lits (
                id_lit INT AUTO_INCREMENT PRIMARY KEY,
                code_lit VARCHAR(40) NOT NULL UNIQUE,
                id_service INT NOT NULL,
                etat ENUM('Disponible','Occupé','Indisponible') NOT NULL DEFAULT 'Disponible',
                motif_indisponibilite VARCHAR(255) NULL,
                description TEXT NULL,
                FOREIGN KEY (id_service) REFERENCES services(id_service)
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS patients (
                id_patient INT AUTO_INCREMENT PRIMARY KEY,
                code_patient VARCHAR(60) NOT NULL UNIQUE,
                date_creation DATETIME NOT NULL
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS sejours (
                id_sejour INT AUTO_INCREMENT PRIMARY KEY,
                id_patient INT NOT NULL,
                id_service INT NOT NULL,
                date_admission DATETIME NOT NULL,
                date_sortie DATETIME NULL,
                statut ENUM('En cours','Terminé') NOT NULL,
                FOREIGN KEY (id_patient) REFERENCES patients(id_patient),
                FOREIGN KEY (id_service) REFERENCES services(id_service),
                INDEX idx_sejour_patient_statut (id_patient, statut)
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS mouvements (
                id_mouvement INT AUTO_INCREMENT PRIMARY KEY,
                id_sejour INT NOT NULL,
                id_lit INT NOT NULL,
                id_service INT NOT NULL,
                date_debut DATETIME NOT NULL,
                date_fin DATETIME NULL,
                type_mouvement ENUM('Admission','Transfert','Sortie') NOT NULL,
                FOREIGN KEY (id_sejour) REFERENCES sejours(id_sejour),
                FOREIGN KEY (id_lit) REFERENCES lits(id_lit),
                FOREIGN KEY (id_service) REFERENCES services(id_service),
                INDEX idx_mouvement_lit_dates (id_lit, date_debut, date_fin),
                INDEX idx_mouvement_sejour (id_sejour)
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS indisponibilites (
                id_indisponibilite INT AUTO_INCREMENT PRIMARY KEY,
                id_lit INT NOT NULL,
                date_debut DATETIME NOT NULL,
                date_fin DATETIME NULL,
                motif VARCHAR(255) NOT NULL,
                FOREIGN KEY (id_lit) REFERENCES lits(id_lit),
                CHECK (date_fin IS NULL OR date_fin > date_debut)
            ) ENGINE=InnoDB""",
            """CREATE TABLE IF NOT EXISTS alertes (
                id_alerte INT AUTO_INCREMENT PRIMARY KEY,
                id_service INT NULL,
                type_alerte VARCHAR(80) NOT NULL,
                description TEXT NOT NULL,
                regle TEXT NOT NULL,
                date_alerte DATETIME NOT NULL,
                active TINYINT(1) NOT NULL DEFAULT 1,
                FOREIGN KEY (id_service) REFERENCES services(id_service),
                INDEX idx_alerte_active (active, id_service, type_alerte)
            ) ENGINE=InnoDB""",
        ]
        connection = self.connect()
        try:
            cursor = connection.cursor()
            for statement in schema:
                cursor.execute(statement)
            connection.commit()
        except Error as exc:
            raise DatabaseError(f"Initialisation du schéma MySQL impossible : {exc}") from exc
        finally:
            connection.close()
