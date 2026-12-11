# Atelier v0.5 — modèle expérimental

## Utilisation

1. Python 3.10 ou plus récent, lancer.bat, navigateur sur /optimiseur.
2. Choisir les candidats pour chaque emplacement (Ctrl+clic ou Ajouter visibles). Les deux dagues sont obligatoires. Phase maximum, objets uniques et restrictions MH/OH contrôlés au calcul. Ilvl > 50, rare/épique, armure cuir et critères DPS sont ceux du catalogue v0.4, pas une nouvelle collecte.
3. Sélectionner des spécialisations prêtes à simuler ou un arbre personnalisé de 51 points. Les paliers et prérequis sont validés côté serveur. Les étoiles indiquent des effets non modélisés ou incomplets.
4. Choisir les politiques de rotation et les consommables à comparer. Une pierre exclut le poison de la même main. Les buffs numériques sont des suppléments hors buffs nommés (Kings prend le maximum, ne s'additionne pas). Les valeurs des buffs nommés restent des valeurs de travail.
5. Configurer la rencontre (durée, armure effective, résistance Nature, face/dos). Ce sont des profils génériques ; pas de scripts de rencontres ni d'interruptions.
6. Lancer la recherche : échantillonnage reproductible si le produit cartésien dépasse la limite, puis élimination progressive avec nouvelles graines. Aucune garantie d'optimum global. La configuration peut être sauvegardée localement et les finalistes rechargés ; le CSV exporte le classement.

## Sources et hypothèses

- Arbres/rangs : https://wowfdb.com/talents/rogue/ (snapshot 1.60.1.71346, 9 décembre 2026).
- Sorts et données : https://wowfdb.com/ ; https://www.wowhead.com/forever ; voir docs/sources.md pour la provenance historique et le modèle T0/T0.5.
- Shank : coût 5, gain 25, CD 10 s, dégâts 50% OH, pas de raté ordinaire. Le gain après esquive/parade, le moment exact de Venom et les interactions sont des hypothèses.
- Backstab +150 et 150% arme normalisée ; Mutilate deux frappes +88 par main, bonus de 50% si cible empoisonnée (Deadly ou poison externe déclaré). Instant Poison seul ne maintient pas actuellement ce statut.
- Eviscerate 60–180 +189 par CP et coefficient AP hérité du modèle précédent. Rupture : base du tooltip, scaling AP et comportement exact des ticks à vérifier.
- Death Mark : accumulation physique sur 6 s, cap tooltip à crit zéro, pas de validation de la correction critique ou de toutes les sources admissibles.
- Les effets de nombreux talents (coûts, multiplicateurs, procs, cooldowns), crit des poisons, règles de rafraîchissement et tables de boss sont des approximations à confronter à des logs Forever. Poised est représenté par une remise sur la première action ; Preparation par un reset simplifié. Ghostly Strike/Ambush sont des branches expérimentales désactivées par défaut.
- Blade Flurry est représenté uniquement par sa hâte, pas par du cleave. Pas de Windfury ni de scripts multi-cibles. Pas de validation des buffs exclusifs de faction ou de groupe ; ne sélectionner que les buffs réellement reçus.
- Procs T0/T0.5 : chance fixe ou PPM normalisé séparé pour chaque main, coups blancs réussis. Les autres procs d'objets, enchantements dynamiques, bonus de sets, compétences d'arme, suffixes et restrictions spécifiques ne sont pas tous implémentés. Les alertes du catalogue doivent être examinées. Le mode strict exclut les équipements signalés mais ne certifie pas les talents ni le modèle global.

## Validation logicielle

Le commit f28198752d4e32d5ee8839fe7a8cf9495f2caff2 a réussi les 25 tests et le benchmark sur Windows et Linux (Python 3.10).
Sur les runners GitHub : 500 combats en 0,720–0,741 s sous Windows et 1,675–1,706 s sous Linux, profils synthétiques. Multiprocessing spawn testé. Ces temps ne préjugent pas de ceux du PC du joueur ni d'une recherche complète. Voir https://github.com/trexdbg/Elitist-Jerks-Rogue/actions/runs/48879958347 .
Les tests vérifient le fonctionnement logiciel, pas la justesse des dégâts sur le serveur. Il faut des logs de combat contrôlés pour calibrer les règles et les effets encore incertains.
