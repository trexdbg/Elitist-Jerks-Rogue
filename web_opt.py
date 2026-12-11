"""Écran local de recherche : sélection réelle du catalogue et résultats."""
from copy import deepcopy
from html import escape
from time import perf_counter
import math
from itertools import product
import os
import json
from effets import effets_objet
from stat_weights import poids
from talents import ARBRES, PRESETS, INDEX, valider

from equipement import (EMPLACEMENTS, objets, autorise, avertissements_objet,
                        consommable, ELIXIRS, NOURRITURES, ENCHANTS_DAGUE)
from optimiseur import generer, optimiser
from profils import ROGUE, BOSS

DEFAUTS = {
    'tete': [16707, 226829], 'cou': [11933], 'epaules': [16708, 226826],
    'cape': [13340], 'torse': [226825], 'poignets': [226830],
    'mains': [226828], 'taille': [226832], 'jambes': [12963], 'pieds': [16711],
    'bague1': [13098], 'bague2': [17713], 'bijou1': [18465], 'bijou2': [0],
    'mh': [12783, 13368, 12590], 'oh': [13368, 18392, 12590],
    'distance': [12651],
}
POISONS = {'id': ('instant', 'deadly'), 'di': ('deadly', 'instant'),
           'ii': ('instant', 'instant'), 'dd': ('deadly', 'deadly'), 'in': ('instant','aucun'), 'ni': ('aucun','instant'), 'dn': ('deadly','aucun'), 'nd': ('aucun','deadly'), 'nn': ('aucun','aucun')}
RAID = {'raid_strength':'Strength of Earth (+53 force)', 'raid_grace':'Grace of Air (+89 agilité)', 'raid_mark':'Mark of the Wild (+16 force et agilité)', 'raid_shout':'Battle Shout (+139 AP)', 'raid_might':'Blessing of Might (+133 AP)', 'raid_leader':'Leader of the Pack (+3% crit)', 'raid_kings':'Blessing of Kings (+10% attributs)','raid_windfury':'Windfury Totem (expérimental)'}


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


def calcul(v, progress=None):
    phase = entier(v, 'phase', 1, 1, 2)
    try:
        choix = {k: [int(x) for x in v.get(k, DEFAUTS[k])] for k in EMPLACEMENTS}
        rotations = [int(x) for x in v.get('rotation', ['1','3','5'])]
        poisons = [POISONS[x] for x in v.get('poisons', ['id','di','ii'])]
        talents = [1.0]
        specs = list(dict.fromkeys(v.get('specs',['combat','assassination','subtlety'])))
        builds_talents = []
        for spec in specs:
            if spec == 'custom':
                rangs = {n:int(v.get('talent_'+n,['0'])[-1]) for n in INDEX}
            else:
                rangs = PRESETS[spec]
            valider(rangs)
            builds_talents.append((spec,rangs))
        styles = list(dict.fromkeys(v.get('builder',['auto'])))
        finishers = [int(x) for x in v.get('finisher',['5'])]
        refreshs = [int(x) for x in v.get('refresh',['0','2'])]
        bleeds = [int(x) for x in v.get('bleeds',['0','1'])]
        if (not builds_talents or any(x not in ('auto','backstab','mutilate','hemorrhage','sinister') for x in styles)
            or any(x not in (3,4,5) for x in finishers) or any(x not in (0,2,4) for x in refreshs)
            or any(x not in (0,1) for x in bleeds)):
            raise ValueError('Priorité invalide.')
        politiques = list(product(styles,finishers,refreshs,map(bool,bleeds)))
    except KeyError:
        raise ValueError('Sélection inconnue.')
    if any(x not in (0, 1, 2, 3, 4, 5) for x in rotations) or any(x not in (0.5, 1.0) for x in talents):
        raise ValueError('Rotation ou talent invalide.')
    r, b = deepcopy(ROGUE), deepcopy(BOSS)
    # Base nue : le joueur saisit AP et crit HORS force/agilité ajoutées ici.
    r.update(ap=nombre(v,'base_ap',180,0,5000), haste=1, t0=0, t05=0)
    b.update(duree=entier(v,'duree',180,10,600), armure_effective=nombre(v,'armure',2500,0,50000),
             nature=nombre(v,'nature',100,0,100)/100, toucher_poison=0.83)
    b['dos'] = 'front' not in v
    b['famille'] = v.get('famille',['autre'])[-1]
    if b['famille'] not in ('autre','orc','dwarf'): raise ValueError('Famille de cible inconnue.')
    b['fire'] = nombre(v,'fire',100,0,100)/100
    b['cibles'] = entier(v,'cibles',1,1,2)
    b['armure_secondaire'] = nombre(v,'armure_secondaire',2500,0,50000)
    b['cycle'] = entier(v,'cycle',30,1,600)
    b['pause'] = entier(v,'pause',0,0,599)
    if b['pause'] >= b['cycle']: raise ValueError('La pause doit être inférieure au cycle.')
    b['toucher_poison'] = nombre(v,'spell_hit_base',83,0,100)/100
    b['poison_externe'] = 'poison_externe' in v and b['nature'] > 0
    crit = nombre(v,'base_crit',5,0,100)/100
    b['blanc'] = {'rate':0.27,'esquive':0.065,'parade':0 if b['dos'] else .14,'glancing':0.40,'crit':crit}
    b['jaune'] = dict(b['blanc'], rate=0.08, glancing=0)
    buffs = {k: nombre(v,k,d,0,hi) for k,d,hi in (
        ('force_base',70,500),('agi_base',130,500),('force',0,500),('agilite',0,500),
        ('ap',0,2000),('crit',0,50),('hit',0,50),('haste',0,100),('kings',0,20))}
    buffs.update({k: entier(v,k,0,0,1) for k in RAID})
    buffs['zone'] = entier(v,'zone',0,0,999999)
    buffs['crusader_ppm'] = nombre(v,'crusader_ppm',1,0,5)
    buffs['wf_ap'] = nombre(v,'wf_ap',315,0,2000)
    buffs['wf_chance'] = nombre(v,'wf_chance',20,0,100)
    buffs['wf_icd'] = nombre(v,'wf_icd',.1,0,10)
    r['set_mode'] = v.get('set_mode',['ppm'])[-1]
    if r['set_mode'] not in ('ppm','fixe'):
        raise ValueError('Modèle de proc inconnu.')
    r['set_ppm'] = nombre(v,'set_ppm',.8,0,10)
    r['set_chance'] = nombre(v,'set_chance',2,0,100)/100
    categories = {'elixir':ELIXIRS,'food':NOURRITURES,'enchant_mh':ENCHANTS_DAGUE,
                  'enchant_oh':ENCHANTS_DAGUE,'frenzy':(0,1),'tea':(0,1),'stone_mh':(0,1),'stone_oh':(0,1)}
    try:
        axes = [tuple(dict.fromkeys(int(x) for x in v.get(k,['0']))) for k in categories]
    except (ValueError,TypeError):
        raise ValueError('Consommable invalide.')
    if any(not a or any(x not in options for x in a) for a,options in zip(axes,categories.values())):
        raise ValueError('Consommable non pris en charge.')
    buffs['variantes'] = [dict(zip(categories, a)) for a in product(*axes)]
    graine = entier(v,'graine',0,0,2147483647)
    builds,total,rejetes = generer(choix,r,b,buffs,rotations,poisons,talents,
                                   entier(v,'limite',120,1,2000),graine,phase,'strict' in v,
                                   builds_talents=builds_talents,politiques=politiques)
    n1 = entier(v,'n1',100,10,20000)
    n2 = entier(v,'n2',500,10,20000)
    n3 = entier(v,'n3',2000,10,20000)
    if not n1 <= n2 <= n3:
        raise ValueError('Les nombres de combats doivent être croissants.')
    k1 = entier(v,'k1',24,1,100)
    k2 = entier(v,'k2',5,1,20)
    if k2 > k1:
        raise ValueError('Le nombre de finalistes doit être inférieur au nombre de présélectionnés.')
    coeurs = entier(v,'coeurs',min(4,os.cpu_count() or 1),1,4)
    debut=perf_counter()
    res,hist=optimiser(builds,((n1,k1),(n2,k2),(n3,k2)),coeurs,graine,progress)
    if 'ep' in v:
        res[0]['ep'] = poids(res[0]['rogue'],res[0]['boss'],entier(v,'ep_n',500,50,5000),
                              graine+n1+n2+n3,entier(v,'ep_pas',20,5,100),progress)
    return res,hist,total,rejetes,perf_counter()-debut


def champ(v,k,n,d,lo,hi,pas=1):
    return f'<label>{escape(n)}<input type="number" name="{k}" value="{escape(str(v.get(k,[d])[-1]),quote=True)}" min="{lo}" max="{hi}" step="{pas}" required></label>'


def menu(v,k,n,options,defauts,multiple=False):
    selection={str(x) for x in v.get(k,defauts)}
    opts=''.join(f'<option value="{escape(str(id),quote=True)}" {"selected" if str(id) in selection else ""}>{escape(nom)}</option>' for id,nom in options)
    attr=' multiple size="6" required' if multiple else ''
    return f'<label>{escape(n)}<select name="{k}"{attr}>{opts}</select></label>'


def resultats_html(r):
    if r is None:
        return ''
    res,hist,total,rejetes,secondes=r
    noms={o['id']:o['name'] for k in EMPLACEMENTS for o in objets(k)}
    h=f'<section class="panel"><h2>Classement expérimental</h2><p>{total} combinaisons théoriques · {rejetes} tirages invalides · {secondes:.2f} s</p>'
    h+='<p>'+ ' → '.join(f'{x["candidats"]} builds × {x["combats"]} combats' for x in hist)+'</p>'
    h+='<div class="table-wrap"><table id="ranking"><thead><tr><th>Rang</th><th>Spécialisation</th><th>Rotation</th><th>DPS moyen</th><th>IC95 ±</th><th>Écart au premier</th><th>Combats</th></tr></thead><tbody>'
    top=res[0]['resultat']['dps']
    for i,x in enumerate(res,1):
        a=x['resultat']
        delta=(a['dps']/top-1)*100 if top else 0
        h+=f'<tr><td>{i}</td><td>{escape(x["talent_nom"])}</td><td>{escape(x["style"])}</td><td>{a["dps"]:.2f}</td><td>{a["marge_95"]:.2f}</td><td>{delta:+.2f}%</td><td>{a["iterations"]}</td></tr>'
    h+='</tbody></table></div><button type="button" class="secondary" id="export-ranking">Exporter le classement CSV</button><p class="muted">IC95 : précision du DPS moyen, non validation des mécaniques. Les écarts faibles peuvent être du bruit.</p>'
    for i,x in enumerate(res,1):
        a=x['resultat']
        h+=f'<details {"open" if i==1 else ""}><summary>{i}. {a["dps"]:.2f} ± {a["marge_95"]:.2f} DPS | SnD {x["rotation"]} CP | {escape("/".join(x["poisons"]))} | {escape(x.get("talent_nom",""))} / {escape(x.get("style",""))}</summary>'
        h+=f'<p>Finisher à {x["finisher_cp"]} CP · Refresh SnD à {x["refresh"]} s · Rupture : {x["rupture"]} · OH {100*x["oh"]:.0f}%</p>'
        h+='<p>Talents : '+escape(', '.join(f'{k} {v}' for k,v in x['rogue'].get('talents',{}).items() if v))+'</p>'
        h+='<p>Équipement :</p><ul>'+''.join(f'<li>{escape(k)} : {escape(noms.get(id,"Vide"))} ({id})</li>' for k,id in x['ids'].items())+'</ul>'
        h+='<h3>Dégâts par source</h3><div class="damage-chart">'
        for nom,d in sorted(a['dps_sources'].items(),key=lambda z:-z[1]):
            pct=100*d/max(a['dps'],1)
            h+=f'<div><span>{escape(nom)}</span><strong>{d:.1f} DPS · {pct:.1f}%</strong><div class="damage-track"><div style="width:{pct:.2f}%"></div></div></div>'
        h+='</div>'
        h+=f'<p>Débiter : {100*a["stats"].get("snd_secondes",0)/x["boss"]["duree"]:.1f}% du combat · Écart type : {a["ecart_type"]:.2f} DPS · Min/max : {a["dps_min"]:.1f}/{a["dps_max"]:.1f}</p>'
        h+=f'<p>AP hors bonus T0 : {x["rogue"]["ap"]:.1f} · Procs set : {a["stats"].get("set_procs",0):.2f} · Énergie set utile : {a["stats"].get("set_energie_utile",0):.2f}</p>'
        actifs=x['buffs']
        conso=[consommable(actifs[k])['name'] for k in ('elixir','food') if actifs.get(k)]
        if actifs.get('frenzy'):
            conso.append('Major Frenzy Potion')
        if actifs.get('tea'):
            conso.append('Thistle Tea')
        conso += [n for k,n in RAID.items() if actifs.get(k)]
        conso += [n for k,n in [('stone_mh','Pierre MH'),('stone_oh','Pierre OH')] if actifs.get(k)]
        h+='<p>Consommables et raid : '+escape(', '.join(conso) or 'Aucun')+'</p>'
        h+=f'<p>Enchantements MH/OH : {actifs.get("enchant_mh",0)} / {actifs.get("enchant_oh",0)} · Potions : {a["stats"].get("frenzy_uses",0):.2f} · Thé : {a["stats"].get("tea_uses",0):.2f} · Énergie thé utile : {a["stats"].get("tea_utile",0):.2f}</p>'
        secondaire=a['dps_sources'].get('Blade Flurry (cible secondaire)',0)
        h+=f'<p>DPS cible principale : {a["dps"]-secondaire:.2f} · DPS secondaire : {secondaire:.2f}</p>'
        gearstats=x['rogue'].get('stats_equipement',{})
        h+='<p>Stats équipement : '+escape(' · '.join(f'{k}: {d:.1f}' for k,d in gearstats.items()))+'</p>'
        h+='<p>Sets équipés : '+escape(' · '.join(f'{k}: {d}p' for k,d in x['rogue'].get('sets',{}).items()) or 'Aucun')+'</p>'
        h+='<h3>Procs et activations</h3><table><thead><tr><th>Effet</th><th>Nombre moyen</th><th>Uptime</th><th>Énergie utile</th></tr></thead><tbody>'
        for nom in sorted({e['nom'] for e in x['rogue'].get('effets',[])}):
            n=a['stats'].get(nom+'_procs',0)
            up=100*a['stats'].get(nom+'_secondes',0)/x['boss']['duree']
            energie=a['stats'].get(nom+'_utile',0)
            h+=f'<tr><td>{escape(nom)}</td><td>{n:.2f}</td><td>{up:.1f}%</td><td>{energie:.1f}</td></tr>'
        h+='</tbody></table>'
        if x.get('ep'):
            h+='<h3>Poids des statistiques du meilleur build</h3><p class="muted">Dérivées locales, par point de rating/statistique ; AP = 1 EP lorsque le dénominateur est suffisamment précis.</p><table><thead><tr><th>Stat</th><th>DPS/point</th><th>IC95 ±</th><th>EP</th></tr></thead><tbody>'
            for l in x['ep']:
                ep=f'{l["ep"]:.3f}' if l['ep'] is not None else 'Incertain'
                h+=f'<tr><td>{escape(l["stat"])}</td><td>{l["dps"]:.3f}</td><td>{l["marge"]:.3f}</td><td>{ep}</td></tr>'
            h+='</tbody></table>'
        if x['notes']:
            h+='<p class="error">Effets non calculés / conditions : '+escape('; '.join(x['notes']))+'</p>'
        h+='<p>Actions / ressources : '+escape(', '.join(f'{k}: {d:.2f}' for k,d in a['stats'].items() if k.endswith(('_casts','_utile')) or k in ('energie_perdue','cp_perdus')))+'</p>'
        export={k:[str(i)] for k,i in x['ids'].items()}
        export.update({k:[str(i)] for k,i in x['buffs'].items() if isinstance(i,(int,float))})
        export.update(specs=['custom'],builder=[x['style']],rotation=[str(x['rotation'])],
                      finisher=[str(x['finisher_cp'])],refresh=[str(x['refresh'])],bleeds=[str(int(x['rupture']))],
                      poisons=[next(k for k,p in POISONS.items() if p==x['poisons'])])
        export.update({'talent_'+n:[str(x['rogue'].get('talents',{}).get(n,0))] for n in INDEX})
        h+=f'<button type="button" class="secondary reload-build" data-build="{escape(json.dumps(export),quote=True)}">Recharger ce build</button>'
        h+='</details>'
    return h+'</section>'


def page(v=None,r=None,erreur=''):
    v=v or {}
    gear=''
    for k in EMPLACEMENTS:
        options=[] if k in ('mh','oh') else [(0,'Vide')]
        for o in sorted(objets(k),key=lambda x:x['name']):
            if autorise(o,k,2):
                suffix=' [effet à intégrer]' if avertissements_objet(o) else ' [effet simulé]' if effets_objet(o,k) else ''
                vv=o['scalingOptions']['0']
                stats=vv.get('stats',{})
                desc=' '.join(f'{label} {stats.get(id,0):g}' for id,label in [('0','FOR'),('1','AGI'),('14','AP'),('17','Hit'),('18','Crit'),('19','Hâte'),('21','Exp')] if stats.get(id))
                arme=f' | {vv.get("weaponDamageMin",0)}–{vv.get("weaponDamageMax",0)} / {o.get("weaponSpeed",0)}s' if k in ('mh','oh') else ''
                options.append((o['id'],f'{o["name"]} | ilvl {vv["ilvl"]} | P{o.get("phase","?")}{arme} | {desc}{suffix}'))
        labels={'mh':'Dague main droite','oh':'Dague main gauche','bijou1':'Bijou 1','bijou2':'Bijou 2','bague1':'Bague 1','bague2':'Bague 2'}
        gear+=f'<div class="gear-slot"><input class="gear-search" type="search" placeholder="Filtrer par nom, stat, ilvl…" aria-label="Filtrer {escape(k)}">{menu(v,k,labels.get(k,k.capitalize()),options,DEFAUTS[k],True)}<small class="selection-count"></small><div class="toolbar"><button type="button" class="secondary pick-visible">Ajouter visibles</button><button type="button" class="secondary pick-none">Vider</button></div></div>'
    base=''.join(champ(v,k,n,d,lo,hi,pas) for k,n,d,lo,hi,pas in (
        ('base_ap','AP nu hors force/agi',180,0,5000,1),('force_base','Force nue',70,0,500,1),
        ('agi_base','Agilité nue',130,0,500,1),('base_crit','Critique nu hors agilité (%)',5,0,100,0.1),
        ('duree','Combat (s)',180,10,600,1),('armure','Armure après debuffs',2500,0,50000,1),
        ('nature','Dégâts Nature conservés (%)',100,0,100,1),('fire','Dégâts Feu conservés (%)',100,0,100,1),('spell_hit_base','Toucher sorts de base (%)',83,0,100,.1),('cycle','Cycle mouvement (s)',30,1,600,1),('pause','Hors mêlée par cycle (s)',0,0,599,1),('cibles','Cibles (1 ou 2)',1,1,2,1),('armure_secondaire','Armure cible secondaire',2500,0,50000,1)))
    base+=menu(v,'famille','Type de cible',[('autre','Autre'),('orc','Orc'),('dwarf','Nain')],['autre'])
    raid=''.join(champ(v,k,n,0,0,hi,0.1) for k,n,hi in (
        ('force','Force raid',500),('agilite','Agilité raid',500),('ap','AP raid',2000),
        ('crit','Critique raid (%)',50),('hit','Toucher mêlée raid (%)',50),
        ('haste','Hâte raid (%)',100),('kings','Multiplicateur attributs (%)',20)))
    raid+=''.join(menu(v,k,n,[(0,'Non'),(1,'Oui')],[0]) for k,n in RAID.items())
    conso=menu(v,'elixir','Un élixir/flacon (cumul conservateur)',[(0,'Aucun')]+[(id,consommable(id)['name']) for id in ELIXIRS if id],[0],True)
    conso+=menu(v,'food','Nourriture',[(0,'Aucune')]+[(id,consommable(id)['name']) for id in NOURRITURES if id],[0],True)
    conso+=champ(v,'zone','Zone ID (flacons conditionnels)',0,0,999999)
    for k in ('enchant_mh','enchant_oh'):
        conso+=menu(v,k,k,[(0,'Aucun'),(2563,'+15 force'),(2564,'+15 agilité'),(1900,'Crusader (+100 force / 15s)')],[0],True)
    conso+=champ(v,'crusader_ppm','Crusader PPM',1,0,5,.05)
    raid+=champ(v,'wf_ap','Windfury AP du coup bonus',315,0,2000)
    raid+=champ(v,'wf_chance','Windfury chance (%)',20,0,100,.1)
    raid+=champ(v,'wf_icd','Windfury ICD (s)',.1,0,10,.05)
    conso+=menu(v,'frenzy','Major Frenzy Potion',[(0,'Non'),(1,'Oui : +80 AP / 30s')],[0],True)
    for k,n in [('stone_mh','Pierre main droite'),('stone_oh','Pierre main gauche')]:
        conso+=menu(v,k,n,[(0,'Aucune'),(1,'Dense Sharpening Stone +8')],[0],True)
    conso+=menu(v,'tea','Thistle Tea',[(0,'Non'),(1,'Oui : +100 énergie')],[0],True)
    param=menu(v,'phase','Phase maximum',[(1,'Phase 1'),(2,'Phase 1 + 2')],[1])
    param+=menu(v,'rotation','Slice and Dice (CP, 0 = désactivé)',[(i,str(i)) for i in range(6)],[1,3,5],True)
    param+=menu(v,'poisons','Poisons MH / OH',[(k,' / '.join(p)) for k,p in POISONS.items()],['id','di','ii'],True)
    param+=menu(v,'builder','Générateur de CP',[('auto','Auto selon talents'),('backstab','Backstab'),('mutilate','Mutilate'),('hemorrhage','Hemorrhage'),('sinister','Sinister Strike')],['auto'],True)
    param+=menu(v,'finisher','CP pour finisher',[(i,str(i)) for i in (3,4,5)],[5],True)
    param+=menu(v,'refresh','Refresh SnD avant expiration',[(i,f'{i} s') for i in (0,2,4)],[0,2],True)
    param+=menu(v,'bleeds','Rupture',[(0,'Non'),(1,'Oui')],[0,1],True)
    param+=menu(v,'set_mode','Proc T0/T0.5',[('ppm','PPM'),('fixe','Chance par coup')],['ppm'])
    param+=champ(v,'set_ppm','Taux PPM par main',.8,0,10,.01)
    param+=champ(v,'set_chance','Chance fixe (%)',2,0,100,.1)
    param+=''.join(champ(v,k,n,d,lo,hi) for k,n,d,lo,hi in (
        ('limite','Maximum de builds explorés',120,1,2000),('n1','Combats étape 1',100,10,20000),
        ('k1','Présélectionnés',24,1,100),('n2','Combats étape 2',500,10,20000),
        ('k2','Finalistes',5,1,20),('n3','Combats étape 3',2000,10,20000),
        ('coeurs','Processus CPU',min(4,os.cpu_count() or 1),1,4),('graine','Graine',0,0,2147483647)))
    param+=champ(v,'ep_n','Combats par statistique EP',500,50,5000)
    param+=champ(v,'ep_pas','Delta stat EP',20,5,100)
    talent_html=menu(v,'specs','Builds à comparer',[('combat','Combat dagues'),('assassination','Assassination Mutilate'),('subtlety','Subtlety Hemorrhage'),('custom','Personnalisé : 51 points')],['combat','assassination','subtlety'],True)
    talent_html+='<p id="talent-total" aria-live="polite"></p><div class="toolbar">'
    for cle,rangs in PRESETS.items():
        talent_html+=f'<button type="button" class="secondary preset" data-rangs="{escape(json.dumps(rangs),quote=True)}">Charger {cle}</button>'
    talent_html+='</div><div class="talent-grid">'
    for arbre, lignes in ARBRES.items():
        talent_html+=f'<section class="tree" data-tree="{arbre}"><h3>{arbre} <span class="tree-total"></span></h3>'
        for tier in range(7):
            talent_html+=f'<div class="tier"><small>Palier {tier+1} · {tier*5} points</small>'
            for n,m,p,req,ok in lignes:
                if p!=tier: continue
                talent_html+=f'<div class="talent" data-tier="{p}" data-req="{escape(req,quote=True)}" data-max="{m}">'+champ(v,'talent_'+n,n+('' if ok else ' *'),0,0,m)+'</div>'
            talent_html+='</div>'
        talent_html+='</section>'
    talent_html+='</div><p class="muted">* Effet non modélisé (utilitaire ou incomplet). Le build personnalisé doit respecter les paliers, prérequis et les 51 points.</p>'
    err=f'<p class="error">{escape(erreur)}</p>' if erreur else ''
    checked='checked' if 'strict' in v else ''
    return f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Optimiseur Rogue</title><link rel="stylesheet" href="/style.css"></head><body><main>
<header><div class="eyebrow">WOW FOREVER / RECHERCHE DE BUILDS</div><h1>Optimiseur <span>dagues</span></h1><a href="/">Comparaison manuelle</a></header>
<aside>v0.6 expérimental : talents Forever et rotations dagues. Les effets non calculés, les règles de boss et les statistiques de départ restent des hypothèses. Vérifier faction, phase, procs et disponibilité. Aucun classement BiS validé.</aside>
{err}{resultats_html(r)}<form id="build-form" action="/optimiseur" method="post"><div class="toolbar"><a href="#gear">Équipement</a><a href="#talents">Talents</a><a href="#buffs">Buffs</a><a href="#run">Simulation</a><button type="button" class="secondary" id="save-config">Sauvegarder</button><button type="button" class="secondary" id="load-config">Restaurer</button><span id="save-status"></span></div><h2 class="section-title" id="gear">Équipement candidat</h2><p class="muted">Ctrl + clic pour sélectionner plusieurs objets (ou les boutons Ajouter visibles / Vider). Chaque emplacement doit avoir au moins un candidat, éventuellement Vide.</p><section class="panel fields">{gear}</section>
<h2 class="section-title" id="talents">Talents et spécialisations</h2><section class="panel">{talent_html}</section>
<h2 class="section-title">Personnage et rencontre</h2><p class="muted">Scénarios génériques, pas des scripts de boss validés. La pause de mêlée se répète à la fin de chaque cycle ; les DoT et la régénération continuent. Deux cibles : DPS total avec cleave Blade Flurry.</p><section class="panel fields">{base}<label><input type="checkbox" name="front" {"checked" if "front" in v else ""}> Combat de face (parade hypothétique)</label><label><input type="checkbox" name="poison_externe" {"checked" if "poison_externe" in v else ""}> Cible empoisonnée par une autre source</label></section>
<h2 class="section-title" id="buffs">Buffs et consommables</h2><section class="panel"><p>Sélectionner les buffs de raid ; les champs numériques sont des suppléments hors buffs nommés. Valeurs expérimentales, cumuls à vérifier. Aucun world buff automatique.</p><div class="fields">{raid}{conso}</div></section>
<h2 class="section-title" id="run">Recherche progressive</h2><section class="panel fields">{param}<label><input type="checkbox" name="strict" value="1" {checked}> Refuser tout effet/set incomplet</label><label><input type="checkbox" name="ep" value="1" {"checked" if "ep" in v else ""}> Calculer les EP du meilleur build (9 séries supplémentaires)</label><button type="submit">Rechercher les meilleurs builds</button></section>
<section id="job-panel" class="panel" hidden><h3>Simulation en cours</h3><progress id="job-bar" max="1" value="0"></progress><p id="job-status" role="status"></p><button id="job-stop" type="button" class="secondary">Annuler le calcul</button></section><p class="muted">Calcul local. L’échantillonnage et les éliminations sont heuristiques. L’annulation attend la fin des builds déjà en cours.</p></form></main>
<script>
const form=document.getElementById('build-form');
const talentInputs=[...form.querySelectorAll('.talent input')];
function checkTalents(){{
 let total=0, errors=[];
 for(const tree of form.querySelectorAll('.tree')){{
  const rows=[...tree.querySelectorAll('.talent')]; let sum=0;
  for(const row of rows){{
   const i=row.querySelector('input'), n=Number(i.value), tier=Number(row.dataset.tier);
   sum+=n;
   const lower=rows.filter(r=>Number(r.dataset.tier)<tier).reduce((a,r)=>a+Number(r.querySelector('input').value),0);
   const req=rows.find(r=>r.querySelector('input').name==='talent_'+row.dataset.req);
   const valid=!n || (lower>=tier*5 && (!req || Number(req.querySelector('input').value)===Number(req.dataset.max)));
   row.classList.toggle('invalid',!valid); if(!valid) errors.push(i.name.slice(7));
  }}
  tree.querySelector('.tree-total').textContent=sum; total+=sum;
 }}
 document.getElementById('talent-total').textContent=total+'/51 points'+(errors.length?' · Prérequis : '+errors.join(', '):'');
 return total===51 && !errors.length;
}}
function refreshGear(){{
 for(const slot of form.querySelectorAll('.gear-slot')){{
  const select=slot.querySelector('select');
  const q=slot.querySelector('input').value.toLowerCase();
  for(const o of select.options) o.hidden=!o.selected && !o.text.toLowerCase().includes(q);
  slot.querySelector('.selection-count').textContent=select.selectedOptions.length+' candidat(s)';
 }}
}}
function snapshot(){{
 const out={{}};for(const [k,v] of new FormData(form)) (out[k] ||= []).push(v);return out;
}}
function restore(data,replace=false){{
 for(const el of form.elements){{
  if(!el.name)continue;
  const arr=data[el.name];
  if(!arr&&!replace)continue;
  if(el.type==='checkbox') el.checked=!!arr;
  else if(el.multiple) for(const o of el.options)o.selected=(arr||[]).includes(o.value);
  else if(arr)el.value=arr[0];
 }}
 checkTalents();refreshGear();
}}
for(const b of document.querySelectorAll('.preset')) b.onclick=()=>{{
 const data=JSON.parse(b.dataset.rangs);for(const i of talentInputs)i.value=data[i.name.slice(7)]||0;
 const opt=[...form.elements.specs.options].find(o=>o.value==='custom');opt.selected=true;checkTalents();
}};
for(const b of document.querySelectorAll('.reload-build')) b.onclick=()=>{{
 for(const i of talentInputs)i.value=0;
 restore(JSON.parse(b.dataset.build));document.getElementById('gear').scrollIntoView();
}};
form.addEventListener('input',()=>{{checkTalents();refreshGear();}});
form.addEventListener('submit',e=>{{
 if([...form.elements.specs.selectedOptions].some(o=>o.value==='custom')&&!checkTalents()){{e.preventDefault();document.getElementById('talents').scrollIntoView();alert('Le build personnalisé doit être valide.');return;}}
 document.querySelector('button[type=submit]').textContent='Simulation en cours…';
}});
document.getElementById('save-config').onclick=()=>{{try{{localStorage.setItem('ejr-v05',JSON.stringify(snapshot()));document.getElementById('save-status').textContent='Sauvegardé localement';}}catch(e){{alert('Sauvegarde inaccessible');}}}};
document.getElementById('load-config').onclick=()=>{{try{{const x=localStorage.getItem('ejr-v05');if(x)restore(JSON.parse(x),true);else alert('Aucune sauvegarde');}}catch(e){{alert('Sauvegarde inaccessible');}}}};
for(const slot of form.querySelectorAll('.gear-slot')){{
 const select=slot.querySelector('select');
 slot.querySelector('.pick-visible').onclick=()=>{{for(const o of select.options)if(!o.hidden)o.selected=true;refreshGear();}};
 slot.querySelector('.pick-none').onclick=()=>{{for(const o of select.options)o.selected=false;refreshGear();}};
}}
const exportBtn=document.getElementById('export-ranking');
if(exportBtn)exportBtn.onclick=()=>{{
 const rows=[...document.querySelectorAll('#ranking tr')].map(tr=>[...tr.cells].map(td=>'"'+td.textContent.replaceAll('"','""')+'"').join(';'));
 const url=URL.createObjectURL(new Blob(['\ufeff'+rows.join('\\n')],{{type:'text/csv;charset=utf-8'}}));
 const a=document.createElement('a');a.href=url;a.download='rogue-classement.csv';a.click();URL.revokeObjectURL(url);
}};
checkTalents();refreshGear();
</script><script src="/jobs.js"></script></body></html>'''
