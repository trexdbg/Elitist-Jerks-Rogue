# Performance v0.3

Aucune dépendance externe. Le moteur simule les événements, sans remplacer les procs par leur moyenne. Optimisations : préparer les taux PPM par main et les chances de poison avant la boucle, ne pas stocker tous les résultats détaillés, sélectionner le prochain événement sans liste temporaire. 400 combats comparés à v0.2 (100 graines sur chacun des quatre profils fictifs) : mêmes résultats exacts.

Interface : 10 à 20 000 combats par scénario, 4 scénarios donc 80 000 maximum par requête. Graine initiale configurable ; chaque combat utilise graine+i. Le mode auto choisit au plus 4 processus CPU. Sous 500 combats par scénario, exécution séquentielle. Multiprocessing avec spawn et garde __main__, compatible avec le modèle de lancement Windows, mais Windows réel non testé. Une tâche par scénario, donc au plus 4 processus actifs. Pas de progrès en direct ni annulation dans le navigateur ; la requête attend les résultats. Utiliser moins de processus si le PC manque de ressources.

## Mesures locales

Python 3.13 sous Linux, quota 4 CPU, profils fictifs par défaut, combats 180 s. Chronométrage calcul complet des quatre scénarios. Valeurs ponctuelles, pas garanties Windows.

| Par scénario | Total | Séquentiel | 4 processus | DPS A boss 1 | Marge IC95 |
|---:|---:|---:|---:|---:|---:|
|500|2000|1.47 s|1.60 s|312.45|1.14|
|2000|8000|5.71 s|2.86 s|312.01|0.59|
|5000|20000|14.33 s|5.69 s|311.94|0.37|

Avant optimisation : 1.577 s pour 500 par scénario ; 6.508 s pour 2000. Le parallélisme a un coût de démarrage. Mesurer sur sa machine avec `py -3 benchmark.py`. Le benchmark complet peut durer plus longtemps selon le PC.

## Statistiques

Écart-type des DPS individuels, min/max observés, erreur standard = écart-type / sqrt(N), marge approximative IC95 = 1.96 * erreur standard. L'intervalle estime l'incertitude de la moyenne Monte Carlo, pas les erreurs des règles de jeu. L'écart entre deux builds n'a pas encore son propre intervalle de confiance ; ne pas déduire une significativité du seul chevauchement de leurs IC. Les graines sont partagées entre scénarios, mais le flux de jets diverge quand les événements diffèrent. Comparaison exacte séquentiel/parallèle testée. 13 tests unittest réussis. Lancer `py -3 -m unittest -v`.

Le moteur reste un prototype à rotation Combat simplifiée. Aucune nouvelle mécanique WoW Forever validée dans cette version.
