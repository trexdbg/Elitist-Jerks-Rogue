"""Arbres Forever, snapshot 1.60.1.71346 (9 décembre 2026).
Rangs et paliers : https://wowfdb.com/talents/rogue/
Les effets non intégrés ne sont jamais présentés comme calculés.
"""
from copy import deepcopy

# nom, rang maximal, palier (0-index), prérequis, effet moteur
ARBRES = {
 'Assassination': [
 ('Improved Gouge',3,0,'',False), ('Remorseless Attacks',2,0,'',False),
 ('Malice',5,0,'',True), ('Ruthlessness',3,1,'',True),
 ('Improved Expose Armor',2,1,'',False), ('Improved Slice and Dice',3,1,'',True),
 ('Vigor',2,2,'',True), ('Blood Splatter',1,2,'',True), ('Lethality',2,2,'Malice',True),
 ('Vile Poisons',5,3,'',True), ('Cold Blood',1,3,'',True), ('Improved Poisons',5,3,'',True),
 ('Relentless Strikes',5,4,'',True), ('Venom',1,4,'',True), ('Improved Kidney Shot',2,4,'',False),
 ('Seal Fate',3,5,'',True), ('Mutilate',1,6,'Venom',True)],
 'Combat': [
 ('Coup de Grace',3,0,'',True), ('Efficient Strikes',2,0,'',True), ('Lightning Reflexes',5,0,'',False),
 ('Puncturing Wounds',3,1,'',True), ('Deflection',3,1,'',False), ('Precision',3,1,'',True),
 ('Improved Sprint',2,1,'',False), ('Endurance',2,2,'',False), ('Riposte',1,2,'Deflection',False),
 ('Composure',2,2,'',False), ('Improved Kick',2,3,'',False), ('Flawless Execution',1,3,'',True),
 ('Weapon Expertise',2,3,'Precision',True), ('Aggression',3,3,'',True),
 ('Dual Wield Specialization',2,4,'',True), ('Blade Flurry',1,4,'',True),
 ('Hack and Slash',5,4,'',True), ('Flash of Steel',5,5,'',True),
 ('Adrenaline Rush',1,6,'Blade Flurry',True)],
 'Subtlety': [
 ('Setup',3,0,'',False), ('Master of Deception',3,0,'',False), ('Opportunity',5,0,'',True),
 ('Dirty Deeds',2,1,'',False), ('Camouflage',3,1,'',False), ('Improved Ambush',3,1,'',False),
 ('Dirty Tricks',2,1,'',False), ('Initiative',3,2,'',False), ('Premeditation',1,2,'',True),
 ('Serrated Blades',3,2,'',True), ('Elusiveness',2,3,'',False), ('Ghostly Strike',1,3,'',False),
 ('Quick Getaway',2,3,'Dirty Tricks',False), ('Heightened Senses',2,4,'',False),
 ('Preparation',1,4,'',True), ('Hemorrhage',1,4,'Serrated Blades',True),
 ('Boot Knife',5,5,'',True), ('Death Mark',1,6,'Preparation',True)]
}
INDEX = {n:(m,p,req,ok) for arbre in ARBRES.values() for n,m,p,req,ok in arbre}
A15 = {'Malice':5,'Ruthlessness':3,'Improved Slice and Dice':3,'Vigor':2,'Lethality':2}
C15 = {'Coup de Grace':3,'Efficient Strikes':2,'Puncturing Wounds':3,'Precision':3,'Endurance':2,'Composure':2}
S5 = {'Opportunity':5}
PRESETS = {
 'combat': dict(A15, **C15, **S5, **{'Flawless Execution':1,'Weapon Expertise':2,'Aggression':3,
 'Dual Wield Specialization':2,'Blade Flurry':1,'Hack and Slash':5,'Flash of Steel':1,'Adrenaline Rush':1}),
 'assassination': dict(A15, **C15, **S5, **{'Vile Poisons':5,'Cold Blood':1,'Improved Poisons':3,
 'Relentless Strikes':2,'Venom':1,'Seal Fate':3,'Mutilate':1}),
 'subtlety': dict(C15, **S5, **{'Malice':5,'Dirty Deeds':2,'Improved Ambush':3,'Camouflage':1,
 'Initiative':3,'Premeditation':1,'Serrated Blades':3,'Elusiveness':2,'Ghostly Strike':1,
 'Preparation':1,'Hemorrhage':1,'Heightened Senses':2,'Boot Knife':5,'Death Mark':1})
}

def valider(rangs, complet=True):
    if any(n not in INDEX or type(v) is not int or not 0 <= v <= INDEX[n][0] for n,v in rangs.items()):
        raise ValueError('Talent ou rang invalide.')
    total = sum(rangs.values())
    if total > 51 or (complet and total != 51):
        raise ValueError(f'Il faut 51 points (actuellement {total}).')
    for arbre in ARBRES.values():
        for n,m,p,req,ok in arbre:
            if not rangs.get(n): continue
            if sum(rangs.get(x,0) for x,_,tier,_,_ in arbre if tier < p) < 5*p:
                raise ValueError('Palier non débloqué : '+n)
            if req and rangs.get(req,0) != INDEX[req][0]:
                raise ValueError('Prérequis manquant : '+req+' pour '+n)
    return rangs

def appliquer_talents(r, b, rangs, style='auto'):
    valider(rangs)
    r, b = deepcopy(r), deepcopy(b)
    t = lambda n: rangs.get(n,0)
    r['talents'] = dict(rangs)
    r['energie_max'] += 5*t('Vigor')
    r['offhand'] = .5*(1+.5*t('Dual Wield Specialization'))
    r['snd_duree_facteur'] = 1+.15*t('Improved Slice and Dice')
    r['evis_cout'] = 35-15*t('Flawless Execution')
    for table in (b['blanc'],b['jaune']):
        table['crit'] = min(1,table.get('crit',0)+.01*(t('Malice')+t('Hack and Slash')))
        table['rate'] = max(0,table.get('rate',0)-.01*t('Precision'))
        for cle in ('esquive','parade'):
            table[cle] = max(0,table.get(cle,0)-.01*t('Weapon Expertise'))
    b['toucher_poison'] = min(1,b['toucher_poison']+.01*t('Precision'))
    b['armure_effective'] *= 1-.03*t('Serrated Blades')
    if style == 'auto':
        style = 'mutilate' if t('Mutilate') else 'hemorrhage' if t('Hemorrhage') else 'backstab'
    if style == 'mutilate' and not t('Mutilate') or style == 'hemorrhage' and not t('Hemorrhage'):
        raise ValueError('Builder non débloqué.')
    if style not in ('mutilate','hemorrhage','backstab','sinister'):
        raise ValueError('Builder inconnu.')
    r['style'] = style
    r['builder'] = {
      'backstab':dict(nom='Backstab',cout=60,bonus=150,mult=1.5,cp=1),
      'mutilate':dict(nom='Mutilate',cout=60,bonus=88,mult=1,cp=2),
      'hemorrhage':dict(nom='Hemorrhage',cout=35-(0,3,5)[t('Efficient Strikes')],bonus=0,mult=2.1,cp=1),
      'sinister':dict(nom='Sinister Strike',cout=45-(0,3,5)[t('Efficient Strikes')],bonus=68,mult=1,cp=1)
    }[style]
    return r,b

def non_modelises(rangs):
    return [n for n,v in rangs.items() if v and not INDEX[n][3]]
