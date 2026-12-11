# Vérification T0/T0.5 : chance fixe ou PPM ?

11 décembre 2026. Recalcul indépendant des tableaux publiés, pas des événements bruts. Source [EV-0144, v1.0.38, lignes 201–247](https://github.com/wowsims/forever/blob/v1.0.38/docs/evidence/EV-0144-reissued-dungeon-set-rows-and-dungeon-set-proc-rates.md#rogue-armor-energize-sets-184-and-1676), [issue 964](https://github.com/wowsims/forever/issues/964). Spell déclencheur 27787, gain 27788. Logs du 11 au 17 novembre. Les deux sets déclenchent le même sort et le tooltip Forever annonce 20 énergie.

## Recalcul

Exclure les 9 lignes ayant plusieurs vitesses de référence (impossible de répartir précisément leurs coups par vitesse avec le tableau seul). Garder 28 lignes, 52038 coups et 1379 procs. La vitesse indiquée pour deux armes est une référence agrégée (moyenne harmonique utilisée par les auteurs), pas nécessairement la vitesse de chacune des armes. Séparer à 2 s.

| Groupe | Lignes | Coups | Procs | Vitesse pondérée par coups | Chance/coup | PPM normalisé |
|---|---:|---:|---:|---:|---:|---:|
| Référence < 2 s | 9 | 18099 | 387 | 1.5310 | 2.1382% | 0.83796 |
| Référence >= 2 s | 19 | 33939 | 992 | 2.1457 | 2.9229% | 0.81732 |

Chance = somme(procs)/somme(coups). PPM = somme(procs)/somme(coups*vitesse/60). Les deux taux normalisés diffèrent d'environ 2.5% alors que le taux par coup est 37% supérieur dans le groupe lent. Ce résultat soutient la normalisation PPM. Les groupes ne sont pas randomisés ; différences de joueurs, armes, boss, hâte et coups supplémentaires possibles.

## T0.5 seul

| Rapport | Vitesse de référence | Coups | Procs |
|---|---:|---:|---:|
| gBDMLv8J1K7nqkpd | 1.47 | 2381 | 42 |
| H2T7NDqBgm6LxGYK | 1.47 | 1658 | 34 |
| 7fz9Kk8rY6jyQAbL | 1.98 | 475 | 9 |

1.47 : 76/4039 = 1.88%. 1.98 : 9/475 = 1.89%. Les seules données T0.5 ne départagent pas les deux hypothèses (9 procs seulement dans la configuration lente). Ensemble T0.5 : 85/4514, environ 0.74 PPM, intervalle publié 0.57–0.84. T0 : 1815/66326, 0.84 PPM, intervalle publié 0.81–0.87. Le sort partagé et les mesures combinées justifient un modèle initial de 0.8 PPM, mais ne démontrent pas séparément les règles de chaque main ni l'identité parfaite des deux sets.

## Limites et validation live

Impossible de récupérer directement le rapport brut WCL via l'accès web actuel ; aucun accès serveur ni test en jeu effectué. Pas de preuve indépendante sur le build du 11 décembre. Ne pas traiter les commentaires historiques Wowhead ou un champ de chance client à 100% comme taux serveur. Prévoir un test contrôlé avec mêmes pièces, même cible, vitesse de base contrastée (ex. 1.4 et 2.8), sans hâte ni Windfury ni talents/effets qui donnent des attaques supplémentaires. Maintenir l'énergie sous le cap autant que possible sans ajouter de coups éligibles, compter les événements 27788 et les coups blancs réussis par main. Viser plusieurs milliers de coups par configuration. Comparer chance par coup et PPM normalisé. Tester ensuite hâte et attaques spéciales séparément.

Modèle initial : 0.8 PPM par main éligible sur vitesse de base (hypothèse de répartition par main ; les sources ont agrégé les deux mains), conserver l'option d'un taux fixe pour analyse de sensibilité. Ne pas confondre PPM normalisé et procs par minute de combat.
