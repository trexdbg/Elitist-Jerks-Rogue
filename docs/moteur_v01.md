# Moteur Python v0.1 — prototype expérimental

## Lancer

Python 3.8+ sans dépendance. Depuis la racine :

    python main.py
    python -m unittest -v

moteur.py contient les fonctions, profils.py les paramètres d'exemple, main.py affiche une comparaison sur 1000 combats de 180 secondes par configuration, test_moteur.py vérifie sept propriétés du moteur.

## Lire le moteur

1. Initialisation énergie, points de combo, swings des deux mains, prochain tick.
2. À chaque événement : gains d'énergie, ticks du poison, expiration des buffs, attaques blanches, puis décision de rotation.
3. Choisir le prochain événement par min(). Pas de boucle sur un pas arbitraire.
4. Retourner dégâts par source, compteurs, énergie brute/utile/perdue et DPS.
5. Moyenne et écart-type des répétitions avec graine déterministe.

## Données et limites

- Profils entièrement illustratifs, pas un stuff réel ni un boss nommé ; AP avant bonus T0 3 pièces, statistiques effectives d'attaque saisies manuellement. Aucun classement BiS.
- Armure : modèle communautaire de docs/audit_2026-12-11.md, armure déjà réduite par debuffs.
- T0 5 pièces ou T0.5 4 pièces : +20 énergie, 0.8 PPM par main sur coup blanc réussi, sans double comptage ni ICD supposé. Le partage par main reste une hypothèse. Alternative de chance fixe via set_mode. Voir docs/verification_proc_t0.md. T0 3 pièces +30 AP. Autres seuils non implémentés.
- Énergie : 10/s, tick paramétrable (2s par défaut, 0.1s possible), phase initiale fixe ; pas de validation du tick serveur. GCD 1s, refund 80% provisoire généralisé.
- Coefficients AP post-hotfix EV-0086 : Instant 0.01205 par proc, Deadly 0.0089*4/3 par tick et stack, Eviscerate 0.032277 par CP. Dégâts de base, coûts, durée SnD, multiplicateurs, normalisation et règles de poison encore à vérifier. Poison : jet d'application à chaque hit réussi et jet de toucher séparé, DP 5 stacks, ticks 3s, refresh durée 12s sans reset du tick, pas de crit, résistances agrégées. Pas de consommation de charges. Les attaques spéciales éligibles et cette gestion DP doivent être contrôlées.
- Table de combat à un jet, critique 2x, glancing configurable. Pas de block, pas de table par main, pas de conversion hit/skill/expertise ni suppression crit calculée.
- Rotation volontairement basique : SnD si absent et seuil CP atteint, Eviscerate à 5 CP, sinon Sinister Strike. Pas de pooling volontaire, refresh anticipé, ouverture furtive, Mutilate, Shank, saignements, Death Mark, cooldowns, raciaux, Windfury ni autres procs d'objets. Les trois spécialisations complètes restent à implémenter.
- Combat continu monocible ; nature=0 représente une immunité, pas une résistance mesurée. Pas de phases ni mouvement.
- Comparaison set ON/OFF à statistiques identiques : isolation du bonus, non comparaison de deux équipements réels. Les jets partagent une graine initiale, mais les événements peuvent décaler le flux RNG.

## Tests locaux effectués

7 tests unittest réussis. Les tests vérifient les formules internes, reproductibilité, désactivation du set, immunité Nature, bilan et cap énergie, absence de dégâts/procs sur coups ratés, et stabilité des procs PPM lorsque deux armes passent de 1.5 à 2.8s. Ces tests vérifient le code contre ses hypothèses, pas les mécaniques live.

Résultats de démonstration (1000 combats par profil, 180 s) : 312.16 DPS avec 4p T0.5 contre 309.43 sans ; sur une cible immunisée Nature 249.98 contre 246.39. Ne pas utiliser ces chiffres pour choisir du stuff en jeu.

## Prochaine étape

Intégrer les rangs réels des capacités, les talents et effets propres aux trois spécialisations, puis une conversion explicite du stuff en stats. Valider chaque mécanisme par des logs. Les fichiers CSV de recherche restent des sources documentaires, pas encore importées automatiquement.
