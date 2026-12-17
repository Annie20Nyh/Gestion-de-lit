-- Schéma de l'application de gestion des lits hospitaliers.
-- Dans phpMyAdmin, sélectionnez d'abord la base hospital_lits, puis exécutez ce fichier.
-- Toutes les tables sont InnoDB pour prendre en charge les clés étrangères et transactions.

CREATE TABLE IF NOT EXISTS services (
    id_service INT AUTO_INCREMENT PRIMARY KEY,
    nom VARCHAR(120) NOT NULL UNIQUE,
    categorie VARCHAR(120) NOT NULL,
    description TEXT NULL,
    seuil_occupation DECIMAL(5,2) NOT NULL DEFAULT 80,
    actif TINYINT(1) NOT NULL DEFAULT 1,
    seuil_indisponibilite INT NOT NULL DEFAULT 2,
    CONSTRAINT chk_services_seuil_occupation
        CHECK (seuil_occupation BETWEEN 1 AND 100),
    CONSTRAINT chk_services_seuil_indisponibilite
        CHECK (seuil_indisponibilite >= 0)
) ENGINE=InnoDB
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS lits (
    id_lit INT AUTO_INCREMENT PRIMARY KEY,
    code_lit VARCHAR(40) NOT NULL UNIQUE,
    id_service INT NOT NULL,
    etat ENUM('Disponible', 'Occupé', 'Indisponible') NOT NULL DEFAULT 'Disponible',
    motif_indisponibilite VARCHAR(255) NULL,
    description TEXT NULL,
    CONSTRAINT fk_lits_services
        FOREIGN KEY (id_service) REFERENCES services(id_service)
) ENGINE=InnoDB
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS patients (
    id_patient INT AUTO_INCREMENT PRIMARY KEY,
    code_patient VARCHAR(60) NOT NULL UNIQUE,
    date_creation DATETIME NOT NULL
) ENGINE=InnoDB
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS sejours (
    id_sejour INT AUTO_INCREMENT PRIMARY KEY,
    id_patient INT NOT NULL,
    id_service INT NOT NULL,
    date_admission DATETIME NOT NULL,
    date_sortie DATETIME NULL,
    statut ENUM('En cours', 'Terminé') NOT NULL,
    CONSTRAINT fk_sejours_patients
        FOREIGN KEY (id_patient) REFERENCES patients(id_patient),
    CONSTRAINT fk_sejours_services
        FOREIGN KEY (id_service) REFERENCES services(id_service),
    INDEX idx_sejours_patient_statut (id_patient, statut)
) ENGINE=InnoDB
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS mouvements (
    id_mouvement INT AUTO_INCREMENT PRIMARY KEY,
    id_sejour INT NOT NULL,
    id_lit INT NOT NULL,
    id_service INT NOT NULL,
    date_debut DATETIME NOT NULL,
    date_fin DATETIME NULL,
    type_mouvement ENUM('Admission', 'Transfert', 'Sortie') NOT NULL,
    CONSTRAINT fk_mouvements_sejours
        FOREIGN KEY (id_sejour) REFERENCES sejours(id_sejour),
    CONSTRAINT fk_mouvements_lits
        FOREIGN KEY (id_lit) REFERENCES lits(id_lit),
    CONSTRAINT fk_mouvements_services
        FOREIGN KEY (id_service) REFERENCES services(id_service),
    INDEX idx_mouvements_lit_dates (id_lit, date_debut, date_fin),
    INDEX idx_mouvements_sejour (id_sejour)
) ENGINE=InnoDB
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS indisponibilites (
    id_indisponibilite INT AUTO_INCREMENT PRIMARY KEY,
    id_lit INT NOT NULL,
    date_debut DATETIME NOT NULL,
    date_fin DATETIME NULL,
    motif VARCHAR(255) NOT NULL,
    CONSTRAINT fk_indisponibilites_lits
        FOREIGN KEY (id_lit) REFERENCES lits(id_lit),
    CONSTRAINT chk_indisponibilites_dates
        CHECK (date_fin IS NULL OR date_fin > date_debut),
    INDEX idx_indisponibilites_lit_dates (id_lit, date_debut, date_fin)
) ENGINE=InnoDB
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS alertes (
    id_alerte INT AUTO_INCREMENT PRIMARY KEY,
    id_service INT NULL,
    type_alerte VARCHAR(80) NOT NULL,
    description TEXT NOT NULL,
    regle TEXT NOT NULL,
    date_alerte DATETIME NOT NULL,
    active TINYINT(1) NOT NULL DEFAULT 1,
    CONSTRAINT fk_alertes_services
        FOREIGN KEY (id_service) REFERENCES services(id_service),
    INDEX idx_alertes_actives (active, id_service, type_alerte)
) ENGINE=InnoDB
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
