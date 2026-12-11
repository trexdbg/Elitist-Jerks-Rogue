"""Moteur DPS expérimental. Python standard, temps en secondes."""
import random
from collections import Counter
from statistics import mean, stdev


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
    energie = rogue['energie_max']
    cp = 0
    t = 0.0
    inf = float('inf')
    tick = rogue['tick']
    prochain_tick = tick
    gcd = 0.0
    snd_fin = inf
    snd_debut = None
    haste = rogue['haste']
    swings = [a['vitesse'] / haste for a in rogue['armes']]
    dp_stacks, dp_tick, dp_fin = 0, inf, inf
    degats, stats = Counter(), Counter()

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
        nom = rogue['armes'][main]['poison']
        if nom == 'aucun' or rng.random() >= rogue['chance_poison'][nom]:
            return
        stats[nom + '_procs'] += 1
        if rng.random() >= boss['toucher_poison'] or boss['nature'] == 0:
            return
        if nom == 'instant':
            brut = rng.uniform(*rogue['instant_base']) + 0.01205 * ap
            degats['Instant Poison'] += brut * boss['nature']
        elif nom == 'deadly':
            if dp_stacks == 0:
                dp_tick = t + 3
            dp_stacks = min(5, dp_stacks + 1)
            dp_fin = t + 12

    def attaque(nom, main, brut, blanche):
        table = boss['blanc' if blanche else 'jaune']
        resultat = jet_melee(rng, table)
        stats[nom + '_' + resultat] += 1
        if resultat in ('rate', 'esquive', 'parade'):
            return False
        facteur = 2 if resultat == 'crit' else 1
        if resultat == 'glancing':
            facteur = boss['glancing_facteur']
        degats[nom] += brut * facteur * physique
        poison(main)
        # T0 et T0.5 utilisent le même effet : pas de double comptage ici.
        if blanche and (rogue['t0'] >= 5 or rogue['t05'] >= 4):
            chance = chance_ppm(rogue['set_ppm'], rogue['armes'][main]['vitesse'])
            if rogue['set_mode'] == 'fixe':
                chance = rogue['set_chance']
            if rng.random() < chance:
                stats['set_procs'] += 1
                gain_energie(20, 'set_energie')
        return True

    while t < duree:
        if prochain_tick <= t:
            gain_energie(10 * tick, 'regen')
            prochain_tick += tick
        if dp_tick <= t:
            brut = (rogue['deadly_base_tick'] + 0.0089 * 4 / 3 * ap) * dp_stacks
            degats['Deadly Poison'] += brut * boss['nature']
            dp_tick += 3
        if dp_fin <= t:
            dp_stacks, dp_tick, dp_fin = 0, inf, inf
        if snd_fin <= t:
            stats['snd_secondes'] += t - snd_debut
            snd_debut, snd_fin = None, inf
            changer_haste(rogue['haste'])
        for main, arme in enumerate(rogue['armes']):
            if swings[main] <= t:
                brut = degats_arme(rng, arme, ap)
                if main == 1:
                    brut *= rogue['offhand']
                attaque('MH' if main == 0 else 'OH', main, brut, True)
                swings[main] = t + arme['vitesse'] / haste

        # Rotation : maintenir Slice and Dice, Eviscerate à 5 CP, sinon builder.
        if gcd <= t:
            builder = rogue['builder']
            if rogue['snd'] and cp >= rogue['snd_cp'] and snd_debut is None:
                nom, cout = 'Slice and Dice', 25
            elif cp == 5:
                nom, cout = 'Eviscerate', rogue['evis_cout']
            else:
                nom, cout = builder['nom'], builder['cout']
            if energie >= cout:
                energie -= cout
                stats['energie_depensee'] += cout
                stats[nom + '_casts'] += 1
                gcd = t + 1
                if nom == 'Slice and Dice':
                    snd_debut, snd_fin = t, t + (6 + 3 * cp) * rogue['snd_duree_facteur']
                    changer_haste(rogue['haste'] * rogue['snd_haste'])
                    cp = 0
                else:
                    if nom == 'Eviscerate':
                        brut = rng.uniform(*rogue['evis_base']) + cp * (rogue['evis_par_cp'] + 0.032277 * ap)
                    else:
                        brut = (degats_arme(rng, rogue['armes'][0], ap, True) + builder['bonus']) * builder['mult']
                    if attaque(nom, 0, brut, False):
                        cp = 0 if nom == 'Eviscerate' else min(5, cp + builder['cp'])
                    else:
                        gain_energie(cout * rogue['refund'], 'refund')
        # Avancer directement au prochain événement, jamais après la fin du combat.
        evenements = [prochain_tick, *swings, dp_tick, dp_fin, snd_fin, duree]
        if gcd > t:
            evenements.append(gcd)
        t = min(evenements)
    if snd_debut is not None:
        stats['snd_secondes'] += duree - snd_debut
    stats['energie_finale'] = energie
    return {'dps': sum(degats.values()) / duree, 'degats': dict(degats), 'stats': dict(stats)}


def comparer(rogue, boss, iterations=1000):
    assert iterations > 0
    resultats = [simuler(rogue, boss, i) for i in range(iterations)]
    dps = [r['dps'] for r in resultats]
    stats, degats = Counter(), Counter()
    for r in resultats:
        stats.update(r['stats'])
        degats.update(r['degats'])
    return {'dps': mean(dps), 'ecart_type': stdev(dps) if iterations > 1 else 0,
            'stats': {k: v / iterations for k, v in stats.items()},
            'dps_sources': {k: v / iterations / boss['duree'] for k, v in degats.items()}}
