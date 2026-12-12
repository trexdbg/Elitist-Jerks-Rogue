"""Catalogue Forever et conversion des statistiques, sans dépendance."""
import json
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
ENCHANTS_DAGUE = (0, 2563, 2564, 1900, 803, 1898)
# Slots avec enchantements statiques DPS identifiés dans le catalogue.
TYPES_ENCHANT = {'tete':1,'cou':2,'epaules':3,'cape':4,'torse':5,'poignets':6,'mains':7,'jambes':9,'pieds':10,'bague1':11,'bague2':11}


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


@lru_cache(maxsize=None)
def enchants_slot(slot,phase=2):
    return {x['effectId']:x for x in lire('forever/enchants.json') if x.get('type')==TYPES_ENCHANT[slot] and x.get('phase',99)<=phase and not x.get('enchantEffects') and any(v for i,v in enumerate(x.get('stats',[])) if i in (0,1,14,17,18,19,20,21))}


def ap_activable(o):
    """Bonus AP simple uniquement : pas de proc ou de cumul inventé."""
    effets=o.get('itemEffects',[])
    if len(effets)!=1 or not effets[0].get('onUse'): return None
    e=effets[0]; st=e.get('scalingOptions',{}).get('0',{}).get('stats',{})
    if not st.get('14') or set(st)-{'14','15'} or not e.get('effectDurationMs'): return None
    u=e['onUse']
    if not u.get('cooldownMs'): return None
    return {'nom':o['name'],'ap':st['14'],'duree':e['effectDurationMs']/1000,'cd':u['cooldownMs']/1000,'partage':max(0,u.get('categoryCooldownMs',0))/1000}


def avertissements_objet(o):
    v = o['scalingOptions']['0']
    messages = []
    for cle in ('itemEffects', 'procRate', 'weaponSkills', 'randomSuffixOptions',
                'randomSuffixGroup', 'creatureFamilies', 'socketColors'):
        if o.get(cle) and not ((o['id'] in (12590,11815) or ap_activable(o)) and cle in ('itemEffects','procRate')):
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
    for emplacement, o in choisis.items():
        v = o['scalingOptions']['0']
        ajouter_stats(stats, v.get('stats', {}))
        ajouter_stats(pseudo, o.get('pseudoStats', []))
        if o.get('setId'):
            sets[o['setId']] += 1
        alertes = avertissements_objet(o)
        if alertes:
            avertissements.append(o['name'] + ' : ' + ', '.join(alertes))
        if emplacement in ('mh', 'oh'):
            r['armes'][int(emplacement == 'oh')].update(
                min=v['weaponDamageMin'], max=v['weaponDamageMax'],
                vitesse=o['weaponSpeed'], normalisation=1.7)
    r['t0'], r['t05'] = sets[184], sets[1676]
    r['stormshroud'] = sets[142]
    r['felstriker'] = [choisis[k]['id']==12590 for k in ('mh','oh')]
    r['hoj'] = any(o['id']==11815 for o in choisis.values())
    r['sets'] = dict(sets)
    r['ap_activables'] = [x for o in choisis.values() if (x:=ap_activable(o))]
    for id, n in sets.items():
        if (id == 184 and n >= 3) or (id == 1676 and n >= 2) or (id not in (184, 1676) and n >= 2):
            avertissements.append(f'Set {id} ({n} pièces) : seuls T0 3/5p, T0.5 4p et Stormshroud 3p sont calculés.')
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
    r['enchants_arme'] = [buffs.get('enchant_mh',0),buffs.get('enchant_oh',0)]
    r['kings_mult'] = 1+buffs.get('kings',0)/100
    for slot in TYPES_ENCHANT:
        id = buffs.get('enchant_'+slot,0)
        if id:
            if slot not in choisis or id not in enchants_slot(slot,phase):
                raise ValueError('Enchantement invalide : '+slot)
            ajouter_stats(stats,enchants_slot(slot,phase)[id]['stats'])
    for cle in ('enchant_mh', 'enchant_oh'):
        id = buffs.get(cle, 0)
        if id not in ENCHANTS_DAGUE:
            raise ValueError('Enchantement non pris en charge.')
        if id in (2563,2564):
            ajouter_stats(stats, enchantement(id)['stats'])
    # Conversions communautaires v1.0.39 : rating par 1 point de %.
    multiplicateur = 1 + buffs.get('kings', 0)/100
    force = (stats[0] + buffs.get('force_base', 0))*multiplicateur
    agi = (stats[1] + buffs.get('agi_base', 0))*multiplicateur
    r['ap'] += force + agi + stats[14]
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
