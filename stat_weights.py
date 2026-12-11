"""Sensibilité locale du DPS, mêmes graines, différences appariées.
Les unités sont les points de stats/rating Forever, pas des %.
"""
from copy import deepcopy
from math import sqrt
from statistics import mean, stdev
from moteur import simuler

STATS = ('AP','Force','Agilite','Hit rating','Crit rating','Haste rating','Expertise rating','Armor penetration')

def modifier(r,b,nom,n):
    r,b=deepcopy(r),deepcopy(b)
    mult=r.get('multiplicateur_attributs',1)
    if nom=='AP': r['ap']+=n
    elif nom=='Force': r['ap']+=n*mult
    elif nom=='Agilite':
        r['ap']+=n*mult
        for table in (b['blanc'],b['jaune']): table['crit']=min(1,table.get('crit',0)+n*mult*.000345)
    elif nom=='Hit rating':
        for table in (b['blanc'],b['jaune']): table['rate']=max(0,table.get('rate',0)-n/1000)
        b['toucher_poison']=min(1,b['toucher_poison']+n/1000)
    elif nom=='Crit rating':
        for table in (b['blanc'],b['jaune']): table['crit']=min(1,table.get('crit',0)+n/1400)
    elif nom=='Haste rating': r['haste']+=n/1000
    elif nom=='Expertise rating':
        for table in (b['blanc'],b['jaune']):
            for k in ('esquive','parade'): table[k]=max(0,table.get(k,0)-n/1000)
    elif nom=='Armor penetration': b['armure_effective']=max(0,b['armure_effective']-n)
    else: raise ValueError('Statistique inconnue.')
    return r,b

def poids(r,b,iterations=500,graine=1000000,pas=20,progress=None):
    if iterations<2 or pas<=0: raise ValueError('Itérations et pas invalides.')
    if progress: progress(4,0,9,iterations)
    base=[simuler(r,b,graine+i)['dps'] for i in range(iterations)]
    if progress: progress(4,1,9,iterations)
    lignes=[]
    for nom in STATS:
        rr,bb=modifier(r,b,nom,pas)
        deltas=[(simuler(rr,bb,graine+i)['dps']-d)/pas for i,d in enumerate(base)]
        lignes.append(dict(stat=nom,dps=mean(deltas),marge=1.96*stdev(deltas)/sqrt(iterations)))
        if progress: progress(4,len(lignes)+1,9,iterations)
    ap=lignes[0]['dps']
    for l in lignes:
        l['ep']=l['dps']/ap if ap>lignes[0]['marge'] and ap>0 else None
    return lignes
