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


def simuler(rogue, boss, graine=1):
    rng = random.Random(graine)
    duree = boss['duree']
    assert duree > 0 and rogue['tick'] > 0 and rogue['haste'] > 0
    assert all(a['vitesse'] > 0 for a in rogue['armes'])
    ap = rogue['ap'] + (30 if rogue['t0'] >= 3 else 0)
    physique = 1 - reduction_armure(boss['armure_effective'])
    cleave = boss.get('cibles',1)>1
    physique_secondaire = 1-reduction_armure(boss.get('armure_secondaire',boss['armure_effective']))
    energie = rogue['energie_max']
    cp = 0
    talents = rogue.get('talents')
    tv = (talents or {}).get
    def rang(n): return tv(n,0)
    t = 0.0
    inf = float('inf')
    tick = rogue['tick']
    prochain_tick = tick
    # Consommables actifs : désactivés dans les anciens profils.
    prochaine_frenzy = 0.0 if rogue.get('frenzy') else inf
    frenzy_fin = inf
    prochain_the = 0.0 if rogue.get('tea') else inf
    gcd = 0.0
    snd_fin = inf
    snd_debut = None
    haste = rogue['haste']
    swings = [a['vitesse'] / haste for a in rogue['armes']]
    # Ces paramètres restent constants pendant le combat.
    set_actif = rogue['t0'] >= 5 or rogue['t05'] >= 4
    chances_set = [chance_ppm(rogue['set_ppm'], a['vitesse']) if rogue['set_mode'] == 'ppm'
                   else rogue['set_chance'] for a in rogue['armes']]
    poisons = [a['poison'] for a in rogue['armes']]
    chances_poison = [rogue['chance_poison'].get(nom, 0) for nom in poisons]
    dp_stacks, dp_tick, dp_fin = 0, inf, inf
    degats, stats = Counter(), Counter()
    shank_cd = 0.0 if talents is not None else inf
    ar_cd = 0.0 if rang('Adrenaline Rush') else inf
    bf_cd = 0.0 if rang('Blade Flurry') else inf
    ar_fin = bf_fin = venom_fin = -1.0
    cold_cd = 0.0 if rang('Cold Blood') else inf
    premed_cd = 0.0 if rang('Premeditation') else inf
    prep_cd = 0.0 if rang('Preparation') else inf
    mark_cd = 0.0 if rang('Death Mark') else inf
    mark_fin = rupture_tick = rupture_fin = inf
    mark_stock = mark_cap = mark_rate = rupture_dmg = 0.0
    hemo_fin = -1.0
    boot = cold = last_crit = False
    poised = talents is not None
    ghost_cd = 0.0 if rang('Ghostly Strike') else inf
    ambush_fin = -1.0
    effets = rogue.get('effets',())
    actifs = [dict(e,fin=inf,pret=0.0,ap_bonus=0.0,crit_bonus=0.0) for e in effets]
    partage = 0.0
    famille = boss.get('famille','autre')
    cycle = boss.get('cycle',0)
    pause = boss.get('pause',0)
    if pause and not 0 < pause < cycle:
        raise ValueError('Pause doit être inférieure au cycle.')
    prochain_mouvement = cycle-pause if cycle and pause else inf
    melee = True
    critique_bonus = 0.0
    felstriker = 0
    haste_objets = 1.0

    def activer(e):
        nonlocal ap, critique_bonus, felstriker, haste_objets
        nom = e['nom']
        stats[nom+'_procs'] += 1
        if e['type']=='energy':
            gain_energie(e['valeur'],nom)
            return
        if e['type']=='damage':
            mult = boss.get(e['ecole'],1.0)
            if e['id']==22321 and famille=='orc': mult *= 3
            if rng.random() < boss['toucher_poison']:
                degats[nom] += rng.uniform(e['minimum'],e['maximum'])*mult
                stats[nom+'_hits'] += 1
            return
        if e['type']=='felstriker':
            # Une même aura, même si deux Felstriker peuvent déclencher le buff.
            deja=next((x for x in actifs if x['type']=='felstriker' and x['fin']!=inf),None)
            if deja is not None: e=deja
        if e['fin'] == inf:
            if e['type']=='felstriker': felstriker += 1
            if e['type']=='stats':
                multiplicateur=rogue.get('multiplicateur_attributs',1)
                e['ap_bonus']=e['valeur']+(e.get('force',0)+e.get('agi',0))*multiplicateur
                e['crit_bonus']=e.get('agi',0)*multiplicateur*.000345
                ap += e['ap_bonus']
                critique_bonus += e['crit_bonus']
            if e['type']=='crit': critique_bonus += e['valeur']
            if e['type']=='haste':
                haste_objets *= 1+e['valeur']
                changer_haste(facteur_haste())
        stats[nom+'_secondes'] += max(0,min(duree,t+e['duree'])-(t if e['fin']==inf else min(duree,e['fin'])))
        e['fin'] = t+e['duree']

    def expirer(e):
        nonlocal ap, critique_bonus, felstriker, haste_objets
        if e['type']=='felstriker': felstriker -= 1
        if e['type']=='stats':
            ap -= e['ap_bonus']
            critique_bonus -= e['crit_bonus']
        if e['type']=='crit': critique_bonus -= e['valeur']
        if e['type']=='haste':
            haste_objets /= 1+e['valeur']
            changer_haste(facteur_haste())
        e['fin']=inf

    def infliger(nom, montant):
        nonlocal mark_stock
        degats[nom] += montant
        if t < mark_fin and mark_cap and nom not in ('Death Mark','Instant Poison','Deadly Poison'):
            mark_stock += montant * mark_rate * (2 if nom == 'Rupture' else 1)

    def gain_cp(n):
        nonlocal cp
        stats['cp_perdus'] += max(0,cp+n-5)
        cp = min(5,cp+n)

    def finisher():
        nonlocal cp, boot
        n = cp
        cp = 0
        boot = False
        if rang('Relentless Strikes') and rng.random() < .04*rang('Relentless Strikes')*n:
            gain_energie(25,'relentless')
        if rang('Ruthlessness') and rng.random() < .2*rang('Ruthlessness'):
            gain_cp(1)

    def facteur_haste():
        return rogue['haste'] * (rogue['snd_haste'] if snd_debut is not None else 1) * (1.2 if bf_fin > t else 1) * haste_objets

    def facteur_poison():
        return (1+.04*rang('Vile Poisons'))*(1.3 if venom_fin > t else 1)

    def gain_energie(montant, source):
        nonlocal energie
        gagne = min(montant, rogue['energie_max'] - energie)
        energie += gagne
        stats[source + '_brut'] += montant
        stats[source + '_utile'] += gagne
        stats['energie_perdue'] += montant - gagne

    def changer_haste(nouvelle):
        nonlocal haste, swings
        # Conserver la progression de chaque swing lors d'un changement de hâte.
        swings = [t + max(0, x - t) * haste / nouvelle for x in swings]
        haste = nouvelle

    def poison(main):
        nonlocal dp_stacks, dp_tick, dp_fin
        nom = poisons[main]
        if nom == 'aucun' or rng.random() >= min(1,chances_poison[main]+.02*rang('Improved Poisons')+(.20 if venom_fin > t else 0)):
            return
        stats[nom + '_procs'] += 1
        if rng.random() >= boss['toucher_poison'] or boss['nature'] == 0:
            return
        if nom == 'instant':
            brut = rng.uniform(*rogue['instant_base']) + 0.01205 * ap
            # Crit poison : multiplicateur 1,5 et taux effectif provisoires.
            if talents is not None and rng.random() < boss['jaune']['crit'] - .01*rang('Hack and Slash'):
                brut *= 1.5
                stats['poison_crits'] += 1
            infliger('Instant Poison',brut * boss['nature'] * facteur_poison())
        elif nom == 'deadly':
            if dp_stacks == 0:
                dp_tick = t + 3
            dp_stacks = min(5, dp_stacks + 1)
            dp_fin = t + 12

    def attaque(nom, main, brut, blanche, sans_poison=False, extra=False):
        nonlocal cold, last_crit
        table = boss['blanc' if blanche else 'jaune']
        if not blanche and talents is not None:
            table = dict(table)
            if nom == 'Backstab': table['crit'] += .10*rang('Puncturing Wounds')
            if nom == 'Mutilate': table['crit'] += .05*rang('Puncturing Wounds')
            if nom == 'Ambush': table['crit'] += .15*rang('Improved Ambush')
            if nom == 'Shank': table['rate'] = 0
            if cold and nom in ('Backstab','Mutilate','Eviscerate','Sinister Strike','Ambush'):
                table['crit'] = 1
                cold = False
        if felstriker:
            table={'crit':1}
        elif critique_bonus:
            table=dict(table,crit=min(1,max(0,table.get('crit',0)+critique_bonus)))
        resultat = jet_melee(rng, table)
        last_crit = resultat == 'crit'
        stats[nom + '_' + resultat] += 1
        if resultat in ('rate', 'esquive', 'parade'):
            return False
        facteur = 2 if resultat == 'crit' else 1
        if last_crit and nom in ('Backstab','Mutilate','Hemorrhage','Sinister Strike','Ghostly Strike'):
            facteur += .1*rang('Lethality')
        if resultat == 'glancing':
            facteur = boss['glancing_facteur']
        infliger(nom,brut * facteur * physique)
        if cleave and bf_fin>t and brut>0:
            degats['Blade Flurry (cible secondaire)'] += brut*facteur*physique_secondaire
            stats['Blade Flurry_hits'] += 1
        if not sans_poison: poison(main)
        # T0 et T0.5 utilisent le même effet : pas de double comptage ici.
        if blanche and set_actif:
            if rng.random() < chances_set[main]:
                stats['set_procs'] += 1
                gain_energie(20, 'set_energie')
        if not sans_poison and brut > 0 and not extra and actifs:
            critique_original = last_crit
            for e in actifs:
                if 'cd' in e or e['pret'] > t or ('main' in e and e['main']!=main): continue
                if e.get('windfury') and main==1 and (blanche or nom=='Mutilate'): continue
                chance = chance_ppm(e['ppm'],rogue['armes'][main]['vitesse']) if 'ppm' in e else e.get('chance',0)
                if e['id']==11815 and famille=='dwarf': chance*=3
                if rng.random() >= chance: continue
                e['pret']=t+e.get('icd',0)
                if e['type']=='extra':
                    stats[e['nom']+'_procs']+=1
                    attaque(e['nom'],0,degats_arme(rng,rogue['armes'][0],ap+e.get('bonus_ap',0)),True,extra=True)
                else: activer(e)
            last_crit = critique_original
        return True

    while t < duree:
        if prochain_mouvement <= t:
            melee = not melee
            prochain_mouvement = t+(cycle-pause if melee else pause)
            if melee:
                swings=[t+a['vitesse']/haste for a in rogue['armes']]
            else:
                swings=[inf,inf]
                stats['hors_melee_secondes']+=min(pause,duree-t)
        for e in actifs:
            if e['fin'] <= t: expirer(e)
        if actifs and melee and partage <= t:
            for e in actifs:
                if 'cd' not in e or e['pret']>t: continue
                if e['type']=='energy' and energie>rogue['energie_max']-e['valeur']: continue
                activer(e)
                e['pret']=t+e['cd']
                partage=t+e.get('partage',0)
                if partage>t: break
        if frenzy_fin <= t:
            ap -= 80
            frenzy_fin = inf
        if prochaine_frenzy <= t:
            ap += 80
            frenzy_fin = t + 30
            prochaine_frenzy = t + 120
            stats['frenzy_uses'] += 1
            stats['frenzy_secondes'] += min(30, duree-t)
        if bf_fin == t:
            changer_haste(facteur_haste())
        if ar_fin == t:
            ar_fin = -1
        if mark_fin <= t:
            infliger('Death Mark',min(mark_cap,mark_stock))
            mark_fin, mark_cap, mark_stock = inf,0,0
        if rupture_tick <= t:
            infliger('Rupture',rupture_dmg*(1.4 if hemo_fin > t else 1))
            rupture_tick += 2
        if rupture_fin <= t:
            rupture_tick = rupture_fin = inf
        if prochain_tick <= t:
            gain_energie(10 * tick * (2 if ar_fin > t else 1), 'regen')
            prochain_tick += tick
        if dp_tick <= t:
            brut = (rogue['deadly_base_tick'] + 0.0089 * 4 / 3 * ap) * dp_stacks
            if talents is not None and rng.random() < boss['jaune']['crit'] - .01*rang('Hack and Slash'):
                brut *= 1.5
                stats['poison_crits'] += 1
            infliger('Deadly Poison',brut * boss['nature'] * facteur_poison())
            dp_tick += 3
        if dp_fin <= t:
            dp_stacks, dp_tick, dp_fin = 0, inf, inf
        if snd_fin <= t:
            stats['snd_secondes'] += t - snd_debut
            snd_debut, snd_fin = None, inf
            changer_haste(facteur_haste())
        for main, arme in enumerate(rogue['armes']):
            if swings[main] <= t:
                brut = degats_arme(rng, arme, ap)
                if main == 1:
                    brut *= rogue['offhand']
                attaque('MH' if main == 0 else 'OH', main, brut, True)
                swings[main] = t + arme['vitesse'] / haste

        # Priorités configurables. Les CD hors GCD sont des hypothèses explicites.
        if melee and talents is not None:
            if cold_cd <= t:
                cold = True
                cold_cd = t+180
            if ar_cd <= t and energie <= 40:
                ar_cd, ar_fin = t+300,t+15
                stats['Adrenaline Rush_casts'] += 1
            if premed_cd <= t and cp <= 3:
                gain_cp(2)
                premed_cd = t+120
                stats['Premeditation_casts'] += 1
            if prep_cd <= t and t >= 30 and shank_cd > t and premed_cd > t:
                prep_cd = t+600
                shank_cd = premed_cd = t
                stats['Preparation_casts'] += 1
        if melee and gcd <= t:
            builder = rogue['builder']
            refresh = rogue.get('snd_refresh',0)
            if rogue['snd'] and cp >= rogue['snd_cp'] and (snd_debut is None or snd_fin-t <= refresh):
                nom, cout = 'Slice and Dice', 25
            elif talents is not None and bf_cd <= t and energie >= 25:
                nom, cout = 'Blade Flurry',25
            elif talents is not None and shank_cd <= t and energie <= rogue['energie_max']-20 and (cp <= 3 or not rang('Boot Knife')):
                nom, cout = 'Shank',5
            elif cp < 5 and ghost_cd <= t and rogue.get('ghost',False):
                nom,cout = 'Ghostly Strike',40
            elif cp < 5 and ambush_fin > t and boss.get('dos',True):
                nom,cout = 'Ambush',60
            elif cp >= rogue.get('finisher_cp',5):
                if rang('Death Mark') and mark_cd <= t and rogue.get('death_mark',True):
                    nom, cout = 'Death Mark',25
                elif rogue.get('rupture',False) and rupture_fin == inf:
                    nom, cout = 'Rupture',25
                else:
                    nom, cout = 'Eviscerate', rogue['evis_cout']
            else:
                nom, cout = builder['nom'], builder['cout']
                if nom == 'Backstab' and not boss.get('dos',True):
                    nom, cout = 'Sinister Strike',45-(0,3,5)[rang('Efficient Strikes')]
            est_finisher = nom in ('Slice and Dice','Eviscerate','Rupture','Death Mark')
            if est_finisher and boot: cout = max(0,cout-10)
            if poised: cout = max(0,cout-10-5*rang('Composure'))
            if energie >= cout:
                poised = False
                energie -= cout
                stats['energie_depensee'] += cout
                stats[nom + '_casts'] += 1
                gcd = t + 1
                if nom == 'Slice and Dice':
                    if snd_debut is not None: stats['snd_secondes'] += t-snd_debut
                    snd_debut, snd_fin = t, t + (6 + 3 * cp) * rogue['snd_duree_facteur']
                    changer_haste(facteur_haste())
                    finisher()
                elif nom == 'Blade Flurry':
                    bf_cd,bf_fin = t+120,t+15
                    changer_haste(facteur_haste())
                elif nom == 'Shank':
                    shank_cd = t+10-.4*rang('Flash of Steel')
                    if rang('Venom'): venom_fin = t+6
                    attaque(nom,1,.5*degats_arme(rng,rogue['armes'][1],ap,True)*rogue['offhand'],False)
                    gain_energie(25+3*rang('Flash of Steel'),'shank')
                    if rang('Boot Knife') and rng.random() < .2*rang('Boot Knife'):
                        gain_cp(2)
                        boot = True
                elif nom == 'Death Mark':
                    # Cap au crit zéro du tooltip, correction crit à documenter.
                    mark_rate = .12*cp*(1+(0,.07,.13,.20)[rang('Coup de Grace')])
                    mark_cap = ((602,969,1337,1704,2072)[cp-1]+.06*cp*ap)*(1+(0,.07,.13,.20)[rang('Coup de Grace')])
                    mark_stock,mark_fin,mark_cd = 0,t+6,t+10
                    finisher()
                elif nom == 'Rupture':
                    if attaque(nom,0,0,False,sans_poison=True):
                        n = 3+cp+2*rang('Blood Splatter')
                        rupture_dmg = (186,261,346,443,551)[cp-1]/(3+cp)*(1+.1*rang('Serrated Blades'))
                        rupture_tick,rupture_fin = t+2,t+2*n
                        finisher()
                    else: gain_energie(cout*rogue['refund'],'refund')
                else:
                    if nom == 'Eviscerate':
                        if talents is not None:
                            brut = rng.uniform(60,180)+cp*(189+0.032277*ap)
                        else:
                            brut = rng.uniform(*rogue['evis_base']) + cp * (rogue['evis_par_cp'] + 0.032277 * ap)
                        brut *= (1+.1*rang('Aggression'))*(1+(0,.07,.13,.20)[rang('Coup de Grace')])
                    elif nom == 'Ghostly Strike':
                        ghost_cd=t+20
                        brut=1.8*degats_arme(rng,rogue['armes'][0],ap,True)
                    elif nom == 'Ambush':
                        ambush_fin=-1
                        # Rang et bonus plats provisoires : désactivé par défaut.
                        brut=(2.5*degats_arme(rng,rogue['armes'][0],ap,True)+290)*(1+.04*rang('Opportunity'))
                    elif nom == 'Backstab':
                        brut = (1.5*degats_arme(rng,rogue['armes'][0],ap,True)+150)*(1+.04*rang('Opportunity'))
                    elif nom == 'Mutilate':
                        mult = (1.5 if dp_stacks or boss.get('poison_externe',False) else 1)*(1+.04*rang('Opportunity'))
                        brut = (degats_arme(rng,rogue['armes'][0],ap,True)+88)*mult
                    elif nom == 'Hemorrhage':
                        brut = 2.1*degats_arme(rng,rogue['armes'][0],ap,True)
                    else:
                        brut = (degats_arme(rng, rogue['armes'][0], ap, True) + builder['bonus']) * builder['mult'] if builder['nom']==nom else degats_arme(rng,rogue['armes'][0],ap,True)+68
                        brut *= 1+.1*rang('Aggression')
                    touche = attaque(nom,0,brut,False)
                    critique = last_crit and touche
                    if nom == 'Mutilate':
                        touche2 = attaque(nom,1,(degats_arme(rng,rogue['armes'][1],ap,True)+88)*mult*rogue['offhand'],False)
                        critique = critique or (last_crit and touche2)
                        touche = touche or touche2
                    if touche:
                        if nom == 'Eviscerate':
                            finisher()
                        else:
                            gain_cp(builder['cp'] if nom==builder['nom'] else 1)
                            if nom == 'Hemorrhage': hemo_fin=t+15
                            if nom == 'Ghostly Strike': ambush_fin=t+7
                            if nom == 'Ambush' and rang('Initiative') and rng.random()<rang('Initiative')/3: gain_cp(1)
                            if nom == 'Backstab' and rang('Puncturing Wounds') and rng.random()<.15*rang('Puncturing Wounds'): gain_cp(1)
                            if critique and rang('Seal Fate') and rng.random()<rang('Seal Fate')/3: gain_cp(1)
                    else:
                        gain_energie(cout * rogue['refund'], 'refund')
        # Thistle Tea : utiliser à énergie basse, après une dépense si possible.
        if prochain_the <= t and energie <= 20:
            gain_energie(100, 'tea')
            stats['tea_uses'] += 1
            prochain_the = t + 300
        # Avancer directement au prochain événement, jamais après la fin du combat.
        t = min(prochain_tick, *swings, dp_tick, dp_fin, snd_fin, duree,
                prochaine_frenzy, frenzy_fin, prochain_the if prochain_the > t else inf,
                gcd if gcd > t and melee else inf, rupture_tick, rupture_fin, mark_fin, prochain_mouvement,
                *(e['fin'] for e in actifs),
                *(e['pret'] for e in actifs if 'cd' in e and e['pret']>t),
                partage if partage>t else inf,
                *(x for x in (shank_cd, ar_cd, bf_cd, ar_fin, bf_fin, cold_cd, premed_cd, prep_cd, mark_cd, ghost_cd) if x > t))
    if snd_debut is not None:
        stats['snd_secondes'] += duree - snd_debut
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
