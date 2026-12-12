# Recherche WoW Forever — Rogue PvE niveau 60

État au 11 décembre 2026. Cible : jeu live, hotfix du 7 décembre inclus. Wowhead annonce le client 1.60.1.71346 du 9 décembre. Ne pas confondre données client et règles serveur.

## Méthode et niveaux de confiance

- OFFICIEL : valeur annoncée par Blizzard ; vérifier la date d'application.
- CLIENT : tooltip ou données client reproduites par un site tiers ; ne prouve pas les conditions côté serveur.
- MESURE : analyse de logs communautaire ; noter le build, l'échantillon et les incertitudes.
- MODELE : choix d'un simulateur, pas une preuve.
- INCONNU : ne pas inventer ni remplacer par zéro. Une valeur inconnue peut bloquer le calcul ou être testée comme hypothèse explicitement choisie.

Toutes les valeurs initiales sont réunies dans [data/mecaniques.csv](../data/mecaniques.csv). Les taux y sont en fractions (0.03 = 3 %). Les multiplicateurs sont des facteurs (1.3 = +30 %). Les identifiants de sources renvoient à ce document. Les données déjà mises à jour ne doivent pas recevoir une seconde fois les buffs du patch.

## A. Sources officielles

- B1 : [Hotfix du 7 décembre, message 20 de Kaivax](https://us.forums.blizzard.com/en/wow/t/wow-forever-hotfixes-december-7-2026/2403040/20). Eviscerate +11 %, Deadly Poison +35 %, Instant Poison +20 %, Garrote et Rupture +18 %. Mutilate 100 % arme, +50 % sur cible empoisonnée. Aggression 10/20/30 %. Hemorrhage 145 % (210 % dague), bonus saignements 40 %. Boot Knife -10 énergie au prochain finisher ; plafond Death Mark +50 %.
- B2 : [Fil officiel des hotfixes, jusqu'au 10 décembre](https://us.forums.blizzard.com/en/wow/t/wow-forever-hotfixes-december-10-2026/2403040). Le 20 novembre : Stormshroud 3 pièces = 3 % et 18 énergie ; Blade Flurry copie Shank. Le 23 novembre : correctifs de procs d'armes et suppression des world buffs à l'entrée en raid. Lire les mises à jour suivantes avant chaque version.
- B3 : [Annonce du tuning 4 et 7 décembre](https://us.forums.blizzard.com/en/wow/t/class-tuning-incoming-%E2%80%93-december-4-7/2438971). À utiliser comme historique, le hotfix live prime.

## B. Données client et équipement

- D1 : [Talents Forever Rogue](https://talentsforever.com/rogue). Arbres, rangs et changements ; build 71309 annoncé, mais plusieurs sections sont plus anciennes. Vérifier les rangs de niveau 60 séparément.
- D2 : [Wowhead — poisons, comparaison de builds](https://www.wowhead.com/forever/changes/spellbook/rogue/poisons). Build 71346 annoncé.
- D3 : [Wowhead — Assassination BiS](https://www.wowhead.com/forever/guide/classes/rogue/assassination/bis-gear). Tooltip Darkmantle 4 pièces +20 énergie ; guide daté du 1er décembre.
- D4 : [ForeverDB](https://foreverdb.net/) et [simulateur rogue](https://foreverdb.net/sim/rogue). Données extraites du client ; page de simulation du 3 décembre, antérieure au hotfix.
- D5 : [WCLBox](https://wowforever.wclbox.com/en), [Instant Poison](https://wowforever.wclbox.com/en/fashu/rogue/rogue-instant-poison). Historique des builds.
- D6 : [ForeverDiff Rogue](https://foreverdiff.com/classes/rogue/). Différences avec Classic.
- D7 : [SenseOS Rogue](https://senseos.gg/wiki/wow-forever/classes/rogue/). Inventaire des sorts/talents, client 71139.
- D8 : [MaxDPS database](https://maxdps.com/forever/database) et [talents](https://maxdps.com/forever/rogue/talents). Vérifier la fraîcheur des données.
- D9 : [Kovarel build 71309](https://kovarel.com/wow-forever/patches/1-60-1-71309). Diff de client ; utile pour Death Mark et rangs.
- D10 : [METAMMO spellbook](https://metammo.com/wow-forever/spellbook/rogue). Rangs par niveau.
- D11 : [wow-forever-kb](https://github.com/gBlaku/wow-forever-kb). Export JSON/CSV/SQLite d'objets, quêtes, loot. Candidat pour importer les objets, pas encore téléchargé ni audité.
- D12 : [ForgeWoW](https://forgewowdatabase.com/forever/guide-rogue.html). Sorts et conditions.
- D13 : [Guide rotation et poisons du 9 décembre](https://www.wofwforever.com/en/guides/wow-forever-rogue-dps-rotation/). Source secondaire pour valeurs des poisons rang max (IP VI 91–121, DP V 124/12 s). Recouper avec le client.

## C. Mesures WoWSims Forever (tag v1.0.37)

[Dépôt de référence](https://github.com/wowsims/forever/tree/v1.0.37) ; [dossiers de preuves](https://github.com/wowsims/forever/tree/v1.0.37/docs/evidence). Ne pas copier le moteur Go : utiliser les preuves et réécrire simplement en Python.

- E144 : [EV-0144 — sets de donjon](https://github.com/wowsims/forever/blob/v1.0.37/docs/evidence/EV-0144-reissued-dungeon-set-rows-and-dungeon-set-proc-rates.md). Lu. 26 porteurs T0/T0.5, 1 900 procs sur 70 840 coups réussis, estimation 0.83 PPM [0.80, 0.86] ; modèle arrondi 0.8 PPM. 0 proc associé aux 1 012 casts examinés. Les deux armes participent ; taux par coup blanc réussi = PPM * vitesse de base / 60. Logs des 11–17 novembre (build 70938). Les sets sont distincts : T0 5 pièces (set 184), T0.5 4 pièces (set 1676) ; proc 27787, énergie 27788. Ne pas mélanger le comptage des pièces. Revalider sur le live. Windfury inclus dans le modèle (E136).
- E136 : [EV-0136 — procs d'objets](https://github.com/wowsims/forever/blob/v1.0.37/docs/evidence/EV-0136-proc-rates-from-the-warcraft-logs-sweep.md). Introduction et méthode lues. 101 objets et un set, 600 rapports, principalement octobre-novembre ; mesures ultérieures sur Felstriker, armes, etc. Priorité : extraire les taux et conditions des armes pertinentes et enchantements.
- E86 : [EV-0086 — coefficients d'AP rogue](https://github.com/wowsims/forever/blob/v1.0.37/docs/evidence/EV-0086-rogue-baseline-ap-shares.md). Lu. Mesures avant/après build 71309, 154 rogues dans le corpus. Modèle post-hotfix : Eviscerate 0.029*1.113 AP par CP ; Garrote 0.0291*1.185 AP par tick ; Instant Poison 0.0100*1.205 AP par proc ; Deadly Poison 0.0089*(4/3) AP par tick et stack. Rupture par CP (voir C1), estimation plus incertaine. Ne pas utiliser l'AP brut de Warcraft Logs : celui-ci peut incorporer un terme de dégâts d'arme ; préférer l'AP de la feuille de personnage.
- E87 : [EV-0087 — Instant Poison](https://github.com/wowsims/forever/blob/v1.0.37/docs/evidence/EV-0087-instant-poison-proc-chance.md). Lu. Vérification en jeu à 20 %, sans effectif publié.
- E192 : [EV-0192 — Death Mark](https://github.com/wowsims/forever/blob/v1.0.37/docs/evidence/EV-0192-death-mark-stores-physical-damage.md). Lu. Logs du 24 novembre et 5 décembre. Stockage physique uniquement (saignements comptés double), sans poisons, Fiery Weapon ni Windfury du totem. Paiement après 6 s, sans nouvelle réduction d'armure ; aucun crit sur 63 paiements observés le 5 décembre. Attention au cap dynamique et aux cibles mortes avant le paiement.
- E261 : [EV-0261 — Dual Wield Specialization](https://github.com/wowsims/forever/blob/v1.0.37/docs/evidence/EV-0261-rogue-dual-wield-specialization-off-hand-share.md). Lu. Coups blancs OH = 50 % sans talent et 100 % à 2/2 (normalisé à arme/AP égaux) ; attaques spéciales OH non mesurées.
- E222 : [Venom avant dégâts Shank](https://github.com/wowsims/forever/blob/v1.0.37/docs/evidence/EV-0222-venom-goes-up-before-its-shanks-damage.md).
- E223 : [Mutilate vérifie le poison au cast](https://github.com/wowsims/forever/blob/v1.0.37/docs/evidence/EV-0223-mutilate-poison-bonus-reads-the-poisons-at-the-cast.md).
- E233 : [Blade Flurry et armure de la seconde cible](https://github.com/wowsims/forever/blob/v1.0.37/docs/evidence/EV-0233-blade-flurrys-copied-hit-pays-the-second-targets-armor.md).
- E256 : [Cumul des debuffs d'armure](https://github.com/wowsims/forever/blob/v1.0.37/docs/evidence/EV-0256-faerie-fire-curse-of-recklessness-dust-cloud-and-expose-armor-beside-another-armor-debuff.md).
- E263 : [Boot Knife et finisher raté](https://github.com/wowsims/forever/blob/v1.0.37/docs/evidence/EV-0263-boot-knife-charge-on-a-finisher-that-misses.md).
- E269 : [Preparation et CD Shank](https://github.com/wowsims/forever/blob/v1.0.37/docs/evidence/EV-0269-preparation-finishes-shanks-cooldown.md).
- E275 : [Lord Valthalak et armure](https://github.com/wowsims/forever/blob/v1.0.37/docs/evidence/EV-0275-lord-valthalak-melee-before-armor.md).
- E91 : [Résistances magiques](https://github.com/wowsims/forever/blob/v1.0.37/docs/evidence/EV-0091-spell-resistance-constant-fit.md).
- E128 : [Windfury et procs](https://github.com/wowsims/forever/blob/v1.0.37/docs/evidence/EV-0128-windfury-strike-rolls-weapon-procs-at-white-chance.md).
- E7 : [Hand of Justice et copies d'attaques](https://github.com/wowsims/forever/blob/v1.0.37/docs/evidence/EV-0007-hand-of-justice-and-sweeping-strikes-copies.md).
Les dossiers E222 à E7 ci-dessus sont identifiés, pas encore analysés intégralement.

## D. Implémentations et validation croisée

- C1 : [WoWSims Rogue](https://github.com/wowsims/forever/tree/v1.0.37/sim/rogue) : fichiers par capacité, données générées, tests et talents. Fichiers poisons.go, rupture.go, shank.go, death_mark.go et spell_data_auto_gen.go lus au moins partiellement. Pour Rupture, facteur AP par tick selon CP = [0, .01, .02, .03, .03, .03] * 1.175 (modèle à confirmer). IDs des rangs max dans le CSV à titre de clés de recherche.
- C2 : [WoWSims sets](https://github.com/wowsims/forever/blob/v1.0.37/sim/common/forever/items_sets.go) : seuils T0 et T0.5, effets hors DPS. T0 3 pièces +30 AP. T0.5 6 pièces : bonus d'attaque à identifier précisément.
- C3 : [WoWSims objets et enchants](https://github.com/wowsims/forever/tree/v1.0.37/sim/common/forever).
- C4 : [WoWSims core](https://pkg.go.dev/github.com/wowsims/forever@v1.0.36/sim/core). Formules de ratings, hit, expertise, gestion d'énergie.
- C5 : [Gunba Forever sim : audit rogue de septembre](https://github.com/gunba/wow-forever-sim/blob/forever/docs/beta-pass/rogue.md). Historique utile mais coefficients Classic présumés dépassés par E86.
- C6 : [Kovarel sim Rogue](https://kovarel.com/wow-forever/tools/sims/rogue/dps).
- C7 : [Wowcalc theorycraft](https://wowcalc.net/en/forever/theorycrafting/rogue).
- C8 : [DPS Forever](https://dpsforever.com/rogue).
- C9 : [DPS Dojo](https://www.dpsdojo.com/).
- C10 : [Brokenmeta](https://brokenmeta.gg/en/wow-forever/simulateur-dps/?spec=rogue_combat). Signale les règles Classic supposées.
- C11 : [Warcraft Logs Forever](https://forever.warcraftlogs.com/). Source de validation primaire, rapports de raid disponibles ; pas encore collectés directement.
- C12 : [Forever Meta performances](https://forevermeta.gg/performance/). Agrégats de raid, comparaison indicative ; ne prouvent pas les coefficients.
- C13 : [Icy Veins stats](https://www.icy-veins.com/wow-forever/combat-rogue-melee-dps-pve-stat-priority) et [Timesaver stats](https://timesaver.gg/guides/wow-forever/rogue/combat/stats). Hit, expertise, skill, hâte ; vérifier contre logs, ne pas figer les caps de raid.

## E. Inventaire des trous de données (avant moteur DPS)

1. Tables de coups blancs et jaunes : miss selon niveau et skill, dual wield, dodge, parry, glancing et multiplicateur, crit suppression, crit cap. Table poison séparée : application, hit magique, resist, crit.
2. Formules : AP/agi/force/rating par race au niveau 60, normalisation des armes, armure (constante et ordre des debuffs), hâte, énergie (tick, cap, phase, GCD, refunds).
3. Rangs max : coût, CD, coefficient d'arme, dégâts min/max, AP, CP, durée et ticks de toutes les attaques ; Slice and Dice ; Shank ; Poised ; Expose Armor. Lire les données client à jour et les preuves.
4. Talents : tous les rangs et interactions, en particulier Hack and Slash selon les deux armes, Seal Fate avec Mutilate, Relentless Strikes, Venom, Boot Knife, Preparation, Death Mark (cap, stockage), Blade Flurry.
5. Objets : stats de chaque slot, sets Shadowcraft/Darkmantle/Stormshroud et raid, trinkets (Hand of Justice, autres), enchants, armes (Felstriker, Thrash Blade, etc.). Déclencheur, chance/PPM, ICD, durée, école, stacking et éligibilité.
6. Boss : nom, ID, niveau, armure mesurée, résistances/immunités, uptime mêlée, dos, nombre de cibles, durée/phases. Ne pas imposer 3731 d'armure comme valeur Forever démontrée.
7. Buffs et consommables, Windfury, debuffs (cumul), raciaux, legacy perks. World buffs désactivés à l'entrée en raid selon B2.
8. Validation : collecter des logs et comparer par composante (dégâts moyens, coups, procs, énergie, uptime), pas uniquement DPS global.

## F. Règles de programmation demandées

Python 3, bibliothèque standard, fonctions courtes, variables explicites, commentaires en français. Données modifiables en CSV, calculs séparés ; pas de framework, pas de classes complexes, pas de dépendance externe au départ. Les noms des capacités en anglais correspondent aux logs et au client. Commencer par une fonction à la fois avec tests simples. Le moteur n'est pas encore implémenté.

## V05 — Estropier et raciaux (12 décembre 2026)

Voir [les sources et hypothèses détaillées de la v0.5](v05_estropier.md) : notes Blizzard du 7 décembre, données client pour le rang 3 et les talents, notes raciales du 26/27 octobre. Les valeurs sont reprises dans `data/mecaniques.csv` ; les hypothèses de calcul ne constituent pas une mesure live.

## V06 — Surin, énergie et poisons

[Documentation de la v0.6](v06_energie_poisons.md) : comparaison au client du 11 décembre et à WoWSims v1.0.39. Le modèle de toucher Estropier est configurable ; les nouvelles valeurs sont dans mecaniques.csv.
