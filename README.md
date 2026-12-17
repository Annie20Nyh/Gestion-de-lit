<<<<<<< HEAD
# Gestion et optimisation de l’occupation des lits hospitaliers

Application de bureau de simulation en Python 3, PyQt6, MySQL et Matplotlib,
structurée selon le modèle MVC. Elle n’utilise que des patients fictifs et ne
prend aucune décision médicale.

## Architecture

- `hospital_occupancy/models/` : règles métier séparées par table; voir
  `hospital_occupancy/models/README.md` pour retrouver rapidement chaque module.
- `hospital_occupancy/controllers/` : liaison entre actions et modèle.
- `hospital_occupancy/views/` : formulaires PyQt et graphiques Matplotlib.
- `hospital_occupancy/database.py` : connexion, configuration et initialisation MySQL.
- `main.py` : démarrage.
- `RESUME_FONCTIONS.md` : explication des fonctions principales du code.
- `schema.sql` : schéma SQL pour inspection/exécution depuis phpMyAdmin.

## Préparation

1. Installer Python 3.10+, MySQL Server et une base locale.
2. Créer un environnement virtuel et installer les dépendances :

   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows : .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Configurer l’accès MySQL via les variables d’environnement :

   ```bash
   export HOSPITAL_DB_HOST=127.0.0.1
   export HOSPITAL_DB_PORT=3306
   export HOSPITAL_DB_USER=root
   export HOSPITAL_DB_PASSWORD=mot_de_passe_local
   export HOSPITAL_DB_NAME=hospital_lits
   ```

   La base `hospital_lits` doit exister (elle peut être créée dans phpMyAdmin).
   L’utilisateur configuré doit avoir les droits sur cette base pour créer les
   tables et lire/écrire ses données; il n’a pas besoin du droit global de créer
   des bases.
4. Démarrer avec `python main.py`. Au premier lancement, le jeu de démonstration
   est créé. Les données existantes ne sont pas effacées au démarrage.

## Données de démonstration

Le générateur fournit exactement 4 services, 40 lits, 20 patients fictifs et
30 séjours (20 terminés, 10 en cours), avec mouvements de transfert et
indisponibilités. Le jeu inclut un service proche de la saturation et des services
à plus faible occupation. Les codes patients sont pseudonymisés. Aucun dossier réel
n’est utilisé.

## Utilisation et hypothèses

- L’admission affecte un lit disponible et enregistre un mouvement.
- Sorties et transferts ferment l’affectation en cours, puis créent l’historique
  correspondant dans une transaction MySQL.
- Le taux sur période est calculé en heures puis converti en journées-lits :
  heures occupées / heures opérationnelles × 100. Les indisponibilités sont
  déduites de la capacité; les intervalles sont bornés par la période sélectionnée.
- Les scénarios sont des estimations simples : les admissions ajoutées sont
  supposées occuper immédiatement un lit pendant toute la période. Elles ne
  créent ni séjours ni affectations réels.
- Les seuils configurables génèrent des alertes d’occupation, de saturation et
  de lits indisponibles.

## Tests

Les tests unitaires des calculs indépendants de la base se lancent avec :

```bash
python -m unittest discover -s tests -v
```

Les scénarios T1–T15 du cahier des charges sont également listés dans
`tests/SCENARIOS.md`; les opérations transactionnelles nécessitent une instance
MySQL locale pour les essais manuels.

## Déclaration d’usage de l’IA

Un assistant IA a été utilisé pour structurer l’architecture MVC, générer des
éléments de modèle et d’interface, et proposer des tests. L’étudiant doit vérifier
les requêtes MySQL, exécuter les tests et être capable d’expliquer et de modifier
les règles métier.
=======
# Gestion-de-lit
>>>>>>> 451b2a8121fdd6b3734b822a31962c6274ab9915
