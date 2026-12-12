"""Arbres Forever niveau 60, données versionnées. Effets simulés séparés."""
from functools import lru_cache
from pathlib import Path
import json
from html import escape

@lru_cache(maxsize=1)
def arbres():
    return json.loads((Path(__file__).parent/'data'/'arbres_rogue.json').read_text(encoding='utf-8'))

ENERGIE = {'relentlessStrikes':'relentless','ruthlessness':'ruthlessness','vigor':'vigor',
           'venom':'venom','flashOfSteel':'flash','bootKnife':'boot','malice':'malice',
           'vilePoisons':'vile','improvedPoisons':'improved_poison','aggression':'aggression',
           'coupDeGrace':'coup_de_grace'}
MUTILATE = {'sealFate':'seal_fate','lethality':'lethality','opportunity':'opportunity',
            'puncturingWounds':'puncturing'}
COMBAT = {'improvedSliceAndDice','efficientStrikes','flawlessExecution','precision',
          'weaponExpertise','dualWieldSpecialization','hackAndSlash','bladeFlurry',
          'adrenalineRush','coldBlood','bloodSplatter','mutilate','hemorrhage','deathMark',
          'serratedBlades','improvedAmbush','initiative','elusiveness','preparation','improvedExposeArmor'}
ACTIFS = set(ENERGIE) | set(MUTILATE) | COMBAT

def valider(rangs):
    tous = {x['key']:x for a in arbres() for x in a['talents']}
    for k,v in rangs.items():
        if k not in tous or type(v) is not int or not 0 <= v <= tous[k]['max']:
            raise ValueError('Rang de talent invalide : '+k)
    if sum(rangs.values()) > 51:
        raise ValueError('Plus de 51 points de talents.')
    for a in arbres():
        positions = {(x['row'],x['col']):x for x in a['talents']}
        for x in a['talents']:
            if not rangs.get(x['key'],0):
                continue
            if sum(rangs.get(y['key'],0) for y in a['talents'] if y['row']<x['row']) < 5*x['row']:
                raise ValueError('Palier non débloqué : '+x['name'])
            if 'prereq' in x:
                y=positions[tuple(x['prereq'])]
                if rangs.get(y['key'],0)!=y['max']:
                    raise ValueError('Prérequis de '+x['name']+' : '+y['name'])
    return [t['name'] for a in arbres() for t in a['talents']
            if rangs.get(t['key'],0) and t['key'] not in ACTIFS]

def appliquer_arbre(r,b,rangs):
    notes=valider(rangs)
    r['talents_energie']={v:rangs.get(k,0) for k,v in ENERGIE.items()}
    r['mutilate_talents']={v:rangs.get(k,0) for k,v in MUTILATE.items()}
    r['talents_combat']={k:rangs.get(k,0) for k in COMBAT}
    r['offhand']=0.5+0.25*rangs.get('dualWieldSpecialization',0)
    r['snd_duree_facteur']=1+0.15*rangs.get('improvedSliceAndDice',0)
    for k in ('blanc','jaune'):
        b[k]=dict(b[k])
        b[k]['rate']=max(0,b[k].get('rate',0)-rangs.get('precision',0)/100)
        for e in ('esquive','parade'):
            b[k][e]=max(0,b[k].get(e,0)-rangs.get('weaponExpertise',0)/100)
    r['arbre']=dict(rangs)
    return notes

def html_arbres(v):
    h='<div class="talent-trees">'
    for a in arbres():
        h+='<section class="talent-tree"><h3>'+escape(a['name'])+'</h3><div class="talent-nodes">'
        for t in a['talents']:
            k=t['key']; n=str(v.get('tree_'+k,['0'])[-1])
            options=''.join(f'<option value="{i}" {"selected" if str(i)==n else ""}>{i}/{t["max"]}</option>' for i in range(t['max']+1))
            status='Calcul partiel ou actif' if k in ACTIFS else 'Effet non simulé'
            prereq=''
            if 'prereq' in t:
                p=next(x for x in a['talents'] if [x['row'],x['col']]==t['prereq'])
                prereq=' · Requis : '+p['name']
            h+=f'<label class="talent-node" style="grid-row:{t["row"]+1};grid-column:{t["col"]+1}" title="{escape(status+prereq,quote=True)}"><span>{escape(t["name"])}</span><select name="tree_{k}" data-tree="{escape(a["name"])}">{options}</select><small>{"" if k in ACTIFS else "Non simulé"}</small></label>'
        h+='</div></section>'
    return h+'</div><p id="talent-total" aria-live="polite"></p>'
