"""Moteur DPS expérimental. Python standard, temps en secondes."""
import random
from collections import Counter
from statistics import mean, stdev
from math import sqrt


def reduction_armure(armure, niveau=60):
    armure = max(0, armure)
    return min(0.75, armure / (armure + 400 + 85 * niveau))


def chance_ppm(ppm, vitesse_base):
    return min(1, max(0, ppm * vitesse_base / 60))


def jet_melee(rng, table):
    # Une seule table : les critiques occupent la place restante.
    jet = rng.random()
    for resultat in ('rate', 'esquive', 'parade', 'glancing', 'crit'):
        jet -= table.get(resultat, 0)
        if jet < 0:
            return resultat
    return 'normal'


def degats_arme(rng, arme, ap, normalisee=False):
    vitesse = arme['normalisation'] if normalisee else arme['vitesse']
    return rng.uniform(arme['min'], arme['max']) + ap * vitesse / 14


# Forever, correctif du 7 décembre 2026 ; rang 3 (niveau 60).
MUTILATE = {'nom': 'Mutilate', 'cout': 60, 'bonus': 88, 'mult': 1.0, 'cp': 2}
RACES = {'neutre': 'Référence sans racial', 'orc': 'Orc — Fureur sanguinaire',
         'troll': 'Troll — Berserker', 'humain':'Humain', 'nain':'Nain', 'gnome':'Gnome',
         'elfe':'Elfe de la nuit', 'mortvivant':'Mort-vivant', 'skyborne_a':'Skyborne Alliance', 'skyborne_h':'Skyborne Horde'}


def configurer_builder(rogue, nom):
    """Sélection du générateur ; rangs de talents isolés, pas un arbre validé."""
    if nom == 'Mutilate':
        if len(rogue['armes']) != 2 or any(a['normalisation'] != 1.7 for a in rogue['armes']):
            raise ValueError('Estropier exige une dague dans chaque main.')
        rogue['builder'] = dict(MUTILATE)
    elif nom == 'Sinister Strike':
        rogue['builder'] = {'nom': nom, 'cout': 45, 'bonus': 68, 'mult': 1.0, 'cp': 1}
    elif nom == 'Backstab':
        if rogue['armes'][0]['normalisation'] != 1.7:
            raise ValueError('Attaque sournoise exige une dague en main droite.')
        rogue['builder'] = {'nom':nom,'cout':60,'bonus':100,'mult':1.5,'cp':1}
    elif nom == 'Hemorrhage':
        rogue['builder'] = {'nom':nom,'cout':35,'bonus':0,'mult':2.1 if rogue['armes'][0]['normalisation']==1.7 else 1.45,'cp':1}
    else:
        raise ValueError('Générateur inconnu.')


def talents_mutilate(rogue):
    """Rangs vérifiés ; les effets sont appliqués exclusivement à Estropier."""
    rangs = rogue.get('mutilate_talents', {})
    maxis = {'seal_fate': 3, 'lethality': 2, 'opportunity': 5, 'puncturing': 3}
    for k, v in rangs.items():
        if k not in maxis or type(v) is not int or not 0 <= v <= maxis[k]:
            raise ValueError('Rang de talent Estropier invalide : ' + k)
    return tuple(rangs.get(k, 0) for k in maxis)


# Rangs isolés, en attendant le validateur des arbres.
TALENTS_ENERGIE = [('relentless','Frappes implacables',5),
                  ('ruthlessness','Némésis',3), ('vigor','Vigueur',2),
                  ('venom','Toxine (Venom)',1), ('flash','Flash of Steel',5),
                  ('boot','Boot Knife',5), ('malice','Malice',5),
                  ('vile','Poisons abominables',5), ('improved_poison','Poisons améliorés',5),
                  ('aggression','Agressivité',3), ('coup_de_grace','Coup de grâce',3)]


def rangs_energie(rogue):
    rangs = rogue.get('talents_energie', {})
    maxis = {k: maxi for k, _, maxi in TALENTS_ENERGIE}
    for k, v in rangs.items():
        if k not in maxis or type(v) is not int or not 0 <= v <= maxis[k]:
            raise ValueError('Rang de talent invalide : ' + k)
    return {k: rangs.get(k, 0) for k in maxis}


def simuler(rogue, boss, graine=1):
    rng = random.Random(graine)
    duree = boss['duree']
    assert duree > 0 and rogue['tick'] > 0 and rogue['haste'] > 0
    assert all(a['vitesse'] > 0 for a in rogue['armes'])
    talents = rangs_energie(rogue)
    tc = rogue.get('talents_combat', {})
    if rogue['builder']['nom'] == 'Backstab' and boss.get('devant', False):
        raise ValueError('Attaque sournoise nécessite le dos de la cible.')
    if tc.get('hackAndSlash'):
        boss = dict(boss)
        for k in ('blanc','jaune'):
            boss[k]=dict(boss[k],crit=min(1,boss[k].get('crit',0)+tc['hackAndSlash']/100))
    # Copier les tables pour ne pas modifier le profil entre itérations.
    if talents['malice']:
        boss = dict(boss)
        for k in ('blanc', 'jaune'):
            boss[k] = dict(boss[k], crit=min(1, boss[k].get('crit', 0) + talents['malice']/100))
    seal_fate, lethality, opportunity, puncturing = talents_mutilate(rogue)
    mutilate = rogue['builder']['nom'] == 'Mutilate'
    mode_mutilate = rogue.get('mutilate_mode', 'commun')
    if mode_mutilate not in ('commun', 'independant'):
        raise ValueError('Modèle de toucher Estropier invalide.')
    if rogue.get('crit_poison', 0) < 0 or rogue.get('crit_poison', 0) > 1:
        raise ValueError('Critique poison hors limites.')
    crit_poison = min(1, rogue.get('crit_poison', 0) + talents['malice']/100)
    if mutilate:
        if len(rogue['armes']) != 2 or any(a['normalisation'] != 1.7 for a in rogue['armes']):
            raise ValueError('Estropier exige une dague dans chaque main.')
        table_mutilate = dict(boss['jaune'])
        table_mutilate['crit'] = min(1, table_mutilate.get('crit', 0) + 0.05 * puncturing)
    ap_base = rogue['ap'] + (30 if rogue['t0'] >= 3 else 0)
    ap = ap_base
    race = rogue.get('race', 'neutre')
    if race not in RACES:
        raise ValueError('Race non prise en charge.')
    if race in ('humain','nain'):
        boss = dict(boss)
        for k in ('blanc','jaune'):
            boss[k]=dict(boss[k])
            if race=='humain': boss[k]['crit']=min(1,boss[k].get('crit',0)+.01)
            else: boss[k]['rate']=max(0,boss[k].get('rate',0)-.01)
        if race=='humain': crit_poison=min(1,crit_poison+.01)
        else: boss['toucher_poison']=min(1,boss['toucher_poison']+.01)
        if mutilate: table_mutilate=dict(boss['jaune'],crit=min(1,boss['jaune'].get('crit',0)+.05*puncturing))
    racial_dmg = 1.05 if (race in ('nain','troll') and boss.get('creature')=='bete') or (race.startswith('skyborne') and boss.get('creature')=='elementaire') else 1
    armure_base = boss['armure_effective']
    physique = 1 - reduction_armure(armure_base*(1-.03*tc.get('serratedBlades',0)))
    physique_base = physique
    energie_max = rogue['energie_max'] + 5 * talents['vigor']
    if race=='gnome': energie_max *= 1.05
    energie = energie_max
    cp = 0
    t = 0.0
    inf = float('inf')
    tick = rogue['tick']
    prochain_tick = tick
    # Consommables actifs : désactivés dans les anciens profils.
    prochaine_frenzy = 0.0 if rogue.get('frenzy') else inf
    frenzy_fin = inf
    prochain_the = 0.0 if rogue.get('tea') else inf
    prochain_racial = 0.0 if race in ('orc','troll','elfe','gnome') else inf
    racial_fin = inf
    racial_haste = 1.0
    gcd = 0.0
    ar_fin = bf_fin = -inf
    ar_cd = 0.0 if tc.get('adrenalineRush') else inf
    bf_cd = 0.0 if tc.get('bladeFlurry') else inf
    cb_cd = 0.0 if tc.get('coldBlood') else inf
    cb_actif = False
    hemo_fin = -inf
    expose_fin = -inf
    vanish_cd = 0.0 if rogue.get('vanish',False) else inf
    prep_cd = 0.0 if tc.get('preparation') else inf
    rupture_tick = garrote_tick = mark_fin = inf
    rupture_rest = garrote_rest = mark_cp = 0
    rupture_cp = 0
    mark_stock = 0.0
    storm = rogue.get('stormshroud',0)>=3
    fel = rogue.get('felstriker',(False,False))
    fel_fin = -inf
    hoj_cd = grave_cd = 0.0
    hoj = rogue.get('hoj',False)
    enchants = rogue.get('enchants_arme',(0,0))
    croise_fin = [-inf,-inf]
    activables = rogue.get('ap_activables',[])
    activable_cd = [0.0]*len(activables)
    activable_fin = [-inf]*len(activables)
    partage_cd = 0.0
    ouverture = rogue.get('ouverture','aucune')
    finisher_choisi = rogue.get('finisher','Eviscerate')
    prochain_shank = 0.0 if rogue.get('shank', False) else inf
    shank_gain = 25 + 3 * talents['flash']
    shank_cd = 10 - 0.4 * talents['flash']
    venom_fin = -inf
    boot_charge = False
    snd_fin = inf
    snd_debut = None
    haste_base = rogue['haste'] * (1.02 if race.startswith('skyborne') else 1)
    haste = haste_base
    swings = [a['vitesse'] / haste for a in rogue['armes']]
    # Ces paramètres restent constants pendant le combat.
    set_actif = rogue['t0'] >= 5 or rogue['t05'] >= 4
    chances_set = [chance_ppm(rogue['set_ppm'], a['vitesse']) if rogue['set_mode'] == 'ppm'
                   else rogue['set_chance'] for a in rogue['armes']]
    poisons = [a['poison'] for a in rogue['armes']]
    chances_poison = [rogue['chance_poison'].get(nom, 0) for nom in poisons]
    dp_stacks, dp_tick, dp_fin = 0, inf, inf
    degats, stats = Counter(), Counter()

    def calcul_ap():
        bonus = sum(x['ap'] for i,x in enumerate(activables) if t < activable_fin[i])
        bonus += 100*rogue.get('kings_mult',1)*sum(t < fin for fin in croise_fin)
        return (ap_base+bonus+(80 if frenzy_fin != inf else 0))*(1.1 if race=='orc' and racial_fin!=inf else 1)

    def gain_energie(montant, source):
        nonlocal energie
        gagne = min(montant, energie_max - energie)
        energie += gagne
        stats[source + '_brut'] += montant
        stats[source + '_utile'] += gagne
        stats['energie_perdue'] += montant - gagne

    def haste_actuelle():
        return haste_base * racial_haste * (rogue['snd_haste'] if snd_debut is not None else 1) * (1.2 if t < bf_fin else 1)

    def changer_haste(nouvelle):
        nonlocal haste, swings
        # Conserver la progression de chaque swing lors d'un changement de hâte.
        swings = [t + max(0, x - t) * haste / nouvelle for x in swings]
        haste = nouvelle

    def ajouter_cp(n, source):
        nonlocal cp
        stats[source + '_cp_generes'] += n
        stats[source + '_cp_perdus'] += max(0, cp + n - 5)
        cp = min(5, cp + n)

    def finisher():
        nonlocal cp
        depenses = cp
        stats['cp_depenses'] += cp
        cp = 0
        if talents['relentless'] and rng.random() < 0.04 * talents['relentless'] * depenses:
            stats['relentless_procs'] += 1
            gain_energie(25, 'relentless')
        if talents['ruthlessness'] and rng.random() < 0.2 * talents['ruthlessness']:
            stats['ruthlessness_procs'] += 1
            ajouter_cp(1, 'ruthlessness')

    def facteur_poison():
        return racial_dmg * (1 + 0.04 * talents['vile']) * (1.3 if t < venom_fin else 1)

    def poison(main):
        nonlocal dp_stacks, dp_tick, dp_fin
        nom = poisons[main]
        chance = min(1, chances_poison[main] + 0.02 * talents['improved_poison'] + (0.2 if t < venom_fin else 0))
        if nom == 'aucun' or rng.random() >= chance:
            return
        stats[nom + '_procs'] += 1
        if rng.random() >= boss['toucher_poison'] or boss['nature'] == 0:
            stats[nom + '_rates'] += 1
            return
        stats[nom + '_applications'] += 1
        if nom == 'instant':
            brut = rng.uniform(*rogue['instant_base']) + 0.01205 * ap
            chance_crit = min(1,crit_poison + (0.1 if race=='elfe' and racial_fin!=inf else 0))
            if chance_crit and rng.random() < chance_crit:
                brut *= rogue.get('crit_poison_mult', 1.5)
                stats['instant_crits'] += 1
            degats['Instant Poison'] += brut * boss['nature'] * facteur_poison()
        elif nom == 'deadly':
            if dp_stacks == 0:
                dp_tick = t + 3
            dp_stacks = min(5, dp_stacks + 1)
            dp_fin = t + 12

    def physique_dealt(nom, montant, saignement=False):
        nonlocal mark_stock
        if saignement and not boss.get('saignements',True): return
        montant *= racial_dmg
        degats[nom] += montant
        if mark_fin != inf and t < mark_fin:
            coup = (1,1.07,1.13,1.2)[talents['coup_de_grace']]
            cap = (156 + 245*mark_cp + 0.04*ap*mark_cp)*(1+boss['jaune'].get('crit',0))*coup*1.5
            mark_stock = min(cap,mark_stock+montant*0.12*mark_cp*coup*(2 if saignement else 1))

    def attaque(nom, main, brut, blanche, table=None, crit_facteur=2):
        nonlocal cb_actif, fel_fin, hoj_cd, grave_cd, ap
        if cb_actif and nom in ('Sinister Strike','Backstab','Eviscerate','Ambush','Mutilate MH','Mutilate OH'):
            table = dict(table if table is not None else boss['jaune'],crit=1)

        if table is None:
            table = boss['blanc' if blanche else 'jaune']
        if race=='elfe' and racial_fin!=inf:
            table=dict(table,crit=min(1,table.get('crit',0)+.1))
        if t < fel_fin:
            table={'crit':1}
        resultat = jet_melee(rng, table)
        stats[nom + '_' + resultat] += 1
        if resultat in ('rate', 'esquive', 'parade'):
            return False
        facteur = crit_facteur if resultat == 'crit' else 1
        if resultat == 'glancing':
            facteur = boss['glancing_facteur']
        if race=='gnome' and racial_fin!=inf and not blanche: brut *= 1.1
        physique_dealt(nom,brut * facteur * physique)
        if cb_actif and nom in ('Sinister Strike','Backstab','Eviscerate','Ambush','Mutilate OH'):
            cb_actif = False
        poison(main)
        if storm and rng.random() < 0.03:
            stats['stormshroud_procs'] += 1
            gain_energie(18,'stormshroud')
        # T0 et T0.5 utilisent le même effet : pas de double comptage ici.
        if blanche and set_actif:
            if rng.random() < chances_set[main]:
                stats['set_procs'] += 1
                gain_energie(20, 'set_energie')
        enchant=enchants[main]
        if enchant==1900 and rng.random()<chance_ppm(1,rogue['armes'][main]['vitesse']):
            stats['crusader_procs']+=1
            stats['crusader_secondes_main_'+str(main)]+=max(0,min(duree,t+15)-max(t,croise_fin[main]))
            croise_fin[main]=t+15
            ap=calcul_ap()
        elif enchant in (803,1898) and rng.random()<chance_ppm(6 if enchant==803 else 4,rogue['armes'][main]['vitesse']):
            nom_enchant='Fiery Weapon' if enchant==803 else 'Lifestealing'
            degats[nom_enchant]+=(40*boss.get('feu',1) if enchant==803 else 30*boss.get('ombre',1))*racial_dmg
            stats[nom_enchant+'_procs']+=1
        if fel[main] and rng.random() < chance_ppm(.5,rogue['armes'][main]['vitesse']):
            stats['felstriker_procs']+=1
            stats['felstriker_secondes']+=max(0,min(duree,t+3)-max(t,fel_fin))
            fel_fin=t+3
        if race=='mortvivant' and t>=grave_cd and rng.random()<.2:
            grave_cd=t+15
            stats['grave_procs']+=1
            degats['Touch of the Grave']+=.04*rogue.get('sante_max',3000)*boss.get('ombre',1)
        if hoj and t>=hoj_cd and rng.random()<.03:
            hoj_cd=t+2
            stats['hoj_procs']+=1
            attaque('Hand of Justice',0,degats_arme(rng,rogue['armes'][0],ap),True)
        return resultat

    while t < duree:
        if expose_fin == t:
            physique=physique_base
        if bf_fin == t:
            changer_haste(haste_actuelle())
        if ar_cd <= t and energie <= energie_max - 20:
            ar_fin, ar_cd = t+15,t+300
            stats['Adrenaline Rush_casts'] += 1
            stats['adrenaline_secondes'] += min(15,duree-t)
        if cb_cd <= t:
            cb_actif, cb_cd = True,t+180
            stats['Cold Blood_casts'] += 1
        if frenzy_fin <= t:
            frenzy_fin = inf
        if prochaine_frenzy <= t:
            frenzy_fin = t + 30
            prochaine_frenzy = t + 120
            stats['frenzy_uses'] += 1
            stats['frenzy_secondes'] += min(30, duree-t)
        # Raciaux offensifs au pull puis dès disponibilité (hors GCD supposé).
        if racial_fin <= t:
            racial_fin = inf
            if race == 'troll':
                racial_haste = 1.0
                changer_haste(haste_actuelle())
        if prochain_racial <= t:
            longueur=8 if race=='gnome' else 15
            racial_fin = t + longueur
            prochain_racial = t + (120 if race in ('orc','gnome') else 180)
            stats['racial_uses'] += 1
            stats['racial_secondes'] += min(longueur, duree - t)
            if race == 'troll':
                racial_haste = 1.1
                changer_haste(haste_actuelle())
        # AP recalculée pour éviter les erreurs de cumul entre potion et racial.
        for i,x in enumerate(activables):
            if activable_cd[i]<=t and partage_cd<=t:
                activable_cd[i]=t+x['cd']
                activable_fin[i]=t+x['duree']
                partage_cd=t+x['partage']
                stats[x['nom']+'_uses']+=1
                stats[x['nom']+'_secondes']+=min(x['duree'],duree-t)
        ap = calcul_ap()
        if prochain_tick <= t:
            gain_energie(10 * tick * (2 if t < ar_fin else 1), 'regen')
            prochain_tick += tick
        if mark_fin <= t:
            degats['Death Mark'] += mark_stock
            stats['mark_paiements'] += 1
            mark_fin, mark_stock = inf,0
        if rupture_tick <= t:
            brut = (0,158.9/4,222.3/5,295.1/6,377.4/7,469.2/8)[rupture_cp]*1.175 + (0,.01175,.0235,.03525,.03525,.03525)[rupture_cp]*ap
            physique_dealt('Rupture',brut*(1+.1*tc.get('serratedBlades',0))*(1.4 if t<hemo_fin else 1),True)
            rupture_rest -= 1
            rupture_tick = t+2 if rupture_rest else inf
            stats['rupture_ticks'] += 1
        if garrote_tick <= t:
            physique_dealt('Garrote',(109+0.0344835*ap)*(1+0.04*opportunity)*(1.4 if t<hemo_fin else 1),True)
            garrote_rest -= 1
            garrote_tick = t+3 if garrote_rest else inf
            stats['garrote_ticks'] += 1
        if dp_tick <= t:
            brut = (rogue['deadly_base_tick'] + 0.0089 * 4 / 3 * ap) * dp_stacks
            # Critiques périodiques non activés sans confirmation du client/logs.
            degats['Deadly Poison'] += brut * boss['nature'] * facteur_poison()
            stats['deadly_ticks'] += 1
            dp_tick += 3
        if dp_fin <= t:
            dp_stacks, dp_tick, dp_fin = 0, inf, inf
        if snd_fin <= t:
            stats['snd_secondes'] += t - snd_debut
            snd_debut, snd_fin = None, inf
            changer_haste(haste_actuelle())
        for main, arme in enumerate(rogue['armes']):
            if swings[main] <= t:
                brut = degats_arme(rng, arme, ap)
                if main == 1:
                    brut *= rogue['offhand']
                attaque('MH' if main == 0 else 'OH', main, brut, True)
                swings[main] = t + arme['vitesse'] / haste

        # Priorité provisoire : Surin à énergie assez basse pour éviter le cap.
        # Pas encore un optimiseur de rotation.
        if gcd <= t:
            builder = rogue['builder']
            if (t==0 or (vanish_cd<=t and t>0 and (ouverture!='Garrote' or not garrote_rest) and energie>=(50 if ouverture=='Garrote' else 60))) and ouverture in ('Garrote','Ambush'):
                nom,cout=ouverture,50 if ouverture=='Garrote' else 60
                if t>0:
                    vanish_cd=t+300-45*tc.get('elusiveness',0)
                    stats['Vanish_casts']+=1
            elif prep_cd<=t and ((rogue.get('shank') and t<prochain_shank<inf) or (rogue.get('vanish') and t<vanish_cd<inf)):
                nom,cout='Preparation',0
            elif bf_cd <= t and energie >=25:
                nom,cout='Blade Flurry',25
            elif prochain_shank <= t and 5 <= energie <= energie_max - shank_gain + 5:
                nom, cout = 'Shank', 5
            elif rogue['snd'] and cp >= rogue['snd_cp'] and snd_debut is None:
                nom, cout = 'Slice and Dice', 25
            elif cp == 5:
                nom = finisher_choisi
                if nom == 'Rupture' and rupture_rest or nom == 'Death Mark' and mark_fin != inf or nom == 'Expose Armor' and t<expose_fin:
                    nom = 'Eviscerate'
                cout = max(0,rogue['evis_cout']-15*tc.get('flawlessExecution',0)) if nom == 'Eviscerate' else 25
            else:
                nom, cout = builder['nom'], builder['cout']
            if nom in ('Sinister Strike','Hemorrhage'):
                cout -= (0,3,5)[tc.get('efficientStrikes',0)]
            est_finisher = nom in ('Slice and Dice', 'Eviscerate','Rupture','Death Mark','Expose Armor')
            if est_finisher and boot_charge:
                cout = max(0, cout - 10)
            if race=='gnome' and racial_fin!=inf and nom in ('Shank','Sinister Strike','Backstab','Hemorrhage','Mutilate','Eviscerate','Ambush'):
                cout *= .9
            if energie >= cout:
                if est_finisher and boot_charge:
                    boot_charge = False
                    stats['boot_charges_depensees'] += 1
                energie -= cout
                stats['energie_depensee'] += cout
                stats[nom + '_casts'] += 1
                gcd = t + 1
                if nom == 'Preparation':
                    prep_cd=t+600
                    if rogue.get('shank'): prochain_shank=t
                    if rogue.get('vanish'): vanish_cd=t
                elif nom == 'Ambush':
                    if rogue['armes'][0]['normalisation']!=1.7: raise ValueError('Embuscade exige une dague.')
                    brut=(2.5*degats_arme(rng,rogue['armes'][0],ap,True)+290)*(1+.04*opportunity)
                    table=dict(boss['jaune'],crit=min(1,boss['jaune'].get('crit',0)+.15*tc.get('improvedAmbush',0)))
                    if attaque(nom,0,brut,False,table):
                        ajouter_cp(1,'Ambush')
                        if tc.get('initiative') and rng.random()<tc['initiative']/3: ajouter_cp(1,'initiative')
                    else: gain_energie(cout*rogue['refund'],'refund')
                elif nom == 'Blade Flurry':
                    bf_fin,bf_cd=t+15,t+120
                    stats['blade_flurry_secondes'] += min(15,duree-t)
                    changer_haste(haste_actuelle())
                elif nom in ('Garrote','Rupture','Death Mark','Expose Armor'):
                    # Jets de réussite sans dégâts directs ni proc poison.
                    table = {k:boss['jaune'].get(k,0) for k in ('rate','esquive','parade')}
                    if t < fel_fin or jet_melee(rng,table) == 'normal':
                        if nom == 'Garrote':
                            garrote_rest=6+3*tc.get('bloodSplatter',0)
                            garrote_tick=t+3
                            ajouter_cp(1,'Garrote')
                            if tc.get('initiative') and rng.random()<tc['initiative']/3: ajouter_cp(1,'initiative')
                        elif nom == 'Rupture':
                            rupture_cp=cp
                            rupture_rest=3+cp+3*tc.get('bloodSplatter',0)
                            rupture_tick=t+2
                            finisher()
                        elif nom == 'Expose Armor':
                            expose_fin=t+30
                            # Armure saisie hors Expose Armor ; aucun cumul avec un debuff majeur externe.
                            armure=max(0,armure_base-max(0,450*cp*(1+.25*tc.get('improvedExposeArmor',0))-boss.get('armure_majeure_externe',0)))
                            physique=1-reduction_armure(armure*(1-.03*tc.get('serratedBlades',0)))
                            stats['expose_secondes']+=min(30,duree-t)
                            finisher()
                        else:
                            mark_cp,mark_stock,mark_fin=cp,0,t+6
                            finisher()
                    else:
                        gain_energie(cout*rogue['refund'],'refund')
                elif nom == 'Shank':
                    prochain_shank = t + shank_cd
                    if talents['venom']:
                        # EV-0222 : l'aura précède le proc poison de la frappe.
                        stats['venom_secondes'] += max(0, min(duree, t+6) - max(t, venom_fin))
                        venom_fin = t + 6
                    brut = 0.5 * degats_arme(rng, rogue['armes'][1], ap) * rogue['offhand']
                    # Surin ne rate pas ; seul le critique est tiré.
                    attaque('Shank', 1, brut, False, {'crit': boss['jaune'].get('crit', 0)})
                    gain_energie(shank_gain, 'shank')
                    if talents['boot'] and rng.random() < 0.2 * talents['boot']:
                        ajouter_cp(2, 'boot')
                        boot_charge = True
                        stats['boot_procs'] += 1
                elif nom == 'Slice and Dice':
                    snd_debut, snd_fin = t, t + (6 + 3 * cp) * rogue['snd_duree_facteur']
                    changer_haste(haste_actuelle())
                    finisher()
                elif nom == 'Mutilate':
                    # Snapshot avant les deux frappes : un poison appliqué pendant
                    # le cast ne bonifie pas rétroactivement ce même Estropier.
                    empoisonne = dp_stacks > 0 or boss.get('poison_externe', False)
                    facteur = (1.5 if empoisonne else 1) * (1 + 0.04 * opportunity)
                    if empoisonne:
                        stats['Mutilate_poisoned_casts'] += 1
                    resultats = []
                    # Modèle commun WoWSims : un jet réussite puis deux critiques.
                    # L'ancien modèle reste disponible pour comparaison de sensibilité.
                    if mode_mutilate == 'commun':
                        table_cast = {k: boss['jaune'].get(k, 0) for k in ('rate','esquive','parade')}
                        touche = t < fel_fin or jet_melee(rng, table_cast) == 'normal'
                        table_frappe = {'crit': table_mutilate['crit']}
                    else:
                        touche = True
                        table_frappe = table_mutilate
                    for main, arme in enumerate(rogue['armes'] if touche else ()):
                        brut = (degats_arme(rng, arme, ap, True) + builder['bonus']) * builder['mult'] * facteur
                        if main == 1:
                            brut *= rogue['offhand']
                        resultats.append(attaque('Mutilate MH' if main == 0 else 'Mutilate OH',
                                                 main, brut, False, table_frappe, 2 + 0.1 * lethality))
                    # En mode historique, une frappe réussie suffit. En mode commun,
                    # l'échec du cast empêche les deux frappes.
                    if any(resultats):
                        bonus_cp = 0
                        if 'crit' in resultats and seal_fate and (seal_fate == 3 or rng.random() < seal_fate/3):
                            bonus_cp = 1
                            stats['seal_fate_procs'] += 1
                        nouveaux = builder['cp'] + bonus_cp
                        ajouter_cp(nouveaux, 'Mutilate')
                    else:
                        gain_energie(cout * rogue['refund'], 'refund')
                        stats['Mutilate_double_echec'] += 1
                else:
                    if nom == 'Eviscerate':
                        brut = rng.uniform(*rogue['evis_base']) + cp * (rogue['evis_par_cp'] + 0.032277 * ap)
                    else:
                        brut = (degats_arme(rng, rogue['armes'][0], ap, True) + builder['bonus']) * builder['mult']
                    if nom in ('Eviscerate', 'Sinister Strike'):
                        brut *= 1 + 0.1 * talents['aggression']
                    if nom == 'Eviscerate':
                        brut *= (1, 1.07, 1.13, 1.20)[talents['coup_de_grace']]
                    table = None
                    if nom == 'Backstab':
                        brut *= 1 + .04*opportunity
                        table = dict(boss['jaune'],crit=min(1,boss['jaune'].get('crit',0)+.10*puncturing))
                    resultat = attaque(nom, 0, brut, False, table, crit_facteur=2 + (0.1 * lethality if nom in ('Sinister Strike','Backstab','Hemorrhage') else 0))
                    if resultat:
                        if nom == 'Eviscerate':
                            finisher()
                        else:
                            ajouter_cp(builder['cp'], nom)
                            if nom == 'Hemorrhage':
                                hemo_fin=t+15
                            if nom == 'Backstab' and puncturing and rng.random()<.15*puncturing:
                                ajouter_cp(1,'puncturing')
                            if resultat == 'crit' and seal_fate and (seal_fate == 3 or rng.random() < seal_fate/3):
                                stats['seal_fate_procs'] += 1
                                ajouter_cp(1, 'seal_fate')
                    else:
                        gain_energie(cout * rogue['refund'], 'refund')
        # Thistle Tea : utiliser à énergie basse, après une dépense si possible.
        if prochain_the <= t and energie <= 20:
            gain_energie(100, 'tea')
            stats['tea_uses'] += 1
            prochain_the = t + 300
        # Avancer directement au prochain événement, jamais après la fin du combat.
        t = min(prochain_tick, *swings, dp_tick, dp_fin, snd_fin, duree,
                prochaine_frenzy, frenzy_fin, prochain_racial, racial_fin,
                prochain_the if prochain_the > t else inf,
                prochain_shank if prochain_shank > t else inf,
                rupture_tick,garrote_tick,mark_fin,
                *(x for x in (ar_cd,bf_cd,cb_cd,ar_fin,bf_fin,expose_fin,vanish_cd,prep_cd,partage_cd,*activable_cd,*activable_fin,*croise_fin) if x>t),
                gcd if gcd > t else inf)
    if snd_debut is not None:
        stats['snd_secondes'] += duree - snd_debut
    stats['cp_finaux'] = cp
    stats['energie_initiale'] = energie_max
    stats['energie_finale'] = energie
    return {'dps': sum(degats.values()) / duree, 'degats': dict(degats), 'stats': dict(stats)}


def comparer(rogue, boss, iterations=1000, graine=0):
    if iterations < 1:
        raise ValueError('Il faut au moins un combat.')
    # Garder uniquement les totaux et les DPS, pas tous les combats en mémoire.
    dps = []
    stats, degats = Counter(), Counter()
    for i in range(iterations):
        r = simuler(rogue, boss, graine + i)
        dps.append(r['dps'])
        stats.update(r['stats'])
        degats.update(r['degats'])
    sigma = stdev(dps) if iterations > 1 else 0
    erreur = sigma / sqrt(iterations) if iterations > 1 else None
    moyenne = mean(dps)
    return {'dps': moyenne, 'ecart_type': sigma, 'iterations': iterations,
            'erreur_standard': erreur, 'marge_95': 1.96 * erreur if erreur is not None else None,
            'dps_min': min(dps), 'dps_max': max(dps),
            'stats': {k: v / iterations for k, v in stats.items()},
            'dps_sources': {k: v / iterations / boss['duree'] for k, v in degats.items()}}
