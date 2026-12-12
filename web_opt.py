"""Écran local de recherche : sélection réelle du catalogue et résultats."""
from copy import deepcopy
from html import escape
from time import perf_counter
import math
from itertools import product
import os

from equipement import (EMPLACEMENTS, objets, autorise, avertissements_objet,
                        consommable, ELIXIRS, NOURRITURES, ENCHANTS_DAGUE, TYPES_ENCHANT, enchants_slot)
from optimiseur import generer, optimiser
from moteur import RACES, TALENTS_ENERGIE
from profils import ROGUE, BOSS
from talents import arbres, valider, html_arbres

DEFAUTS = {
    'tete': [16707, 226829], 'cou': [11933], 'epaules': [16708, 226826],
    'cape': [13340], 'torse': [226825], 'poignets': [226830],
    'mains': [226828], 'taille': [226832], 'jambes': [12963], 'pieds': [16711],
    'bague1': [13098], 'bague2': [17713], 'bijou1': [18465], 'bijou2': [0],
    'mh': [12783, 13368, 12590], 'oh': [13368, 18392, 12590],
    'distance': [12651],
}
BUILDERS = [('Sinister Strike', 'Attaque pernicieuse'), ('Mutilate', 'Estropier (Assassinat)'), ('Backstab','Attaque sournoise'), ('Hemorrhage','Hémorragie')]
TALENTS_MUTILATE = [('seal_fate','Destin scellé',3), ('lethality','Mortalité',2),
                   ('opportunity','Opportunité',5), ('puncturing','Blessures perforantes',3)]
SLOTS = {'tete':'Tête','cou':'Cou','epaules':'Épaules','cape':'Dos','torse':'Torse',
         'poignets':'Poignets','mains':'Mains','taille':'Taille','jambes':'Jambes','pieds':'Pieds',
         'bague1':'Anneau 1','bague2':'Anneau 2','bijou1':'Bijou 1','bijou2':'Bijou 2',
         'mh':'Dague main droite','oh':'Dague main gauche','distance':'Distance'}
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
    if 'soumis' in v:
        manquants = [k for k in (*EMPLACEMENTS, 'rotation', 'poisons', 'builder', 'race', 'oh_talent', 'elixir', 'food', 'enchant_mh', 'enchant_oh', 'frenzy', 'tea') if not v.get(k)]
        if manquants:
            raise ValueError('Sélection obligatoire (choisir Vide/Aucun si disponible) : ' + ', '.join(manquants))
    try:
        choix = {k: [int(x) for x in v.get(k, DEFAUTS[k])] for k in EMPLACEMENTS}
        rotations = [int(x) for x in v.get('rotation', ['1','3','5'])]
        poisons = [POISONS[x] for x in v.get('poisons', ['id','di','ii'])]
        talents = [float(x) for x in v.get('oh_talent', ['1.0'])]
    except (ValueError, KeyError):
        raise ValueError('Sélection invalide.')
    if any(x not in (0, 1, 2, 3, 4, 5) for x in rotations) or any(x not in (0.5, 1.0) for x in talents):
        raise ValueError('Rotation ou talent invalide.')
    builders = v.get('builder', ['Sinister Strike'])
    if not builders or any(x not in dict(BUILDERS) for x in builders):
        raise ValueError('Générateur invalide.')
    races = v.get('race', ['neutre'])
    if not races or any(x not in RACES for x in races):
        raise ValueError('Race non prise en charge.')
    r, b = deepcopy(ROGUE), deepcopy(BOSS)
    r['mutilate_talents'] = {k: entier(v,k,0,0,maxi) for k,_,maxi in TALENTS_MUTILATE}
    r['talents_energie'] = {k: entier(v,k,0,0,maxi) for k,_,maxi in TALENTS_ENERGIE}
    if v.get('talent_mode',['libre'])[-1]=='arbre':
        r['arbre']={x['key']:entier(v,'tree_'+x['key'],0,0,x['max']) for a in arbres() for x in a['talents']}
        valider(r['arbre'])
    r['finisher']=v.get('finisher',['Eviscerate'])[-1]
    r['ouverture']=v.get('ouverture',['aucune'])[-1]
    if r['finisher'] not in ('Eviscerate','Rupture','Death Mark','Expose Armor') or r['ouverture'] not in ('aucune','Garrote','Ambush'):
        raise ValueError('Compétence non prise en charge.')
    r['vanish']=bool(entier(v,'vanish',0,0,1))
    b['armure_majeure_externe']=nombre(v,'armure_majeure_externe',0,0,5000)
    r['talents_combat']={k:entier(v,k,0,0,m) for k,m in [('bladeFlurry',1),('adrenalineRush',1),('coldBlood',1),('bloodSplatter',1),('efficientStrikes',2),('flawlessExecution',1),('hackAndSlash',5),('serratedBlades',3),('improvedAmbush',3),('initiative',3),('elusiveness',2),('preparation',1),('improvedExposeArmor',2)]}
    r['shank'] = bool(entier(v,'shank',1,0,1))
    r['crit_poison'] = nombre(v,'crit_poison',0,0,100)/100
    r['mutilate_mode'] = v.get('mutilate_mode',['commun'])[-1]
    if r['mutilate_mode'] not in ('commun','independant'):
        raise ValueError('Modèle de toucher Estropier invalide.')
    b['creature']=v.get('creature',['autre'])[-1]
    b['saignements']=bool(entier(v,'saignements',1,0,1))
    b['feu']=nombre(v,'feu',100,0,100)/100
    b['ombre']=nombre(v,'ombre',100,0,100)/100
    r['sante_max']=nombre(v,'sante_max',3000,1,20000)
    b['poison_externe'] = bool(entier(v,'poison_externe',0,0,1))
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
    for slot in TYPES_ENCHANT:
        id = entier(v,'enchant_'+slot,0,0,99999)
        if id and id not in enchants_slot(slot,phase):
            raise ValueError('Enchantement indisponible : '+slot)
        buffs['enchant_'+slot]=id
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
                                   entier(v,'limite',400,1,2000),graine,phase,'strict' in v,
                                   builders=builders, races=races)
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
        h+=f'<details {"open" if i==1 else ""}><summary>{i}. {a["dps"]:.2f} ± {a["marge_95"]:.2f} DPS | {escape(dict(BUILDERS).get(x.get("builder"), "Attaque pernicieuse"))} | SnD {x["rotation"]} CP | {escape("/".join(x["poisons"]))} | OH {100*x["oh"]:.0f}%</summary>'
        h+='<p>Équipement :</p><ul>'+''.join(f'<li>{escape(k)} : {escape(noms.get(id,"Vide"))} ({id})</li>' for k,id in x['ids'].items())+'</ul>'
        h+='<p>DPS par source : '+escape(', '.join(f'{k}: {d:.2f}' for k,d in a['dps_sources'].items()))+'</p>'
        h+=f'<p>AP hors bonus T0 : {x["rogue"]["ap"]:.1f} · Procs set : {a["stats"].get("set_procs",0):.2f} · Énergie set utile : {a["stats"].get("set_energie_utile",0):.2f}</p>'
        if x.get('builder') == 'Mutilate':
            stats = a['stats']
            casts = stats.get('Mutilate_casts', 0)
            poisoned = 100 * stats.get('Mutilate_poisoned_casts',0) / casts if casts else 0
            h+=f'<p>Estropier : {casts:.1f} casts · {poisoned:.1f}% sur cible empoisonnée · {stats.get("seal_fate_procs",0):.1f} Destin scellé · {stats.get("Mutilate_cp_perdus",0):.1f} CP perdus au cap.</p>'
            h+='<p>Talents isolés : '+escape(', '.join(f'{n} {x["rogue"].get("mutilate_talents",{}).get(k,0)}/{maxi}' for k,n,maxi in TALENTS_MUTILATE))+'</p>'
        h+=f'<p>Racial : {escape(RACES[x["rogue"].get("race","neutre")])} · {a["stats"].get("racial_uses",0):.2f} utilisations · {a["stats"].get("racial_secondes",0):.1f} s actives.</p>'
        stats=a['stats']
        h+=f'<p>Surin : {stats.get("Shank_casts",0):.2f} casts · énergie utile {stats.get("shank_utile",0):.2f} · Toxine {stats.get("venom_secondes",0):.2f} s · Boot Knife {stats.get("boot_procs",0):.2f} procs · Frappes implacables {stats.get("relentless_utile",0):.2f} énergie utile · critiques IP {stats.get("instant_crits",0):.2f}.</p>'
        h+='<p>Talents énergie/poison : '+escape(', '.join(f'{n} {x["rogue"].get("talents_energie",{}).get(k,0)}/{maxi}' for k,n,maxi in TALENTS_ENERGIE))+'</p>'
        h+=f'<p>Stormshroud : {stats.get("stormshroud_procs",0):.2f} procs · Felstriker : {stats.get("felstriker_procs",0):.2f} · Hand of Justice : {stats.get("hoj_procs",0):.2f} · Marque : {stats.get("mark_paiements",0):.2f} paiements.</p>'
        h+=f'<p>Croisé : {stats.get("crusader_procs",0):.2f} procs · AP : {x["rogue"]["ap"]:.1f} (hors buffs temporaires) · critique mêlée : {100*x["boss"]["jaune"].get("crit",0):.2f}% (hors modificateurs au combat) · hâte : {(x["rogue"]["haste"]-1)*100:.2f}%.</p>'
        if x['rogue'].get('ap_activables'):
            h+='<p>Bijoux AP : '+escape(', '.join(f'{o["nom"]} : {stats.get(o["nom"]+"_uses",0):.2f} utilisations' for o in x['rogue']['ap_activables']))+'</p>'
        if 'arbre' in x['rogue']:
            h+='<p>Arbre : '+escape(', '.join(f'{k} {v}' for k,v in x['rogue']['arbre'].items() if v))+'</p>'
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
        gear+=f'<div class="gear-slot"><h3>{SLOTS[k]}</h3><input class="gear-search" type="search" placeholder="Filtrer par nom ou ilvl" aria-label="Filtrer {SLOTS[k]}"><span class="gear-count muted" aria-live="polite"></span>{menu(v,k,"Objets candidats",options,DEFAUTS[k],True)}</div>'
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
        conso+=menu(v,k,k,[(0,'Aucun'),(2563,'+15 force'),(2564,'+15 agilité'),(1900,'Croisé'),(803,'Arme flamboyante'),(1898,'Vol de vie')],[0],True)
    for slot in TYPES_ENCHANT:
        conso+=menu(v,'enchant_'+slot,'Enchantement '+SLOTS[slot],[(0,'Aucun')]+[(i,o['name']+' | P'+str(o.get('phase','?'))) for i,o in enchants_slot(slot).items()],[0])
    conso+=menu(v,'frenzy','Major Frenzy Potion',[(0,'Non'),(1,'Oui : +80 AP / 30s')],[0],True)
    conso+=menu(v,'tea','Thistle Tea',[(0,'Non'),(1,'Oui : +100 énergie')],[0],True)
    param=menu(v,'phase','Phase maximum',[(1,'Phase 1'),(2,'Phase 1 + 2')],[1])
    param+=menu(v,'race','Race (effets DPS partiels)',list(RACES.items()),['neutre'],True)
    param+=menu(v,'finisher','Finisher principal',[('Eviscerate','Éviscération'),('Rupture','Rupture'),('Death Mark','Marque de mort'),('Expose Armor','Exposer l’armure')],['Eviscerate'])
    param+=menu(v,'ouverture','Ouverture',[('aucune','Aucune'),('Garrote','Garrot'),('Ambush','Embuscade')],['aucune'])
    param+=menu(v,'vanish','Réutiliser l’ouverture via Disparition',[(0,'Non'),(1,'Oui')],[0])
    param+=champ(v,'armure_majeure_externe','Réduction armure majeure déjà appliquée',0,0,5000)
    param+=menu(v,'creature','Type de cible',[('autre','Autre'),('bete','Bête'),('elementaire','Élémentaire')],['autre'])
    param+=menu(v,'saignements','Saignements autorisés',[(0,'Non'),(1,'Oui')],[1])
    param+=champ(v,'feu','Dégâts Feu conservés (%)',100,0,100,0.1)
    param+=champ(v,'ombre','Dégâts Ombre conservés (%)',100,0,100,0.1)
    param+=champ(v,'sante_max','Santé max (racial Mort-vivant)',3000,1,20000)
    param+=menu(v,'shank','Surin automatique à énergie basse',[(0,'Non'),(1,'Oui')],[1])
    param+=menu(v,'mutilate_mode','Toucher Estropier (hypothèse)',[('commun','Jet commun (WoWSims)'),('independant','Deux jets (v0.5)')],['commun'])
    param+=menu(v,'poison_externe','Poison persistant externe sur la cible',[(0,'Non'),(1,'Oui, permanent')],[0])
    param+=champ(v,'crit_poison','Critique magique effectif des poisons, hors Malice (%)',0,0,100,0.1)
    param+=menu(v,'builder','Générateur de CP (plusieurs pour comparer)',BUILDERS,['Sinister Strike','Mutilate'],True)
    param+=menu(v,'rotation','Slice and Dice (CP, 0 = désactivé)',[(i,str(i)) for i in range(6)],[1,3,5],True)
    param+=menu(v,'poisons','Poisons MH / OH',[(k,' / '.join(p)) for k,p in POISONS.items()],['id','di','ii'],True)
    param+=menu(v,'oh_talent','Dual Wield Specialization isolé (pas un arbre complet)',[(0.5,'0/2 : 50%'),(1.0,'2/2 : 100%')],[1.0],True)
    param+=''.join(champ(v,k,n,d,lo,hi) for k,n,d,lo,hi in (
        ('limite','Maximum de builds explorés',400,1,2000),('n1','Combats étape 1',500,10,20000),
        ('k1','Présélectionnés',40,1,100),('n2','Combats étape 2',5000,10,20000),
        ('k2','Finalistes',5,1,20),('n3','Combats étape 3',20000,10,20000),
        ('coeurs','Processus CPU',min(4,os.cpu_count() or 1),1,4),('graine','Graine',0,0,2147483647)))
    talent_html=''.join(menu(v,k,n,[(i,f'{i}/{maxi}') for i in range(maxi+1)],[0]) for k,n,maxi in TALENTS_MUTILATE)
    talent_energie_html=''.join(menu(v,k,n,[(i,f'{i}/{maxi}') for i in range(maxi+1)],[0]) for k,n,maxi in TALENTS_ENERGIE)
    combat_html=''.join(menu(v,k,k,[(i,f'{i}/{m}') for i in range(m+1)],[0]) for k,m in [('bladeFlurry',1),('adrenalineRush',1),('coldBlood',1),('bloodSplatter',1),('efficientStrikes',2),('flawlessExecution',1),('hackAndSlash',5),('serratedBlades',3),('improvedAmbush',3),('initiative',3),('elusiveness',2),('preparation',1),('improvedExposeArmor',2)])
    tree_mode=menu(v,'talent_mode','Mode talents',[('arbre','Arbre légal (51 points max)'),('libre','Laboratoire : rangs isolés')],['libre'])
    tree_html=html_arbres(v)
    err=f'<p class="error">{escape(erreur)}</p>' if erreur else ''
    checked='checked' if 'strict' in v else ''
    return f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Optimiseur Rogue</title><link rel="stylesheet" href="/style.css"></head><body><main>
<header><div class="eyebrow">WOW FOREVER / RECHERCHE DE BUILDS</div><h1>Optimiseur <span>dagues</span></h1><a href="/">Comparaison manuelle</a></header>
<aside>Prototype v0.7 : Quatre générateurs, saignements et Marque de mort. Classement partiel. Tables de boss et stats nues hypothétiques. Raciaux DPS partiels ; stats nues à saisir. Certains procs d'objets et talents restent incomplets. Vérifier faction, disponibilité et effets. Ctrl+clic pour sélectionner plusieurs candidats par emplacement.</aside>
{err}{resultats_html(r)}<form action="/optimiseur" method="post"><input type="hidden" name="soumis" value="1"><h2 class="section-title">Équipement candidat</h2><section class="panel gear-grid">{gear}</section>
<h2 class="section-title">Personnage et rencontre</h2><section class="panel fields">{base}</section>
<h2 class="section-title">Buffs et consommables</h2><section class="panel"><p>Sommes de buffs permanents après vérification des cumuls. Aucun world buff automatique.</p><div class="fields">{raid}{conso}</div></section>
<h2 class="section-title">Arbres de talents (niveau 60)</h2><section class="panel">{tree_mode}{tree_html}<p class="muted">Mode arbre : rangs isolés et multiplicateur OH ci-dessous ignorés. Les talents non simulés sont signalés.</p></section><h2 class="section-title">Laboratoire · talents Estropier</h2><section class="panel"><p class="muted">Rangs isolés appliqués à Estropier uniquement. Aucun contrôle des prérequis, du budget de 51 points ou des effets sur les autres techniques : ce n’est pas encore un arbre légal.</p><div class="fields">{talent_html}</div></section>
<h2 class="section-title">Talents énergie, poisons et dégâts</h2><section class="panel"><p class="muted">Rangs isolés, sans validation de l’arbre. Critique des poisons instantanés seulement ; les valeurs magiques effectives restent à saisir.</p><div class="fields">{talent_energie_html}{combat_html}</div></section><h2 class="section-title">Recherche progressive</h2><section class="panel fields">{param}<label><input type="checkbox" name="strict" value="1" {checked}> Refuser tout effet/set incomplet</label><button type="submit">Rechercher les meilleurs builds</button></section>
<p class="muted">Calcul local potentiellement long. Progression affichée dans la console Python. Ne pas fermer la console. L'échantillonnage et les éliminations sont heuristiques.</p></form></main><script>{GEAR_SCRIPT}{TREE_SCRIPT}</script></body></html>'''

# Filtre local : ne pas masquer une option déjà sélectionnée (soumise au serveur).
GEAR_SCRIPT = """
document.querySelectorAll('.gear-slot').forEach(slot => {
  const input = slot.querySelector('.gear-search');
  const select = slot.querySelector('select');
  const count = slot.querySelector('.gear-count');
  function refresh() {
    const query = input.value.toLocaleLowerCase().trim();
    let visible = 0;
    for (const opt of select.options) {
      opt.hidden = !opt.selected && !opt.textContent.toLocaleLowerCase().includes(query);
      if (!opt.hidden) visible++;
    }
    count.textContent = select.selectedOptions.length + ' sélectionné(s) · ' + visible + ' visible(s)';
  }
  input.addEventListener('input', refresh);
  select.addEventListener('change', refresh);
  refresh();
});
"""

TREE_SCRIPT = """
function countTalents(){const s={}; document.querySelectorAll('[data-tree]').forEach(x=>s[x.dataset.tree]=(s[x.dataset.tree]||0)+Number(x.value));const total=Object.values(s).reduce((a,b)=>a+b,0);document.getElementById('talent-total').textContent=Object.entries(s).map(([k,v])=>k+' : '+v).join(' · ')+' · '+total+'/51 points';}
document.querySelectorAll('[data-tree]').forEach(x=>x.addEventListener('change',countTalents));countTalents();
"""
