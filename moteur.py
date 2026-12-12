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
         'troll': 'Troll — Berserker'}


def configurer_builder(rogue, nom):
    """Sélection du générateur ; rangs de talents isolés, pas un arbre validé."""
    if nom == 'Mutilate':
        if len(rogue['armes']) != 2 or any(a['normalisation'] != 1.7 for a in rogue['armes']):
            raise ValueError('Estropier exige une dague dans chaque main.')
        rogue['builder'] = dict(MUTILATE)
    elif nom == 'Sinister Strike':
        rogue['builder'] = {'nom': nom, 'cout': 40, 'bonus': 68, 'mult': 1.0, 'cp': 1}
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
    physique = 1 - reduction_armure(boss['armure_effective'])
    energie_max = rogue['energie_max'] + 5 * talents['vigor']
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
    prochain_racial = 0.0 if race != 'neutre' else inf
    racial_fin = inf
    racial_haste = 1.0
    gcd = 0.0
    prochain_shank = 0.0 if rogue.get('shank', False) else inf
    shank_gain = 25 + 3 * talents['flash']
    shank_cd = 10 - 0.4 * talents['flash']
    venom_fin = -inf
    boot_charge = False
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

    def gain_energie(montant, source):
        nonlocal energie
        gagne = min(montant, energie_max - energie)
        energie += gagne
        stats[source + '_brut'] += montant
        stats[source + '_utile'] += gagne
        stats['energie_perdue'] += montant - gagne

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
        return (1 + 0.04 * talents['vile']) * (1.3 if t < venom_fin else 1)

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
            if crit_poison and rng.random() < crit_poison:
                brut *= rogue.get('crit_poison_mult', 1.5)
                stats['instant_crits'] += 1
            degats['Instant Poison'] += brut * boss['nature'] * facteur_poison()
        elif nom == 'deadly':
            if dp_stacks == 0:
                dp_tick = t + 3
            dp_stacks = min(5, dp_stacks + 1)
            dp_fin = t + 12

    def attaque(nom, main, brut, blanche, table=None, crit_facteur=2):
        if table is None:
            table = boss['blanc' if blanche else 'jaune']
        resultat = jet_melee(rng, table)
        stats[nom + '_' + resultat] += 1
        if resultat in ('rate', 'esquive', 'parade'):
            return False
        facteur = crit_facteur if resultat == 'crit' else 1
        if resultat == 'glancing':
            facteur = boss['glancing_facteur']
        degats[nom] += brut * facteur * physique
        poison(main)
        # T0 et T0.5 utilisent le même effet : pas de double comptage ici.
        if blanche and set_actif:
            if rng.random() < chances_set[main]:
                stats['set_procs'] += 1
                gain_energie(20, 'set_energie')
        return resultat

    while t < duree:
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
                changer_haste(rogue['haste'] * (rogue['snd_haste'] if snd_debut is not None else 1))
        if prochain_racial <= t:
            racial_fin = t + 15
            prochain_racial = t + (120 if race == 'orc' else 180)
            stats['racial_uses'] += 1
            stats['racial_secondes'] += min(15, duree - t)
            if race == 'troll':
                racial_haste = 1.1
                changer_haste(rogue['haste'] * racial_haste * (rogue['snd_haste'] if snd_debut is not None else 1))
        # AP recalculée pour éviter les erreurs de cumul entre potion et racial.
        ap = (ap_base + (80 if frenzy_fin != inf else 0)) * (1.1 if race == 'orc' and racial_fin != inf else 1)
        if prochain_tick <= t:
            gain_energie(10 * tick, 'regen')
            prochain_tick += tick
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
            changer_haste(rogue['haste'] * racial_haste)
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
            if prochain_shank <= t and 5 <= energie <= energie_max - shank_gain + 5:
                nom, cout = 'Shank', 5
            elif rogue['snd'] and cp >= rogue['snd_cp'] and snd_debut is None:
                nom, cout = 'Slice and Dice', 25
            elif cp == 5:
                nom, cout = 'Eviscerate', rogue['evis_cout']
            else:
                nom, cout = builder['nom'], builder['cout']
            est_finisher = nom in ('Slice and Dice', 'Eviscerate')
            if est_finisher and boot_charge:
                cout = max(0, cout - 10)
            if energie >= cout:
                if est_finisher and boot_charge:
                    boot_charge = False
                    stats['boot_charges_depensees'] += 1
                energie -= cout
                stats['energie_depensee'] += cout
                stats[nom + '_casts'] += 1
                gcd = t + 1
                if nom == 'Shank':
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
                    changer_haste(rogue['haste'] * rogue['snd_haste'] * racial_haste)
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
                        touche = jet_melee(rng, table_cast) == 'normal'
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
                    resultat = attaque(nom, 0, brut, False, crit_facteur=2 + (0.1 * lethality if nom == 'Sinister Strike' else 0))
                    if resultat:
                        if nom == 'Eviscerate':
                            finisher()
                        else:
                            ajouter_cp(builder['cp'], nom)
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
