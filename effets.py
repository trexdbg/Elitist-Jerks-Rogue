"""Effets DPS documentés ; paramètres séparés du moteur.
Les interactions (hit/crit, CD partagé, refresh) restent des hypothèses.
"""
from functools import lru_cache

# ID -> effet, source et niveau de confiance sur les valeurs.
EFFETS = {
 12590: dict(nom='Felstriker',type='felstriker',ppm=.5,duree=3,main_seule=True,source='EV-0136; ForeverDB 12590'),
 11815: dict(nom='Hand of Justice',type='extra',chance=.01,icd=2,source='Wowhead 15600; ICD catalogue'),
 22321: dict(nom='Heart of Wyrmthalak',type='damage',ppm=1.95,minimum=112,maximum=168,ecole='fire',source='EV-0133; Wowhead 22321'),
 19289: dict(nom='Maelstrom',type='damage',ppm=1,minimum=200,maximum=300,ecole='nature',source='EV-0283; ForeverDB 19289'),
 13965: dict(nom="Blackhand's Breadth",type='crit',valeur=.05,duree=20,cd=300,partage=20,source='ForeverDB 13965; DB v1.0.39'),
 19954: dict(nom='Renataki',type='energy',valeur=60,cd=180,partage=10,source='EndgameTools 19954; DB v1.0.39'),
 22954: dict(nom='Kiss of the Spider',type='haste',valeur=.20,duree=15,cd=120,partage=15,source='Wowhead 22954; DB v1.0.39'),
}
def effets_objet(o, emplacement):
    """Les buffs à activation avec stats AP/agi du catalogue sont importés sans estimation."""
    id=o['id']
    if id in EFFETS:
        e=dict(EFFETS[id],id=id)
        if e.get('main_seule'):
            if emplacement not in ('mh','oh'): return []
            e['main']=int(emplacement=='oh')
        return [e]
    effets=o.get('itemEffects',[])
    if len(effets)!=1: return []
    e=effets[0]
    use=e.get('onUse',{})
    stats=e.get('scalingOptions',{}).get('0',{}).get('stats',{})
    if not use or not e.get('effectDurationMs') or not stats: return []
    if not set(stats)<= {'0','1','14','15'} or not any(stats.get(k,0) for k in ('0','1','14')): return []
    return [dict(id=id,nom=o['name'],type='stats',force=stats.get('0',0),agi=stats.get('1',0),
      valeur=stats.get('14',0),duree=e['effectDurationMs']/1000,
      cd=use['cooldownMs']/1000,partage=max(0,use.get('categoryCooldownMs',0))/1000,
      source='WoWSims DB v1.0.39 (activation statique)')]

def effet_croise(main,ppm=1):
    return dict(id=20034,nom='Crusader '+('OH' if main else 'MH'),type='stats',
                force=100,agi=0,valeur=0,ppm=ppm,duree=15,main=main,
                source='ForeverDB 16252; taux provisoire configurable')
