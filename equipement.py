"""Catalogue Forever et conversion des statistiques, sans dépendance."""
import json
from effets import effets_objet, effet_croise
from collections import Counter
from copy import deepcopy
from functools import lru_cache
from pathlib import Path

RACINE = Path(__file__).resolve().parent
EMPLACEMENTS = {
    'tete': 'tete', 'cou': 'cou', 'epaules': 'epaules', 'cape': 'cape',
    'torse': 'torse', 'poignets': 'poignets', 'mains': 'mains', 'taille': 'taille',
    'jambes': 'jambes', 'pieds': 'pieds', 'bague1': 'bagues', 'bague2': 'bagues',
    'bijou1': 'bijoux', 'bijou2': 'bijoux', 'mh': 'dagues', 'oh': 'dagues',
    'distance': 'distance',
}
# Un seul choix par catégorie dans cette version (cumul conservateur).
ELIXIRS = (0, 13452, 12451, 12460, 12820, 274273, 274274, 274275, 274276)
NOURRITURES = (0, 250072)
ENCHANTS_DAGUE = (0, 2563, 2564, 1900)


@lru_cache(maxsize=None)
def lire(chemin):
    return json.loads((RACINE / 'data' / chemin).read_text(encoding='utf-8'))


def objets(emplacement):
    return lire('equipement/' + EMPLACEMENTS[emplacement] + '.json')


def consommable(id):
    return next(x for x in lire('forever/consumables.json') if x['id'] == id)


def enchantement(id):
    return next(x for x in lire('forever/enchants.json')
                if x['effectId'] == id and x['name'].startswith('Enchant Weapon -'))


def avertissements_objet(o):
    v = o['scalingOptions']['0']
    messages = []
    for cle in ('itemEffects', 'procRate', 'weaponSkills', 'randomSuffixOptions',
                'randomSuffixGroup', 'creatureFamilies', 'socketColors'):
        if o.get(cle):
            if cle in ('itemEffects','procRate') and effets_objet(o,'mh'):
                continue
            messages.append(cle)
    for cle in ('areaStats', 'zoneStats', 'mobTypeStats'):
        if v.get(cle):
            messages.append(cle)
    if v.get('stats', {}).get('37'):
        messages.append('dégâts physiques plats')
    if any(n for i, n in enumerate(o.get('pseudoStats', []))
           if i not in (12, 13, 14, 15, 20, 24, 25, 27)):
        messages.append('pseudo-stats non intégrées')
    return messages


def autorise(o, emplacement, phase=1):
    return (o.get('phase', 99) <= phase and
            (emplacement != 'mh' or o.get('handType') in (1, 2)) and
            (emplacement != 'oh' or o.get('handType') in (2, 3)))


def selectionner(ids, phase=1):
    """IDs par emplacement ; 0 = vide sauf les deux dagues."""
    choisis = {}
    uniques, categories = set(), set()
    for emplacement in EMPLACEMENTS:
        id = ids.get(emplacement, 0)
        if not id:
            if emplacement in ('mh', 'oh'):
                raise ValueError('Deux dagues obligatoires.')
            continue
        o = next((x for x in objets(emplacement) if x['id'] == id), None)
        if o is None or not autorise(o, emplacement, phase):
            raise ValueError(f'Objet {id} interdit à {emplacement} pour cette phase.')
        if o.get('unique') and id in uniques:
            raise ValueError(f'Objet unique en double : {o["name"]}')
        uniques.add(id)
        categorie = o.get('uniqueCategory')
        if categorie:
            cle = json.dumps(categorie, sort_keys=True)
            if cle in categories:
                raise ValueError('Catégorie unique en double.')
            categories.add(cle)
        choisis[emplacement] = o
    return choisis


def ajouter_stats(total, valeurs):
    if isinstance(valeurs, list):
        valeurs = dict(enumerate(valeurs))
    for k, v in valeurs.items():
        total[int(k)] += v


def appliquer(ids, rogue, boss, buffs=None, phase=1, strict=False):
    """Les profils d'entrée excluent TOUT le stuff et les buffs ajoutés ici."""
    r, b = deepcopy(rogue), deepcopy(boss)
    buffs = buffs or {}
    r['frenzy'] = bool(buffs.get('frenzy', 0))
    r['tea'] = bool(buffs.get('tea', 0))
    choisis = selectionner(ids, phase)
    stats, pseudo, sets = Counter(), Counter(), Counter()
    avertissements = []
    r['effets'] = []
    for emplacement, o in choisis.items():
        v = o['scalingOptions']['0']
        ajouter_stats(stats, v.get('stats', {}))
        ajouter_stats(pseudo, o.get('pseudoStats', []))
        if o.get('setId'):
            sets[o['setId']] += 1
        r['effets'].extend(effets_objet(o,emplacement))
        alertes = avertissements_objet(o)
        if alertes:
            avertissements.append(o['name'] + ' : ' + ', '.join(alertes))
        if emplacement in ('mh', 'oh'):
            r['armes'][int(emplacement == 'oh')].update(
                min=v['weaponDamageMin'], max=v['weaponDamageMax'],
                vitesse=o['weaponSpeed'], normalisation=1.7)
    r['t0'], r['t05'] = sets[184], sets[1676]
    r['sets'] = dict(sets)
    if buffs.get('raid_windfury'):
        r['effets'].append(dict(id=10614,nom='Windfury Totem',type='extra',chance=buffs.get('wf_chance',20)/100,icd=buffs.get('wf_icd',.1),bonus_ap=buffs.get('wf_ap',315),windfury=True))
    if sets[143]>=2:
        pseudo[12]+=2
    if sets[142]>=2:
        r['effets'].append(dict(id=142,nom='Stormshroud 2p',type='damage',chance=.10,minimum=15,maximum=25,ecole='nature'))
    if sets[142]>=3:
        r['effets'].append(dict(id=142,nom='Stormshroud 3p',type='energy',chance=.03,valeur=18))
    if sets[142]>=4:
        stats[14]+=14

    for id, n in sets.items():
        if id in (142,143): continue
        if (id == 184 and n >= 3) or (id == 1676 and n >= 2) or (id not in (184, 1676) and n >= 2):
            avertissements.append(f'Set {id} ({n} pièces) : seuls T0 3/5p et T0.5 4p sont calculés.')
    # Buffs nommés : valeurs de travail configurables via les suppléments manuels.
    stats[0] += 53*bool(buffs.get('raid_strength')) + 16*bool(buffs.get('raid_mark'))
    stats[1] += 89*bool(buffs.get('raid_grace')) + 16*bool(buffs.get('raid_mark'))
    stats[14] += 139*bool(buffs.get('raid_shout')) + 133*bool(buffs.get('raid_might'))
    pseudo[14] += 3*bool(buffs.get('raid_leader'))
    for i, cle in enumerate(('stone_mh','stone_oh')):
        if buffs.get(cle,0):
            r['armes'][i]['min'] += 8
            r['armes'][i]['max'] += 8
    # Valeurs permanentes saisies par le joueur : pas de présomption de cumul.
    stats[0] += buffs.get('force', 0)
    stats[1] += buffs.get('agilite', 0)
    stats[14] += buffs.get('ap', 0)
    pseudo[14] += buffs.get('crit', 0)
    pseudo[12] += buffs.get('hit', 0)
    pseudo[20] += buffs.get('haste', 0)
    for cle, options in (('elixir', ELIXIRS), ('food', NOURRITURES)):
        id = buffs.get(cle, 0)
        if id not in options:
            raise ValueError('Consommable non pris en charge.')
        if id:
            c = consommable(id)
            ajouter_stats(stats, c.get('stats', []))
            ajouter_stats(pseudo, c.get('pseudoStats', []))
            for zone in c.get('zoneStats', []):
                if buffs.get('zone', 0) in zone['zoneIds']:
                    ajouter_stats(stats, zone['stats'])
                else:
                    avertissements.append(c['name'] + ' : bonus DPS inactif dans cette zone.')
    for cle in ('enchant_mh', 'enchant_oh'):
        id = buffs.get(cle, 0)
        if id not in ENCHANTS_DAGUE:
            raise ValueError('Enchantement non pris en charge.')
        if id == 1900:
            r['effets'].append(effet_croise(int(cle=='enchant_oh'),buffs.get('crusader_ppm',1)))
        elif id:
            ajouter_stats(stats, enchantement(id)['stats'])
    # Conversions communautaires v1.0.39 : rating par 1 point de %.
    multiplicateur = 1 + max(buffs.get('kings', 0),10*bool(buffs.get('raid_kings')))/100
    r['multiplicateur_attributs'] = multiplicateur
    force = (stats[0] + buffs.get('force_base', 0))*multiplicateur
    agi = (stats[1] + buffs.get('agi_base', 0))*multiplicateur
    r['ap'] += force + agi + stats[14]
    r['stats_equipement'] = {'force':force,'agi':agi,'ap':r['ap'],'hit_rating':stats[17], 'crit_rating':stats[18], 'haste_rating':stats[19], 'arpen':stats[20], 'expertise_rating':stats[21]}
    crit = (agi*0.0345 + stats[18]/14 + pseudo[14])/100
    hit = (stats[17]/10 + pseudo[12])/100
    expertise = (stats[21]/10 + pseudo[27])/100
    r['haste'] *= 1 + (stats[19]/10 + pseudo[20])/100
    b['armure_effective'] = max(0, b['armure_effective'] - stats[20])
    for table in (b['blanc'], b['jaune']):
        table['crit'] = min(1, table.get('crit', 0) + crit)
        table['rate'] = max(0, table.get('rate', 0) - hit)
        for k in ('esquive', 'parade'):
            table[k] = max(0, table.get(k, 0) - expertise)
    b['toucher_poison'] = min(1, b['toucher_poison']+(stats[17]/10+pseudo[13])/100)
    if strict and avertissements:
        raise ValueError('Effets non intégrés : ' + '; '.join(avertissements))
    return r, b, avertissements
