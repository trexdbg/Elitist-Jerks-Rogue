"""Configuration de personnage v0.5 : données et validation indépendantes du moteur."""
import json
from html import escape
from pathlib import Path
from equipement import EMPLACEMENTS, objets, autorise, avertissements_objet, lire

ROOT = Path(__file__).resolve().parent
LABELS = dict(tete='Tête', cou='Cou', epaules='Épaules', cape='Dos', torse='Torse',
              poignets='Poignets', mains='Mains', taille='Taille', jambes='Jambes',
              pieds='Pieds', bague1='Anneau 1', bague2='Anneau 2', bijou1='Bijou 1',
              bijou2='Bijou 2', mh='Main droite', oh='Main gauche', distance='Distance')
# Les actifs sont des entrées du futur registre de rotation, jamais des buffs permanents.
# Source : wowforever.one/racials/ (build 1.60.1.71091), Talents Forever CC BY 4.0.
RACES = {
    'human': ('Humain', 'Alliance', [('Ruthless','passif','+1% critique'), ('The Human Spirit','passif','+10% esprit'), ('Perception','actif','Détection de furtivité'), ('Will to Survive','actif','Retire les étourdissements')]),
    'dwarf': ('Nain', 'Alliance', [("Artisan's Precision",'passif','+1% toucher'), ('Big Game Hunter','passif','+5% dégâts contre les bêtes'), ('Stoneform','actif','Défensif, dissipation'), ('Find Treasure','actif','Recherche de trésors')]),
    'night_elf': ('Elfe de la nuit','Alliance', [('Quickness','passif','Esquive et déplacement'), ('Wisp Spirit','passif','Déplacement après la mort'), ("Elune's Light",'actif','+10% critique, 15 s / 180 s'), ('Shadowmeld','actif','Camouflage')]),
    'gnome': ('Gnome','Alliance', [('Expansive Mind','passif','+5% énergie maximale'), ('Engineering Specialization','passif','Fiabilité ingénierie'), ('Eureka!','actif','Coût et dégâts des attaques directes, 8 s / 120 s'), ('Escape Artist','actif','Liberté de mouvement')]),
    'high_order': ('Skyborne — High Order','Alliance', [('Wind Blessed','passif','+2% hâte'), ('Elemental Insight','passif','Bonus contre élémentaires à vérifier'), ('Walk on Air','actif','Chute contrôlée'), ('Read Leyline','actif','Régénération santé/mana')]),
    'orc': ('Orc','Horde', [('Hardiness','passif','Durée des étourdissements'), ('Command','passif','Dégâts des familiers'), ('Blood Fury','actif','+10% AP, 15 s / 120 s'), ('Shatter Curse','actif','Dissipation et défense')]),
    'undead': ('Mort-vivant','Horde', [('Underwater Breathing','passif','Respiration aquatique'), ('Touch of the Grave','proc','Drain de vie, ICD 15 s'), ('Will of the Forsaken','actif','Retire peur/charme/sommeil'), ('Cannibalize','actif','Régénération sur cadavre')]),
    'troll': ('Troll','Horde', [('Regeneration','passif','Régénération santé'), ('Beast Slaying','passif','+5% dégâts contre les bêtes'), ('Berserking','actif','+10% vitesse, 15 s / 180 s'), ('Rapid Regeneration','actif','Régénération canalisée')]),
    'windshaper': ('Skyborne — Windshaper','Horde', [('Wind Blessed','passif','+2% hâte'), ('Elemental Insight','passif','Bonus contre élémentaires à vérifier'), ('Walk on Air','actif','Chute contrôlée'), ('Skysight','actif','Vitesse de déplacement')]),
}
TALENTS_CALCULES = {'malice', 'precision', 'dualWieldSpecialization'}


def arbres():
    return lire('forever/rogue_talents.json')


def talents_valides(rangs):
    """51 points (niveau 60 sans perk Legacy), prérequis et paliers vérifiés serveur."""
    if not isinstance(rangs, dict):
        raise ValueError('Talents : format invalide.')
    index = {t['fieldName']: t for a in arbres() for t in a['talents']}
    if any(k not in index or type(v) is not int or not 0 <= v <= index[k]['maxPoints']
           for k, v in rangs.items()) or sum(rangs.values()) > 51:
        raise ValueError('Talents : rang invalide ou plus de 51 points.')
    for a in arbres():
        for t in a['talents']:
            if not rangs.get(t['fieldName']):
                continue
            row = t['location']['rowIdx']
            if sum(rangs.get(x['fieldName'], 0) for x in a['talents']
                   if x['location']['rowIdx'] < row) < row * 5:
                raise ValueError('Palier verrouillé : ' + t['fancyName'])
            if 'prereqLocation' in t:
                p = next(x for x in a['talents'] if x['location'] == t['prereqLocation'])
                if rangs.get(p['fieldName'], 0) != p['maxPoints']:
                    raise ValueError('Prérequis manquant : ' + p['fancyName'])
    return {k:v for k,v in rangs.items() if v}


def configuration(v):
    """Ancien formulaire/API : aucun changement si le champ builder est absent."""
    if 'builder' not in v:
        return None
    race = v.get('race', [''])[0]
    if race not in RACES:
        raise ValueError('Race invalide.')
    try:
        rangs = talents_valides(json.loads(v.get('talent_ranks', ['{}'])[0]))
        actifs = json.loads(v.get('racial_actions', ['[]'])[0])
    except (TypeError, json.JSONDecodeError):
        raise ValueError('Configuration de talents ou raciaux invalide.')
    autorises = {x[0] for x in RACES[race][2] if x[1] == 'actif'}
    if not isinstance(actifs, list) or any(not isinstance(x,str) or x not in autorises for x in actifs):
        raise ValueError('Compétence raciale incompatible avec la race.')
    return {'race':race, 'talents':rangs, 'racial_actions':list(dict.fromkeys(actifs))}


def appliquer_configuration(config, rogue, boss, buffs):
    """Passifs statiques uniquement. Les actifs/procs restent explicites dans les notes."""
    race, ranks = config['race'], config['talents']
    buffs['crit'] += ranks.get('malice',0) + int(race == 'human')
    buffs['hit'] += ranks.get('precision',0) + int(race == 'dwarf')
    buffs['haste'] += 2 if race in ('high_order','windshaper') else 0
    if race == 'gnome':
        rogue['energie_max'] *= 1.05
    # Le moteur ne distingue pas la précision des poisons pour chaque talent.
    if race == 'dwarf':
        boss['toucher_poison'] = min(1,boss['toucher_poison'] + .01)
    notes = ['Race : '+RACES[race][0]+' ; stats nues à saisir manuellement.',
             'Arbre partiellement simulé : seuls Malice (mêlée), Precision et Dual Wield (modèle v0.4) sont appliqués.']
    if config['racial_actions']:
        notes.append('Racials actifs EN ATTENTE (non simulés) : '+', '.join(config['racial_actions']))
    if race in ('dwarf','troll','undead','high_order','windshaper'):
        notes.append('Bonus conditionnels / proc racial non simulés.')
    noms = [t['fancyName'] for a in arbres() for t in a['talents']
            if ranks.get(t['fieldName']) and t['fieldName'] not in TALENTS_CALCULES]
    if noms:
        notes.append('Talents non simulés : '+', '.join(noms))
    rogue['character_config'] = config
    return .5 + .25 * ranks.get('dualWieldSpecialization',0), notes


# Résumés en français des effets au rang maximum, adaptés de Talents Forever
# https://talentsforever.com/rogue (CC BY 4.0, texte du client, décembre 2026).
DESCRIPTIONS = {
    'improvedGouge':'Prolonge Gouge de 1,5 s.', 'remorselessAttacks':'Après un kill valable, +40% crit sur la prochaine attaque spéciale concernée.',
    'malice':'+5% critique attaques et poisons.', 'ruthlessness':'Les finishers ont 60% de chance de rendre 1 CP.',
    'improvedExposeArmor':'Expose Armor coûte 10 énergie de moins ; rend 2 CP à 5 CP.', 'improvedSliceAndDice':'+45% durée de Slice and Dice.',
    'vigor':'+10 énergie maximale.', 'bloodSplatter':'Rupture +6 s, Garrote +9 s.', 'lethality':'+20% bonus de dégâts critiques des builders concernés.',
    'vilePoisons':'+20% dégâts de poison, résistance à la dissipation.', 'coldBlood':'Le prochain builder/finisher concerné gagne 100% crit.',
    'improvedPoisons':'+10% application, 50% de chance de conserver une charge.', 'relentlessStrikes':'20% de chance par CP de récupérer 25 énergie.',
    'venom':'Shank améliore les dégâts et applications de poison pendant 6 s.', 'improvedKidneyShot':'+10% dégâts sur cible étourdie par Kidney Shot.',
    'sealFate':'Les builders critiques ajoutent 1 CP supplémentaire.', 'mutilate':'Attaque avec les deux armes ; bonus sur cible empoisonnée, 2 CP.',
    'coupDeGrace':'+20% dégâts Eviscerate et Death Mark.', 'efficientStrikes':'Sinister Strike et Hemorrhage coûtent 5 énergie de moins.',
    'lightningReflexes':'+5% esquive.', 'puncturingWounds':'Critique et CP de Backstab ; critique de Mutilate.', 'deflection':'+6% parade.',
    'precision':'+3% toucher.', 'improvedSprint':'Sprint dissipe les effets de déplacement.', 'endurance':'Sprint et Evasion : CD réduit de 60%.',
    'riposte':'Attaque disponible après une parade.', 'composure':'Poised réduit le coût en énergie de 10 supplémentaires.', 'improvedKick':'Kick réduit au silence 2 s.',
    'flawlessExecution':'Eviscerate coûte 15 énergie de moins.', 'weaponExpertise':'Réduit esquive et parade ennemies de 2%.',
    'aggression':'+30% dégâts Sinister Strike et Eviscerate.', 'dualWieldSpecialization':'+100% dégâts de main gauche.',
    'bladeFlurry':'+20% vitesse mêlée et frappe une cible supplémentaire pendant 15 s.', 'hackAndSlash':'Dagues/armes de pugilat : +5% critique ; autres armes : effets différents.',
    'flashOfSteel':'Shank génère 15 énergie de plus et son CD baisse de 2 s.', 'adrenalineRush':'Double la régénération énergie pendant 15 s.',
    'setup':'45% de chance de gagner 1 CP après esquive ou résistance complète.', 'masterOfDeception':'Furtivité améliorée de 3 niveaux.',
    'opportunity':'+20% dégâts Backstab, Garrote, Ambush, Mutilate.', 'dirtyDeeds':'Cheap Shot et Garrote coûtent 20 énergie de moins ; Garrote sans contrainte de dos.',
    'camouflage':'Furtivité : pénalité vitesse et CD réduits.', 'improvedAmbush':'+45% critique Ambush.', 'dirtyTricks':'Sap et Blind coûtent 50% moins d’énergie.',
    'initiative':'Ambush, Garrote, Cheap Shot donnent 1 CP supplémentaire.', 'premeditation':'Ajoute 2 CP à utiliser dans les 20 s.',
    'serratedBlades':'Ignore 9% armure ; +30% dégâts Rupture.', 'elusiveness':'CD Vanish et Blind réduit de 90 s.',
    'ghostlyStrike':'Attaque améliorée avec une dague ; ouvre Ambush/Garrote sans furtivité.', 'quickGetaway':'Une cible Sap supplémentaire et accélération après Sap.',
    'heightenedSenses':'Détection améliorée ; résistance aux attaques à distance et sorts.', 'preparation':'Réinitialise les CD des autres capacités Rogue.',
    'hemorrhage':'Frappe renforcée avec dague ; amplifie Garrote et Rupture.', 'bootKnife':'Shank ajoute 2 CP ; prochain finisher coûte 10 énergie de moins.',
    'deathMark':'Finisher stockant une partie des dégâts, puis les restitue après 6 s.',
}


def panneau(v, defaults, gear):
    catalogue = {}
    for k in EMPLACEMENTS:
        catalogue[k] = []
        for o in objets(k):
            if not autorise(o,k,2):
                continue
            s = o['scalingOptions']['0']
            catalogue[k].append(dict(id=o['id'], name=o['name'], icon=o.get('icon',''),
                quality=o.get('quality',3), ilvl=s['ilvl'], phase=o.get('phase',2),
                stats=s.get('stats',{}), pseudo=o.get('pseudoStats',[]),
                speed=o.get('weaponSpeed'), damage=[s.get('weaponDamageMin'),s.get('weaponDamageMax')],
                dps=s.get('unroundedDps'), set=o.get('setId'), unique=bool(o.get('unique')),
                notes=avertissements_objet(o)))
    # JSON dans un script inerte : empêcher une fermeture de balise injectée.
    data = json.dumps(dict(catalogue=catalogue, labels=LABELS, trees=arbres(), races=RACES,
                            defaults=defaults, descriptions=DESCRIPTIONS), ensure_ascii=False).replace('<','\\u003c')
    race = v.get('race',['human'])[0]
    ranks = escape(v.get('talent_ranks',['{}'])[0],quote=True)
    actions = escape(v.get('racial_actions',['[]'])[0],quote=True)
    options = ''.join(f'<option value="{k}" {"selected" if k==race else ""}>{escape(n)} · {f}</option>'
                      for k,(n,f,_) in RACES.items())
    css = (ROOT/'web'/'builder.css').read_text(encoding='utf-8')
    js = (ROOT/'web'/'builder.js').read_text(encoding='utf-8')
    return f'''<style>{css}</style><section id="character-builder" class="cb">
    <input type="hidden" name="builder" value="1" disabled>
    <input type="hidden" name="talent_ranks" value="{ranks}">
    <input type="hidden" name="racial_actions" value="{actions}">
    <div class="cb-toolbar"><span>PERSONNAGE · NIVEAU 60</span><button type="button" id="cb-save">Enregistrer</button><button type="button" id="cb-load">Charger</button><span id="cb-status" role="status"></span></div>
    <nav class="cb-nav"><a href="#cb-race">Race</a><a href="#cb-gear">Équipement</a><a href="#cb-talents">Talents</a><a href="#cb-buffs">Buffs</a><a href="#cb-run">Simulation</a></nav>
    <section class="panel" id="cb-race"><h2>Race & compétences</h2><label>Race<select name="race">{options}</select></label><div id="cb-racials"></div><p class="muted">Les raciaux actifs sélectionnés seront transmis au futur moteur de rotation, sans modifier le DPS actuel.</p></section>
    <h2 class="section-title" id="cb-gear">Équipement</h2><section class="panel"><div id="cb-gear-view"></div><div id="cb-native" class="fields">{gear}</div></section>
    <h2 class="section-title" id="cb-talents">Talents</h2><section class="panel"><div id="cb-talent-view"></div><noscript>Activer JavaScript pour le calculateur de talents.</noscript></section>
    <dialog id="cb-dialog"><div class="cb-toolbar"><h2 id="cb-dialog-title">Objets</h2><button type="button" id="cb-close">Fermer</button></div><div class="cb-filters"><label>Recherche<input id="cb-search" type="search" placeholder="Nom ou ID"></label><label>Qualité<select id="cb-quality"><option value="">Toutes</option><option value="3">Rare</option><option value="4">Épique</option></select></label><label>Tri<select id="cb-sort"><option value="ilvl">Niveau d’objet</option><option value="name">Nom</option><option value="dps">DPS arme</option><option value="speed">Vitesse arme</option></select></label><label><input id="cb-multi" type="checkbox" checked> Plusieurs candidats</label></div><p id="cb-count"></p><div id="cb-items"></div></dialog>
    <script type="application/json" id="cb-data">{data}</script><script>{js}</script></section>'''
