# Organisation des modèles par table

Chaque fichier ci-dessous contient les fonctions qui lisent ou modifient
principalement la table indiquée. Les opérations qui touchent plusieurs tables
(admission, sortie et transfert) restent coordonnées dans le modèle des séjours
pour garantir une seule transaction atomique.

| Fichier | Table(s) principale(s) | Rôle |
|---|---|---|
| `services_model.py` | `services` | Création, modification, activation, seuils et liste des services |
| `beds_model.py` | `lits` | Création, modification, filtres et état des lits |
| `patients_model.py` | `patients` | Création et liste des patients fictifs |
| `stays_model.py` | `sejours` | Admission, sortie, transfert et liste des séjours |
| `movements_model.py` | `mouvements` | Écriture transactionnelle des mouvements et affichage de l'historique |
| `unavailability_model.py` | `indisponibilites` | Maintenance planifiée, clôture et réouverture des lits |
| `alerts_model.py` | `alertes` | Génération, mise à jour et lecture des alertes |
| `statistics_model.py` | Plusieurs tables | Indicateurs et séries statistiques du tableau de bord |
| `simulation_model.py` | Lecture seule | Scénarios sans écriture sur les données enregistrées |
| `common.py` | Partagé | Erreurs métier, accès SQL commun et calculs génériques |
| `hospital_model.py` | Façade MVC | Relie les modèles spécialisés au contrôleur |

Le schéma SQL complet reste disponible dans le fichier [`../../schema.sql`](../../schema.sql).
L'initialisation automatique de ce même schéma est dans `hospital_occupancy/database.py`.
