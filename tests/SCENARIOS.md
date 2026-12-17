# Scénarios de validation du cahier des charges

Les opérations marquées « MySQL » nécessitent une instance locale avec le schéma
initialisé.

| Test | Action | Résultat attendu |
|---|---|---|
| T1 | Créer un service valide | Service enregistré |
| T2 | Créer un second service au même nom | Création refusée |
| T3 | Créer un lit avec un code déjà utilisé | Création refusée |
| T4 | Admettre un patient dans un lit disponible | Séjour créé, lit occupé |
| T5 | Admettre dans un lit indisponible | Opération refusée |
| T6 | Admettre dans un lit occupé | Opération refusée |
| T7 | Clôturer avec une sortie avant/égale à l’admission | Opération refusée |
| T8 | Sortir un séjour en cours | Séjour terminé, lit libéré ou maintenu indisponible |
| T9 | Transférer vers un lit disponible | Deux mouvements historiques et une seule affectation active |
| T10 | Transférer vers un lit occupé | Opération refusée, état inchangé |
| T11 | Calculer sans séjour | Résultat sans erreur |
| T12 | Calculer un service sans lit opérationnel | « Non calculable » |
| T13 | Dépasser le seuil d’occupation | Alerte active générée |
| T14 | Simuler une indisponibilité | Capacité estimée ajustée, données réelles inchangées |
| T15 | Faire échouer un transfert | Transaction annulée, état initial conservé |

Les calculs indépendants de MySQL sont automatisés dans `test_metrics.py`.
