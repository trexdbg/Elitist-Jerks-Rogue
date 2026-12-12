# v0.6 — énergie, Surin et poisons

## Fonctionnalités
- Surin rang 2 (niveau 44+) : coût 5, gain 25 énergie, CD 10 s, frappe secondaire à 50 % sans miss/esquive/parade. Peut critiquer. Par défaut activé dans l'optimiseur, désactivé dans la comparaison manuelle et les anciens profils Python pour permettre la comparaison.
- Flash of Steel 0–5 : +3 énergie et -0,4 s de recharge par rang.
- Venom 0/1 : +20 points de chance de poison et +30 % dégâts pendant 6 s, aura appliquée AVANT la frappe de Surin.
- Boot Knife 0–5 : 20 % par rang, 2 CP et une charge de réduction de 10 énergie au prochain finisher, même raté. La charge ne se cumule pas.
- Relentless Strikes 0–5 : 4 % par rang et par CP dépensé de restituer 25 énergie ; Ruthlessness 0–3 : 20 % par rang de gagner un CP après finisher réussi. Vigor 0–2 : +5 énergie max/rang.
- Malice, Vile Poisons, Improved Poisons, Aggression, Coup de Grace : bonus par rang. Lethality et Seal Fate également appliqués à Sinister Strike. Les effets annexes (charges/dispel, Death Mark) restent à faire.
- Critique Instant Poison : probabilité magique effective saisie à part, plus Malice. Multiplicateur 1,5 par défaut ; le DP ne critique pas dans ce modèle faute de confirmation.
- Estropier : par défaut un jet de réussite commun puis deux jets de critique ; ancien mode indépendant disponible. Poison externe permanent configurable par boss. Toujours une seule activation de Seal Fate au maximum par cast.
- Interface : 11 nouveaux rangs isolés, interrupteur Surin, modèle Estropier, critique poison et poison externe ; compteurs énergie/CP/poison et statistiques. Le formulaire ne rétablit plus silencieusement les objets par défaut après désélection totale d'un champ multiple.

## Sources
- [Shank et rangs](https://talentsforever.com/rogue/abilities/shank), [rangs des talents, 11 décembre](https://playfulls.com/talent-calculator/rogue/talents), [Boot Knife](https://www.wowhead.com/forever/changes/talents/rogue/boot-knife).
- [WoWSims v1.0.39 Shank](https://github.com/wowsims/forever/blob/v1.0.39/sim/rogue/shank.go), [finisher](https://github.com/wowsims/forever/blob/v1.0.39/sim/rogue/rogue.go), [Estropier](https://github.com/wowsims/forever/blob/v1.0.39/sim/rogue/talents_assassination.go), [poisons](https://github.com/wowsims/forever/blob/v1.0.39/sim/rogue/poisons.go).
- EV-0222 (Toxine avant Surin), EV-0223 (poison au cast d'Estropier), EV-0263 (charge Boot Knife sur finisher raté), voir docs/sources.md.

## Hypothèses et limites
- Surin : dégâts OH non normalisés avec pénalité OH appliquée, GCD 1 seconde supposé, priorité provisoire sans gaspillage d'énergie. Pas de gestion de la charge Boot Knife expirante (durée à confirmer). Bonus Toxine et Poisons abominables multiplicatifs, chance additive, ticks de DP calculés avec le buff présent au tick ; à confirmer sur logs.
- Estropier : jet commun inspiré du modèle WoWSims, sans blocage (absent du moteur général). L'ancien mode reste pour test de sensibilité. Pas de validation live de la formule OH ou des remboursements, et pas de vraie simulation d'autres poisons externes (simple booléen permanent).
- Poisons : pas de table magique détaillée ni de critique périodique ; taux de critique de base 0 tant que non saisi. Malice s'ajoute au critique effectif de base ; ne pas le compter deux fois. Vigueur s'ajoute à l'énergie maximale de base. Agressivité et Coup de grâce multiplicatifs (à contrôler).
- Talents isolés, pas encore arbre légal ni recherche des rangs en variantes. Combinaisons impossibles en jeu possibles ; les résultats restent expérimentaux. L'ancien facteur Débiter 1,45 reste dans le profil historique, pas encore lié au rang.
- Pas de nouveaux procs d'équipement, boss, cooldowns majeurs, rotations avancées ni benchmark Windows dans ce lot.

## Tests
`python -m unittest -v` inclut test_v06.py (Surin, charge Boot Knife, Toxine sur le proc de Surin, recharge, Vigueur, Frappes implacables, critique poison, modèles Estropier, énergie et interface). Tests de cohérence du modèle, pas preuve live.
