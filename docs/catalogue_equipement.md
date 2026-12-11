# Catalogue équipement Forever — 11 décembre 2026

Import réel, depuis WoWSims Forever [v1.0.39](https://github.com/wowsims/forever/releases/tag/v1.0.39) (20:57 UTC, 11 décembre), base [db.json](https://github.com/wowsims/forever/blob/v1.0.39/assets/database/db.json), blob c11e42619eb33571a36300a22eab4eaaebe5b2dc. Licence du dépôt upstream conservée. Les données du jeu restent attribuées à Blizzard. Les valeurs sont des données de travail communautaires, pas des spécifications officielles.

- Catalogue initial : 3563 objets avant filtre final. Voir la section de mise à jour ci-dessous pour les chiffres actifs.
- 434 consommables, 248 enchants, 269 suffixes, 38 entrées de taux de proc de sets. Tous les consommables et enchants sont conservés (y compris non Rogue) pour filtrage ultérieur.
- 69 champs de buffs/debuffs extraits du manifeste upstream (index de noms/IDs/catégories, pas des valeurs de tous les buffs). Les champs sans spellId peuvent être des réglages.
- Zones, NPC, factions, effets de sorts conservés pour identifier la provenance.

## Structure et lecture

data/equipement/ : un JSON par emplacement, un objet par ligne. Tous les champs upstream préservés (scalingOptions, sources, unique, classAllowlist, itemEffects, procRate, setId, weaponSkills, pseudoStats, restrictions lorsqu'elles sont fournies). data/forever/ : données communes et source.json. Les stats sont des clés numériques issues de [proto/common.proto](https://github.com/wowsims/forever/blob/v1.0.39/proto/common.proto) : 0 force, 1 agilité, 14 AP, 17 hit rating, 18 crit rating, 19 haste rating, 20 armor penetration, 21 expertise rating. 15 est AP distance et ne doit pas être ajouté à AP mêlée. Les valeurs de pseudoStats sont séparées (14 crit mêlée %, 15 crit sort %, 12 toucher mêlée %, 13 toucher sort %, 27 expertise %). Les unités de rating ne doivent pas être converties sans validation.

Type de main : 1 MH, 2 une main (MH ou OH), 3 OH. Dague weaponType=2. Ne pas dupliquer un unique, ne pas utiliser une OH en MH, respecter les groupes uniques et restrictions. Les sets 184 Shadowcraft / 1676 Darkmantle restent distincts. Compter les IDs réellement équipés. Les effets spéciaux sont enregistrés mais ne sont pas tous simulés. Ne pas classer les objets à procs non implémentés comme s'ils étaient complets.

## Consommables / buffs

Les données de consommables contiennent groupKey, catégorie, onUse et zoneStats si connus. Exemples : Major Frenzy Potion 250943 (+80 AP dans les stats client ; durée 30s à recouper), Thistle Tea 7676 (CD 300s, catégorie 1153 CD 120s ; effet énergie à auditer), Mongoose 13452 (+25 agi, +2% crit mêlée et sort), Swiftstrike Steak 250072 (+20 agi), Juju Power 12451 (+30 force), Juju Might 12460 (+40 AP), Winterfall Firewater 12820 (+35 AP), Ground Scorpok Assay 8412 (+25 agi), Dense Sharpening Stone 12404 (+8 dégâts arme), Instant Poison VI 8928, Deadly Poison V 20844. Les flacons Natural Accuracy 274273 (+20 hit rating), Aggression 274274 (+28 crit rating), Precision 274275 (+20 expertise rating), Swiftness 274276 (+20 haste rating) ont un bonus de 30 endurance et un effet DPS limité aux zoneIds fournis. Ne pas l'appliquer à Onyxia par défaut. Ne pas cumuler arbitrairement flacons/elixirs, buffs de même catégorie ou imbues ; règles à auditer.
Buffs raid : Battle Shout, Might, Kings, Mark of the Wild, Strength of Earth, Grace of Air, Windfury, Leader of the Pack, debuffs Sunder/Expose, FF/CoR, vulnérabilités. Voir index. Les world buffs doivent être désactivés pour les raids selon hotfix officiel déjà référencé.

## Recherche et vérification

- [Method Rogue consommables](https://www.method.gg/wow-forever/class-guides/assassination-rogue/enchants-and-consumables) 10 décembre.
- [Wowhead Combat consommables](https://www.wowhead.com/forever/guide/classes/rogue/combat/enchants-consumables-pve-dps) 5 décembre, relu par Simonize.
- [Forever Builds consommables](https://wowforeverbuilds.com/raids/consumables) : restrictions de zone.
- [WOWBIS couverture du loot](https://wowbis.app/data-status/) : contrôle du loot live en cours, ne pas considérer tous les objets phase 1 comme accessibles.
- [WoWSims manifeste buffs](https://github.com/wowsims/forever/blob/v1.0.39/tools/database/buffmanifest/buffs.go) : catégories et règles à vérifier.
- [WoWSims DB et procs](https://github.com/wowsims/forever/tree/v1.0.39/docs/evidence) : preuves pour taux et interactions.

## Filtre final demandé : rare et épique, cuir DPS

Catalogue actif : 567 objets (325 rares et 242 épiques), 45 dagues. 424 objets étiquetés phase 1 ; disponibilité live à vérifier. Parmi 1091 objets après filtre qualité, niveau et type, 75 sont isolés pour vérification manuelle et 449 exclus.

- Qualité exactement 3 ou 4. ilvl de scalingOptions["0"] strictement supérieur à 50 ; niveau requis <=60 si fourni. Pas de restriction sur niveau requis minimum.
- Tête, épaules, torse, poignets, gants, ceinture, jambes, pieds : cuir (armorType=2) seulement. Cape, collier, bagues et bijoux non soumis à la règle cuir. Dagues uniquement en mêlée, armes distance compatibles conservées.
- Écarter toute statistique positive d'intellect, soin, dégâts magiques, pénétration magique ou MP5 sur les stats de base. Force, agilité, AP, hit, crit, hâte, pénétration armure, expertise, dégâts physiques, compétence et pseudo-stats offensives constituent des indicateurs DPS. Endurance/esprit/résistances ne sont pas un motif d'exclusion s'ils accompagnent un équipement DPS. Les objets mixtes (DPS + stats défensives) restent candidats, pas des recommandations.
- Dagues sans stat offensive statique mais non caster et sans stat tank explicite conservées pour leurs dégâts d'arme ; Deceit conservée pour son effet à examiner.
- Certains bijoux à effet offensif potentiel conservés par ID, même sans stats : Maelstrom, Venomous Totem, Renataki, Jom Gabbar, etc. Leurs effets ne sont pas automatiquement simulés. Les effets inconnus ne justifient pas un classement BiS.
- data/audit_equipement/a_verifier.json : candidats ambigus, hors sélection active. data/audit_equipement/exclus.json : identifiants et motif des exclusions après le premier filtre. Ce n'est pas une validation manuelle exhaustive.
- T0, T0.5, Stormshroud et Devilsaur conservés intégralement. Consommables, buffs et enchantements inchangés.

| Emplacement | Total |
|---|---:|
| tete | 35 |
| cou | 48 |
| epaules | 32 |
| cape | 37 |
| torse | 34 |
| poignets | 29 |
| mains | 37 |
| taille | 38 |
| jambes | 35 |
| pieds | 47 |
| bagues | 71 |
| bijoux | 38 |
| dagues | 45 |
| distance | 41 |
