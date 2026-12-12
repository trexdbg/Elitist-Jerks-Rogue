# v0.5 — Estropier et premiers raciaux offensifs

## Lancer

`lancer.bat` sous Windows, puis **Optimiseur de builds dagues**. Les générateurs Attaque pernicieuse / Estropier et les raciaux peuvent être sélectionnés ensemble, comme les armes et les poisons, pour la recherche progressive. La page manuelle accepte aussi ces options ; sélectionner deux normalisations dague 1,7 pour Estropier.

Le filtre local du catalogue conserve les objets déjà sélectionnés ; la sélection multiple reste disponible avec Ctrl+clic. Les pièces réelles, les buffs et les consommables de v0.4 restent disponibles. Les compteurs de casts, les dégâts main droite/gauche, les casts sur cible empoisonnée, les procs de Destin scellé, les CP perdus et l'utilisation des raciaux sont affichés. Les quatre talents sont des rangs fixes par recherche (pas encore des axes combinatoires).

## Mécaniques et provenance

- Correctif officiel du 7 décembre 2026 : 100 % dégâts d'arme, +50 % sur cible empoisonnée. https://worldofwarcraft.blizzard.com/en-us/news/24315281/wow-forever-hotfixes-december-1-2026
- Rang 3, niveau 60 : +88 par frappe, 60 énergie, deux dagues, 2 CP. Rangs 1 et 2 : +44 et +63. Données client compilées et vérifiées au 8 décembre (build 1.60.1.71309) : https://talentsforever.com/rogue/abilities/mutilate ; https://www.wowhead.com/forever/changes/spellbook/rogue/mutilate
- Destin scellé (3 rangs, 1/3 par rang) : un seul CP additionnel si au moins une des mains critique ; jamais deux procs sur le même cast. Source officielle : https://worldofwarcraft.blizzard.com/en-us/news/24310968
- Opportunité 4 % dégâts/rang (5 rangs), Mortalité +10 % du bonus de critique/rang (2 rangs), Blessures perforantes +5 points de % critique d'Estropier/rang (3 rangs) : https://talentsforever.com/rogue/abilities/mutilate
- Poison instantané seul ne laisse pas de poison persistant. Le poison mortel actif permet le bonus : https://classicwow.gg/forever/guides/rogue/assassination
- Orc Fureur sanguinaire : +10 % AP, 15 s, CD 120 s. Troll Berserker : +10 % vitesse d'attaque, 15 s, CD 180 s. Notes du 26/27 octobre et données client : https://www.bluetracker.gg/wow/topic/us-en/2360696-wow-forever-beta-development-notes-updated-november-2/ ; https://wowforeverplaybook.com/wow-forever-racials/

## Hypothèses implémentées à vérifier sur des journaux de combat

- Deux jets jaunes séparés. Dégâts normalisés à 1,7 pour chaque arme ; le multiplicateur OH est appliqué à l'ensemble de la frappe gauche, y compris le bonus fixe. Le bonus poison est déterminé avant les deux frappes, et seuls les poisons persistants effectivement simulés (Deadly Poison) comptent. Aucun poison externe au rogue dans cette version.
- Une frappe réussie suffit à générer 2 CP ; double échec : aucun CP et un remboursement de 80 % du coût. Résultat partiel, ordre des jets, formule OH, éligibilité précise des procs poisons et refunds à valider en jeu. T0/T0.5 restent uniquement sur blancs, conformément au modèle historique.
- Rangs de talents isolés et appliqués seulement à Estropier : pas d'arbre légal, aucun contrôle du budget de 51 points ou des prérequis, ni application de Mortalité/Destin scellé aux autres builders. Le choix Estropier représente le talent débloqué, pas une spécialisation complète. Surin, Toxine, Sang froid, les autres talents et finishers restent à intégrer.
- Raciaux Orc/Troll : usage automatique au pull et au CD, supposé hors GCD. Cumul AP avec potion puis multiplicateur de 1,1 ; hâte du Troll multiplicative avec Débiter, conservation de la progression de swing. Pas de statistiques nues raciales automatiques, autres raciaux passifs/actifs ou restrictions d'équipement liées à la race. 'Référence sans racial' est un contrôle, pas une race jouable.
- Les règles historiques de poison, régénération, armure et tables d'attaque n'ont pas été recalibrées ; aucune validation DPS live ni nouveau benchmark. L'optimiseur reste expérimental.

## Tests

`python -m unittest -v` inclut test_v05.py : dégâts déterministes, OH, double critique, échecs, poison actif et immunité, validation, raciaux, swings, reproductibilité, axes de recherche et interface.
