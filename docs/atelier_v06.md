# Atelier v0.6 — effets dynamiques, rencontres et EP

Le catalogue v0.4 est conservé (567 objets, 45 dagues). Les sélecteurs, talents et rotations v0.5 sont maintenus.

## Effets d'équipement

- Felstriker : 0,5 PPM sur la main équipée, frappes blanches et spéciales réussies ; aura commune 3 s, attaques de mêlée critiques garanties. EV-0136.
- Heart of Wyrmthalak : 1,95 PPM sur les attaques réussies, 112–168 Feu, triple contre Orcs (EV-0133 et tooltip Wowhead).
- Maelstrom : 1 PPM, 200–300 Nature (EV-0283, logs 9–10 décembre 2026).
- Hand of Justice : 1 % sur cible ordinaire, 3 % contre Nains, attaque MH supplémentaire ; ICD de 2 s issu du catalogue, pas de récursion des effets d'équipement.
- Crusader : +100 force pendant 15 s, 1 PPM (EV-0135, mesure 0,95), taux modifiable ; auras indépendantes par main, cumul à valider.
- Blackhand's Breadth : +5 % crit mêlée contre la cible, 20 s / 300 s. Renataki : +60 énergie, 180 s. Kiss of the Spider : +20 % hâte, 15 s / 120 s.
- Activations à statistiques AP/force/agilité du catalogue (par exemple Earthstrike, Slayer's Crest, Molten Heart of the Mountain, Flamebreak Talisman) : valeurs et durées lues du snapshot v1.0.39. Déclenchement dès disponibilité, délai partagé selon la durée de catégorie du catalogue ; Renataki attend suffisamment de place en énergie.
- Devilsaur 2p : +2 % toucher mêlée. Stormshroud 2p : 10 % / 15–25 Nature ; 3p : 3 % / +18 énergie après le hotfix du 20 novembre ; 4p : +14 AP.

Sources consultées le 11 décembre 2026 :
- https://github.com/wowsims/forever/issues/964
- https://www.wowhead.com/forever/item=22321/heart-of-wyrmthalak
- https://www.wowhead.com/forever/spell=15600/hand-of-justice
- https://foreverdb.net/item/12590-felstriker
- https://foreverdb.net/item/19289-darkmoon-card-maelstrom
- https://foreverdb.net/item/13965-blackhands-breadth
- https://endgametools.com/en/wow-forever/items/19954
- https://www.wowhead.com/forever/item=22954/kiss-of-the-spider
- https://foreverdb.net/item/16252-formula-enchant-weapon-crusader
- https://foreverdb.net/set/143
- https://willocompanion.com/articles/stormshroud-armor-wow-forever
- https://wow-forever.gg/db/sets/142-stormshroud-armor/

Hypothèses : dégâts magiques des objets avec jet de toucher global, sans critique ni scaling magique, résistance agrégée, pas de récursion des procs d'objet. Les auras d'objet sont calculées dans le calendrier événementiel. Les valeurs du tooltip et les taux mesurés ne valident pas toutes ces interactions. Autres objets, bonus de sets, compétences d'arme, restrictions et enchantements restent incomplets.

## Rencontre

Cible ordinaire, Orc ou Nain ; conservation des dégâts Feu/Nature ; cycle de mouvement avec durée hors mêlée. Pendant l'absence, ticks, DoT et expiration continuent, attaques et rotation s'arrêtent, swings redémarrent au retour. Profil générique, pas un boss réel validé. Deux cibles possibles, deuxième armure configurable. Blade Flurry duplique les frappes de mêlée réussies, Shank inclus, selon l'armure secondaire ; pas de procs secondaires, pas de propagation des poisons, pas de rotation multi-cibles. Le classement maximise le DPS total et le résultat sépare DPS principal et secondaire.

## Poids EP

Option de calcul sur le premier build classé. AP, force, agilité, hit/crit/haste/expertise rating et pénétration d'armure ; différence finie positive par point, même graine pour référence et perturbations, IC95 sur différences appariées. EP = gain / gain AP, affiché uniquement si le gain AP est suffisamment précis. Coût supplémentaire de neuf séries de combats. Les caps et le build influencent ces poids ; ils ne sont pas universels.

## Validation

Tests de procs, activation partagée, aura Felstriker, extra attack non récursive, immunité, interruption, EP et parcours de formulaire ajoutés dans test_v06.py.
Workflow du commit e5a9de9f0fabf10693324c0027d66e58c82b9b71 réussi : https://github.com/trexdbg/Elitist-Jerks-Rogue/actions/runs/48883811005 .
Aucune calibration live personnelle ni validation visuelle dans un navigateur. 

## Suivi du calcul dans l'interface

Une recherche en cours à la fois via le nouveau formulaire JavaScript. Le serveur local multithread fournit les états de progression, le temps écoulé, l'étape et les séries terminées. Annulation coopérative à la prochaine fin de build (ou de série EP) ; un lot de calcul déjà soumis doit finir, donc pas d'arrêt immédiat. Les résultats restent en mémoire (cinq recherches au maximum) ; le formulaire HTML historique reste utilisable sans JavaScript. L'interface reste liée à 127.0.0.1:8765 et refuse les autres Host/Origin.

Tests dans test_jobs.py : routes HTTP, exécution parallèle depuis le serveur local, progression et interruption coopérative. Le benchmark contient aussi un profil avec Felstriker, Heart of Wyrmthalak, Hand of Justice et Crusader.

## Windfury et cumul des améliorations temporaires

- Windfury Totem : modèle réglable 20 % et ICD 0,1 s (EV-0002/EV-0008, https://github.com/wowsims/forever/issues/964) ; coup supplémentaire MH avec +315 AP (tooltip https://wow-forever.gg/db/spells/10614-windfury-totem/). Certaines sources de tooltip affichent +246 : réglage AP exposé à l'utilisateur. Blancs MH et attaques directes éligibles, Shank supposé éligible, pas de double tirage OH de Mutilate. Coup supplémentaire sans récursion des effets d'objet ; les interactions complètes restent à valider.
- Poison et pierre peuvent désormais être sélectionnés ensemble, indépendamment par main (https://www.wowhead.com/forever/fr/guide/consumables-elixirs-stacking-overview-guide et https://mobalytics.gg/wow-forever/profile/roguesdiary/classes/combat-rogue-leveling). La restriction de la v0.5 était trop conservatrice.
- Blade Flurry : ajout de Shank au cleave selon le correctif du 20 novembre, voir https://wow-forever.gg/db/spells/13877-blade-flurry/ . Le modèle secondaire est simplifié et non calibré sur logs.
