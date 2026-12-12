"""Écran local de recherche : sélection réelle du catalogue et résultats."""
from copy import deepcopy
from html import escape
from time import perf_counter
import math
from itertools import product
import os

from equipement import (EMPLACEMENTS, objets, autorise, avertissements_objet,
                        consommable, ELIXIRS, NOURRITURES, ENCHANTS_DAGUE)
from optimiseur import generer, optimiser
from profils import ROGUE, BOSS
import web_builder

DEFAUTS = {
    'tete': [16707, 226829], 'cou': [11933], 'epaules': [16708, 226826],
    'cape': [13340], 'torse': [226825], 'poignets': [226830],
    'mains': [226828], 'taille': [226832], 'jambes': [12963], 'pieds': [16711],
    'bague1': [13098], 'bague2': [17713], 'bijou1': [18465], 'bijou2': [0],
    'mh': [12783, 13368, 12590], 'oh': [13368, 18392, 12590],
    'distance': [12651],
}
POISONS = {'id': ('instant', 'deadly'), 'di': ('deadly', 'instant'),
           'ii': ('instant', 'instant'), 'dd': ('deadly', 'deadly')}


def entier(v, cle, d, lo, hi):
    try:
        n = int(v.get(cle, [str(d)])[-1])
    except (ValueError, TypeError):
        raise ValueError('Valeur invalide : '+cle)
    if not lo <= n <= hi:
        raise ValueError('Hors limites : '+cle)
    return n


def nombre(v, cle, d, lo, hi):
    try:
        n = float(v.get(cle, [str(d)])[-1])
    except (ValueError, TypeError):
        raise ValueError('Valeur invalide : '+cle)
    if not math.isfinite(n) or not lo <= n <= hi:
        raise ValueError('Hors limites : '+cle)
    return n


def calcul(v):
    phase = entier(v, 'phase', 1, 1, 2)
    try:
        choix = {k: [int(x) for x in v.get(k, DEFAUTS[k])] for k in EMPLACEMENTS}
        rotations = [int(x) for x in v.get('rotation', ['1','3','5'])]
        poisons = [POISONS[x] for x in v.get('poisons', ['id','di','ii'])]
        talents = [float(x) for x in v.get('oh_talent', ['1.0'])]
    except (ValueError, KeyError):
        raise ValueError('Sélection invalide.')
    if any(x not in (0, 1, 2, 3, 4, 5) for x in rotations) or any(x not in (0.5, 1.0) for x in talents):
        raise ValueError('Rotation ou talent invalide.')
    r, b = deepcopy(ROGUE), deepcopy(BOSS)
    # Base nue : le joueur saisit AP et crit HORS force/agilité ajoutées ici.
    r.update(ap=nombre(v,'base_ap',180,0,5000), haste=1, t0=0, t05=0)
    b.update(duree=entier(v,'duree',180,10,600), armure_effective=nombre(v,'armure',2500,0,50000),
             nature=nombre(v,'nature',100,0,100)/100, toucher_poison=0.83)
    crit = nombre(v,'base_crit',5,0,100)/100
    b['blanc'] = {'rate':0.27,'esquive':0.065,'parade':0,'glancing':0.40,'crit':crit}
    b['jaune'] = dict(b['blanc'], rate=0.08, glancing=0)
    buffs = {k: nombre(v,k,d,0,hi) for k,d,hi in (
        ('force_base',70,500),('agi_base',130,500),('force',0,500),('agilite',0,500),
        ('ap',0,2000),('crit',0,50),('hit',0,50),('haste',0,100),('kings',0,20))}
    config = web_builder.configuration(v)
    notes_config = []
    if config is not None:
        oh, notes_config = web_builder.appliquer_configuration(config,r,b,buffs)
        talents = [oh]
    buffs['zone'] = entier(v,'zone',0,0,999999)
    categories = {'elixir':ELIXIRS,'food':NOURRITURES,'enchant_mh':ENCHANTS_DAGUE,
                  'enchant_oh':ENCHANTS_DAGUE,'frenzy':(0,1),'tea':(0,1)}
    try:
        axes = [tuple(dict.fromkeys(int(x) for x in v.get(k,['0']))) for k in categories]
    except (ValueError,TypeError):
        raise ValueError('Consommable invalide.')
    if any(not a or any(x not in options for x in a) for a,options in zip(axes,categories.values())):
        raise ValueError('Consommable non pris en charge.')
    buffs['variantes'] = [dict(zip(categories, a)) for a in product(*axes)]
    graine = entier(v,'graine',0,0,2147483647)
    builds,total,rejetes = generer(choix,r,b,buffs,rotations,poisons,talents,
                                   entier(v,'limite',400,1,2000),graine,phase,'strict' in v)
    for build in builds:
        build['notes'].extend(notes_config)
    n1 = entier(v,'n1',500,10,20000)
    n2 = entier(v,'n2',5000,10,20000)
    n3 = entier(v,'n3',20000,10,20000)
    if not n1 <= n2 <= n3:
        raise ValueError('Les nombres de combats doivent être croissants.')
    k1 = entier(v,'k1',40,1,100)
    k2 = entier(v,'k2',5,1,20)
    if k2 > k1:
        raise ValueError('Le nombre de finalistes doit être inférieur au nombre de présélectionnés.')
    coeurs = entier(v,'coeurs',min(4,os.cpu_count() or 1),1,4)
    debut=perf_counter()
    res,hist=optimiser(builds,((n1,k1),(n2,k2),(n3,k2)),coeurs,graine)
    return res,hist,total,rejetes,perf_counter()-debut


def champ(v,k,n,d,lo,hi,pas=1):
    return f'<label>{escape(n)}<input type="number" name="{k}" value="{escape(str(v.get(k,[d])[-1]),quote=True)}" min="{lo}" max="{hi}" step="{pas}" required></label>'


def menu(v,k,n,options,defauts,multiple=False):
    selection={str(x) for x in v.get(k,defauts)}
    opts=''.join(f'<option value="{escape(str(id),quote=True)}" {"selected" if str(id) in selection else ""}>{escape(nom)}</option>' for id,nom in options)
    attr=' multiple size="4"' if multiple else ''
    return f'<label>{escape(n)}<select name="{k}"{attr}>{opts}</select></label>'


def resultats_html(r):
    if r is None:
        return ''
    res,hist,total,rejetes,secondes=r
    noms={o['id']:o['name'] for k in EMPLACEMENTS for o in objets(k)}
    h=f'<section class="panel"><h2>Classement expérimental</h2><p>{total} combinaisons théoriques · {rejetes} tirages invalides · {secondes:.2f} s</p>'
    h+='<p>'+ ' → '.join(f'{x["candidats"]} builds × {x["combats"]} combats' for x in hist)+'</p>'
    for i,x in enumerate(res,1):
        a=x['resultat']
        h+=f'<details {"open" if i==1 else ""}><summary>{i}. {a["dps"]:.2f} ± {a["marge_95"]:.2f} DPS | SnD {x["rotation"]} CP | {escape("/".join(x["poisons"]))} | OH {100*x["oh"]:.0f}%</summary>'
        config=x['rogue'].get('character_config')
        if config:
            totaux=[sum(config['talents'].get(t['fieldName'],0) for t in a['talents']) for a in web_builder.arbres()]
            h+='<p>Race : '+escape(web_builder.RACES[config['race']][0])+' · Talents : '+ '/'.join(map(str,totaux))+'</p>'
        h+='<p>Équipement :</p><ul>'+''.join(f'<li>{escape(k)} : {escape(noms.get(id,"Vide"))} ({id})</li>' for k,id in x['ids'].items())+'</ul>'
        h+='<p>DPS par source : '+escape(', '.join(f'{k}: {d:.2f}' for k,d in a['dps_sources'].items()))+'</p>'
        h+=f'<p>AP hors bonus T0 : {x["rogue"]["ap"]:.1f} · Procs set : {a["stats"].get("set_procs",0):.2f} · Énergie set utile : {a["stats"].get("set_energie_utile",0):.2f}</p>'
        actifs=x['buffs']
        conso=[consommable(actifs[k])['name'] for k in ('elixir','food') if actifs.get(k)]
        if actifs.get('frenzy'):
            conso.append('Major Frenzy Potion')
        if actifs.get('tea'):
            conso.append('Thistle Tea')
        h+='<p>Consommables : '+escape(', '.join(conso) or 'Aucun')+'</p>'
        h+=f'<p>Enchantements MH/OH : {actifs.get("enchant_mh",0)} / {actifs.get("enchant_oh",0)} · Potions : {a["stats"].get("frenzy_uses",0):.2f} · Thé : {a["stats"].get("tea_uses",0):.2f} · Énergie thé utile : {a["stats"].get("tea_utile",0):.2f}</p>'
        if x['notes']:
            h+='<p class="error">Effets non calculés / conditions : '+escape('; '.join(x['notes']))+'</p>'
        h+='</details>'
    return h+'</section>'


def page(v=None,r=None,erreur=''):
    v=v or {}
    gear=''
    for k in EMPLACEMENTS:
        options=[] if k in ('mh','oh') else [(0,'Vide')]
        for o in sorted(objets(k),key=lambda x:x['name']):
            if autorise(o,k,2):
                suffix=' [effet à intégrer]' if avertissements_objet(o) else ''
                options.append((o['id'],f'{o["name"]} | ilvl {o["scalingOptions"]["0"]["ilvl"]} | P{o.get("phase","?")}{suffix}'))
        gear+=menu(v,k,k,options,DEFAUTS[k],True)
    base=''.join(champ(v,k,n,d,lo,hi,pas) for k,n,d,lo,hi,pas in (
        ('base_ap','AP nu hors force/agi',180,0,5000,1),('force_base','Force nue',70,0,500,1),
        ('agi_base','Agilité nue',130,0,500,1),('base_crit','Critique nu hors agilité (%)',5,0,100,0.1),
        ('duree','Combat (s)',180,10,600,1),('armure','Armure après debuffs',2500,0,50000,1),
        ('nature','Dégâts Nature conservés (%)',100,0,100,1)))
    raid=''.join(champ(v,k,n,0,0,hi,0.1) for k,n,hi in (
        ('force','Force raid',500),('agilite','Agilité raid',500),('ap','AP raid',2000),
        ('crit','Critique raid (%)',50),('hit','Toucher mêlée raid (%)',50),
        ('haste','Hâte raid (%)',100),('kings','Multiplicateur attributs (%)',20)))
    conso=menu(v,'elixir','Un élixir/flacon (cumul conservateur)',[(0,'Aucun')]+[(id,consommable(id)['name']) for id in ELIXIRS if id],[0],True)
    conso+=menu(v,'food','Nourriture',[(0,'Aucune')]+[(id,consommable(id)['name']) for id in NOURRITURES if id],[0],True)
    conso+=champ(v,'zone','Zone ID (flacons conditionnels)',0,0,999999)
    for k in ('enchant_mh','enchant_oh'):
        conso+=menu(v,k,k,[(0,'Aucun'),(2563,'+15 force'),(2564,'+15 agilité')],[0],True)
    conso+=menu(v,'frenzy','Major Frenzy Potion',[(0,'Non'),(1,'Oui : +80 AP / 30s')],[0],True)
    conso+=menu(v,'tea','Thistle Tea',[(0,'Non'),(1,'Oui : +100 énergie')],[0],True)
    param=menu(v,'phase','Phase maximum',[(1,'Phase 1'),(2,'Phase 1 + 2')],[1])
    param+=menu(v,'rotation','Slice and Dice (CP, 0 = désactivé)',[(i,str(i)) for i in range(6)],[1,3,5],True)
    param+=menu(v,'poisons','Poisons MH / OH',[(k,' / '.join(p)) for k,p in POISONS.items()],['id','di','ii'],True)
    param+=menu(v,'oh_talent','Dual Wield historique (ignoré avec le calculateur de talents)',[(0.5,'0/2 : 50%'),(1.0,'2/2 : 100%')],[1.0],True)
    param+=''.join(champ(v,k,n,d,lo,hi) for k,n,d,lo,hi in (
        ('limite','Maximum de builds explorés',400,1,2000),('n1','Combats étape 1',500,10,20000),
        ('k1','Présélectionnés',40,1,100),('n2','Combats étape 2',5000,10,20000),
        ('k2','Finalistes',5,1,20),('n3','Combats étape 3',20000,10,20000),
        ('coeurs','Processus CPU',min(4,os.cpu_count() or 1),1,4),('graine','Graine',0,0,2147483647)))
    err=f'<p class="error">{escape(erreur)}</p>' if erreur else ''
    checked='checked' if 'strict' in v else ''
    return f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Optimiseur Rogue</title><link rel="stylesheet" href="/style.css"></head><body><main>
<header><div class="eyebrow">WOW FOREVER / RECHERCHE DE BUILDS</div><h1>Rogue <span>Character Builder</span></h1><p>Équipement · Talents · Racials · Optimisation</p><a href="/">Comparaison manuelle historique</a></header>
<aside>Prototype v0.5 : rotation historique inchangée (Sinister Strike / Eviscerate / SnD). Calcul partiel : effets de talents et raciaux non intégrés signalés dans le classement. Les stats nues restent manuelles. Vérifier faction, disponibilité et effets.</aside>
{err}{resultats_html(r)}<form action="/optimiseur" method="post">{web_builder.panneau(v,DEFAUTS,gear)}
<h2 class="section-title">Personnage et rencontre</h2><section class="panel fields">{base}</section>
<h2 class="section-title" id="cb-buffs">Buffs et consommables</h2><section class="panel"><p>Sommes de buffs permanents après vérification des cumuls. Aucun world buff automatique.</p><div class="fields">{raid}{conso}</div></section>
<h2 class="section-title" id="cb-run">Recherche progressive</h2><section class="panel fields">{param}<label><input type="checkbox" name="strict" value="1" {checked}> Refuser les effets d’équipement / sets incomplets</label><button type="submit">Rechercher les meilleurs builds</button></section>
<p class="muted">Calcul local potentiellement long. Progression affichée dans la console Python. Ne pas fermer la console. L'échantillonnage et les éliminations sont heuristiques.</p></form></main></body></html>'''
