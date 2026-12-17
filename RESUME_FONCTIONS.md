# Résumé des fonctions du projet

Ce document explique le rôle des fonctions principales. Les docstrings présentes
dans les fichiers Python donnent également une explication directement dans le
code. L'application suit l'architecture MVC : modèle, contrôleur et vue.

## Démarrage

### `main.py`

- `main()` : crée l'application PyQt, charge la configuration MySQL, initialise les
  tables, crée les données de démonstration si la base est vide, puis ouvre la
  fenêtre principale.

## Connexion et schéma de base

### `hospital_occupancy/database.py`

- `DatabaseError` : signale un problème de connexion ou d'initialisation MySQL.
- `Database.__init__(host, port, user, password, database)` : enregistre les
  paramètres et vérifie que le nom de base ne contient pas de caractères SQL
  spéciaux.
- `Database.from_environment()` : lit les paramètres `HOSPITAL_DB_HOST`,
  `HOSPITAL_DB_PORT`, `HOSPITAL_DB_USER`, `HOSPITAL_DB_PASSWORD` et
  `HOSPITAL_DB_NAME`.
- `Database.connect(include_database=True)` : ouvre une connexion au serveur
  MySQL, avec ou sans sélection d'une base.
- `Database.transaction()` : ouvre une transaction ; valide les écritures si tout
  réussit et effectue un rollback si une erreur survient.
- `Database.initialize()` : crée les tables `services`, `lits`, `patients`,
  `sejours`, `mouvements`, `indisponibilites` et `alertes` si elles manquent.

## Modèle métier et base

Les modèles de chaque table sont séparés dans leurs propres fichiers. Le tableau
complet se trouve dans [`hospital_occupancy/models/README.md`](./hospital_occupancy/models/README.md).

### `hospital_occupancy/models/common.py`

- `BusinessRuleError` : exception utilisée pour expliquer un refus métier.
- `TableModel.one(...)` / `TableModel.all(...)` : lectures SQL paramétrées.
- `occupancy_rate(...)` : calcule le taux d'occupation et gère une capacité nulle.
- `overlap_hours(...)` : calcule la durée commune de deux intervalles.
- `parse_datetime(...)` : valide et convertit une date ISO en `datetime`.

### Modèles spécialisés

- `services_model.py` : `ServiceModel` lit, crée, modifie et active/désactive les
  services ainsi que leurs seuils.
- `beds_model.py` : `BedModel` lit, filtre, crée et modifie les lits; il
  synchronise également leur état avec les périodes d'indisponibilité.
- `patients_model.py` : `PatientModel` crée et lit les fiches fictives.
- `stays_model.py` : `StayModel` lit les séjours et gère admission, sortie et
  transfert. Les changements multi-tables sont conservés dans une transaction.
- `movements_model.py` : `MovementModel` lit l'historique et écrit/clôt les
  mouvements dans la transaction fournie.
- `unavailability_model.py` : `UnavailabilityModel` enregistre et clôt les
  indisponibilités, puis permet de rouvrir des lits.
- `alerts_model.py` : `AlertModel` calcule, actualise et lit les alertes.

### Modèles transversaux et façade

- `statistics_model.py` : `StatisticsModel` calcule les indicateurs et les séries
  d'occupation, à partir de plusieurs tables.
- `simulation_model.py` : `SimulationModel` estime les scénarios sans écrire de
  séjour réel.
- `hospital_model.py` : `HospitalModel` est la façade qui expose les méthodes
  attendues par le contrôleur et délègue aux modèles spécialisés.

### `hospital_occupancy/models/demo_data.py`

- `SERVICES` : données descriptives des quatre services fictifs initiaux.
- `reset_demo_data(database, force)` : initialise 4 services, 40 lits, 20 patients,
  30 séjours, des transferts et des indisponibilités. Les données existantes ne
  sont remplacées qu'avec une confirmation explicite (`force=True`).

## Contrôleur

### `hospital_occupancy/controllers/app_controller.py`

Le contrôleur transmet les actions de la fenêtre au modèle et prépare la période
du tableau de bord.

- `__init__(database)` : crée le modèle.
- `services()`, `beds(...)`, `patients()` et `stays(...)` : transmettent au modèle
  les demandes de lecture et les filtres.
- `add_service(...)`, `update_service(...)` et `set_service_active(...)` :
  transmettent les actions sur les services.
- `add_bed(...)` et `update_bed(...)` : transmettent les actions sur les lits.
- `add_patient(...)` : crée un patient fictif.
- `admit(...)`, `discharge(...)` et `transfer(...)` : déclenchent les mouvements
  d'un séjour.
- `set_bed_unavailable(...)`, `reopen_bed(...)` et `movement_history(...)` :
  gèrent les indisponibilités et l'historique.
- `dashboard(days, service_id)` : choisit l'intervalle de dates et demande les
  indicateurs filtrés.
- `alerts()` : demande le calcul et la lecture des alertes.
- `simulate(...)` : transmet les paramètres d'un scénario.
- `reset_demo_data(confirmed)` : réinitialise le jeu de démo après confirmation.

## Interface PyQt

### `hospital_occupancy/views/main_window.py`

- `ChartCanvas.__init__()` : crée une figure Matplotlib intégrée à Qt.
- `MainWindow.__init__(controller)` : construit les onglets et charge les données.
- `_table(headers)` : crée un tableau Qt non éditable.
- `_fill_table(table, rows, keys)` : affiche des enregistrements dans un tableau.
- `_build_dashboard()` : crée la vue des indicateurs, graphiques et alertes.
- `_build_services()` : crée les formulaires de service.
- `_build_beds()` : crée les formulaires, filtres et actions des lits.
- `_build_stays()` : crée les contrôles d'admission, sortie et transfert.
- `_build_simulation()` : crée le formulaire des scénarios simulés.
- `refresh()` : recharge et répartit les données dans les onglets.
- `_refresh_services()`, `_refresh_beds(...)`,
  `_refresh_admission_beds(...)`, `_refresh_stays()` : actualisent leurs tableaux.
- `_select_stay()`, `_select_service()`, `_select_bed()` : chargent l'élément
  sélectionné dans les champs d'action.
- `_refresh_dashboard()` : rafraîchit les indicateurs et les alertes.
- `_plot_occupancy(services)` : dessine la comparaison entre services.
- `_plot_trend(series)` : dessine l'évolution temporelle de l'occupation.
- `_run_action(action)` : exécute une action métier, signale les erreurs et
  actualise la fenêtre.
- `_add_service()`, `_update_service()`, `_deactivate_service()` et
  `_reactivate_service()` : gèrent les actions de l'onglet Services.
- `_add_bed()`, `_update_bed()`, `_set_unavailable()` et `_reopen_bed()` :
  gèrent les lits.
- `_show_history()` : affiche les mouvements du lit choisi.
- `_add_patient()`, `_admit()`, `_discharge()` et `_transfer()` : gèrent les
  opérations de séjour.
- `_simulate()` : affiche le résultat d'une simulation sans modifier la base.
- `_reset_demo()` : demande une confirmation avant de remplacer les données.

## Tests

### `tests/test_metrics.py`

- `test_rate_uses_operational_capacity()` : vérifie le calcul d'un taux normal.
- `test_zero_operational_capacity_is_not_calculable()` : vérifie le cas sans lit
  opérationnel.
- `test_period_overlap_is_clipped_to_requested_window()` : vérifie la limitation
  d'un intervalle à la période analysée.
- `test_non_overlapping_intervals_have_zero_hours()` : vérifie deux périodes sans
  intersection.

Les autres scénarios fonctionnels T1 à T15 sont décrits dans
`tests/SCENARIOS.md` et nécessitent la base MySQL pour être exécutés manuellement.
