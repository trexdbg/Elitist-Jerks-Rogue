# Elitist Jerks Rogue — WoW Forever

Projet de theorycraft PvE : comparer plusieurs spécialisations, équipements et rotations de voleur sur différents profils de boss. Le moteur doit être spécifique à WoW Forever, et non une copie des règles de Classic.

## Recherche en cours

- [Catalogue des sources et preuves](docs/sources.md)
- [Premières données numériques (78 lignes)](data/mecaniques.csv)

## Contraintes Python

Python 3 standard, sans dépendance externe au départ. Fonctions courtes, noms explicites, commentaires en français, données CSV séparées du calcul. Pas de framework ni de classes complexes. Toute hypothèse doit être identifiée et chaque mécanique testable séparément.

## Architecture proposée

- `data/` : données versionnées des talents, sorts, objets, sets, poisons, buffs et boss, avec sources et statut de validation.
- `sim/` : moteur de simulation événementielle (attaques, ticks d'énergie, GCD, cooldowns, procs, DoT, phases de boss).
- `profiles/` : configurations de personnages, équipements, talents, priorités de rotation et rencontres.
- `tests/` : tests unitaires des mécaniques, reproductibilité et comparaison aux logs.
- Interface web locale de comparaison disponible (prototype v0.2).

## Exigences

- Comparer des configurations complètes sur un même combat, avec graines reproductibles et plusieurs itérations.
- Calculer DPS moyen, dispersion, détail des dégâts par source, uptime des buffs, énergie générée/perdue et nombre de procs.
- Gérer les deux armes séparément : vitesse, dégâts, compétence, table d'attaque et poison.
- Gérer les points de combo, finishers, refunds, énergie maximale, ticks, GCD, cooldowns et priorités de rotation.
- Compter les pièces réellement équipées pour activer tous les seuils de set atteints. Les effets peuvent être passifs, conditionnels, déclenchés ou temporaires.
- Profils de boss : niveau, armure, résistances/immunités, accès au dos, temps hors mêlée, phases, cibles secondaires, durée. Les paramètres non vérifiés restent explicites.
- Buffs et debuffs de raid configurables ; éviter les doubles comptages.
- Conserver la provenance des valeurs et les versions/hotfixes. Toute donnée supposée doit être identifiée ; ne pas présenter une estimation comme un DPS validé.

## Première mécanique documentée : Darkmantle (T0.5)

- Seuil : 4 pièces.
- Effet : une attaque de mêlée peut restaurer 20 énergie.
- Statut : seuil et montant corroborés par plusieurs bases WoW Forever (consultées le 11 décembre 2026).
- Mesure communautaire EV-0144 : 0,83 PPM (modèle 0,8), coups blancs réussis ; 1 900 procs sur 70 840 coups pour T0 et T0.5 combinés. À revalider sur le live. Voir docs/sources.md.
- Ne pas utiliser automatiquement les 35 énergie de Classic, ni transformer le proc en +20 énergie maximale.
- Le moteur devra enregistrer énergie brute, effective et perdue au cap.

Sources :
- https://www.wowhead.com/forever/item-set=1676/darkmantle-armor
- https://raiddex.com/en/wow-forever/sets/darkmantle-armor-2
- https://raiddex.com/en/wow-forever/spells/rogue-armor-energize
- https://foreverdb.net/sim/rogue (référence communautaire à contrôler ; armure serveur notamment incertaine).

## Roadmap

1. Définir les règles de combat et leur provenance ; isoler les hypothèses.
2. Implémenter le moteur événementiel et les tests (énergie, swings, combo, procs).
3. Intégrer les talents et rotations Assassination / Combat / Subtlety adaptés à Forever.
4. Alimenter la base de stuff, sets, enchants, poisons, buffs et boss.
5. Confronter les sorties aux logs en jeu et mesurer les écarts.
6. Ajouter une comparaison de builds, des stat weights locaux et une interface.

## État

Collecte initiale de sources et prototype Python v0.1 implémenté et testé. Aucun classement BiS ni DPS validé en jeu à ce stade.

## Prototype Python v0.1

Lancer `python main.py` pour comparer les profils de démonstration et `python -m unittest -v` pour les tests. Voir [documentation du moteur](docs/moteur_v01.md). Ce prototype n'est pas un simulateur DPS validé en jeu. Les trois spécialisations complètes et l'import des données restent à faire.

## Interface web v0.2 — Windows

Installer [Python 3.10+](https://www.python.org/downloads/windows/), télécharger et extraire le dépôt, puis double-cliquer sur **lancer.bat**. Le navigateur ouvre http://127.0.0.1:8765/ (alternative : `py -3 web_app.py`). Aucune dépendance externe. Comparaison de deux profils sur deux boss fictifs. [Guide Windows et limites](docs/interface_windows.md). Tests : `python -m unittest -v`.

## Performance v0.3

Interface : jusqu'à 20 000 combats par scénario (80 000 au total), 1 à 4 processus CPU, graine configurable, intervalle de confiance et temps de calcul. Lancer `py -3 benchmark.py` pour mesurer les performances sur Windows. [Mesures et limites](docs/performance_v03.md).

## Catalogue Rogue dagues

567 objets rares/épiques, ilvl > 50, cuir pour les pièces d'armure, filtre DPS physique, 45 dagues. Les effets incertains sont identifiés, les objets ambigus sont hors catalogue actif. Buffs, consommables et enchantements importés. [Catalogue et limites](docs/catalogue_equipement.md). Le catalogue n'est pas encore relié à un sélecteur d'équipement complet.

## Optimiseur v0.4

Depuis l'interface locale, ouvrir **Optimiseur de builds dagues**. Sélection des objets par emplacement, buffs permanents, consommables, enchantements statiques, recherche progressive et parallèle. [Documentation et limites](docs/optimiseur_v04.md). Classement partiel (effets manquants signalés), pas un BiS validé.

## v0.5 — Estropier et raciaux

Générateur Estropier rang 3 spécifique à Forever (hotfix du 7 décembre), deux frappes et quatre talents isolés. Comparaison multi-builds et manuelle, raciaux actifs Orc/Troll, filtre par emplacement et nouveaux indicateurs. [Mécaniques, provenance et limites](docs/v05_estropier.md). Les arbres de talents complets, Surin/Toxine et les autres raciaux ne sont pas encore simulés ; aucun BiS validé.

## v0.6 — Surin, énergie et poisons

Surin rang 2, Toxine, Flash of Steel, Boot Knife, Frappes implacables, Ruthlessness, Vigueur et autres talents DPS isolés. Critiques du poison instantané, modèle de toucher Estropier configurable, compteurs et formulaires mis à jour. [Documentation v0.6 et limites](docs/v06_energie_poisons.md). Les arbres légaux et les procs d'équipement restent prioritaires.

## v0.7 — Arbres, techniques, raciaux, procs

54 talents en trois arbres validables, quatre générateurs, saignements, Marque de mort, Embuscade, Exposer l'armure, premiers cooldowns, neuf choix de race, Stormshroud/Felstriker/Hand of Justice, Croisé et bijoux AP. [Guide et limites de la v0.7](docs/v07_combat_sets.md). Le mode arbre légal contrôle les contraintes, mais certains effets sont encore incomplets. Aucun BiS live validé.
