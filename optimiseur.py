"""Recherche progressive et reproductible sur les combinaisons sélectionnées."""
import random
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from itertools import product
from math import prod
from multiprocessing import get_context

from equipement import EMPLACEMENTS, appliquer
from moteur import comparer, configurer_builder
from talents import appliquer_arbre, valider


def generer(choix, rogue, boss, buffs, rotations=(1, 3, 5),
            poisons=(('instant', 'deadly'), ('deadly', 'instant'), ('instant', 'instant')),
            talents=(1.0,), limite=400, graine=0, phase=1, strict=False,
            builders=('Sinister Strike',), races=('neutre',)):
    """Énumérer si petit espace, échantillonner sans doublon si trop grand."""
    arbre = rogue.get('arbre')
    if arbre is not None:
        valider(arbre)
        talents = (0.5+0.25*arbre.get('dualWieldSpecialization',0),)
        builders = tuple(x for x in builders if x not in ('Mutilate','Hemorrhage') or arbre.get({'Mutilate':'mutilate','Hemorrhage':'hemorrhage'}[x]))
        if rogue.get('finisher') == 'Death Mark' and not arbre.get('deathMark'):
            raise ValueError('Marque de mort exige son talent.')
    axes = [tuple(dict.fromkeys(choix.get(k, (0,)))) for k in EMPLACEMENTS]
    axes += [tuple(dict.fromkeys(rotations)), tuple(dict.fromkeys(poisons)),
             tuple(dict.fromkeys(talents)), tuple(dict.fromkeys(builders)), tuple(dict.fromkeys(races))]
    base_buffs = {k:v for k,v in buffs.items() if k != 'variantes'}
    variantes = buffs.get('variantes', [{}])
    axes.append(tuple(variantes))
    if limite < 1 or any(not a for a in axes):
        raise ValueError('Espace de recherche vide.')
    total = prod(map(len, axes))
    rng = random.Random(graine)
    if total <= limite:
        combinaisons = product(*axes)
    else:
        # Tirer des indices uniques, sans matérialiser le produit cartésien.
        def echantillon():
            vus = set()
            while len(vus) < min(total, limite*20):
                index = rng.randrange(total)
                if index in vus:
                    continue
                vus.add(index)
                valeurs = []
                for a in reversed(axes):
                    index, i = divmod(index, len(a))
                    valeurs.append(a[i])
                yield tuple(reversed(valeurs))
        combinaisons = echantillon()
    builds, rejetes = [], 0
    for v in combinaisons:
        ids = dict(zip(EMPLACEMENTS, v))
        cp, pois, oh, builder, race, variante = v[-6:]
        actifs = dict(base_buffs, **variante)
        try:
            r, b, notes = appliquer(ids, rogue, boss, actifs, phase, strict)
            if arbre is not None:
                notes += ['Talent non simulé : '+x for x in appliquer_arbre(r,b,arbre)]
                if strict and notes:
                    raise ValueError('Effet non simulé.')
            if builder != r['builder']['nom'] or builder == 'Mutilate':
                configurer_builder(r, builder)
        except ValueError:
            rejetes += 1
            continue
        r.update(snd=cp > 0, snd_cp=cp, offhand=oh, race=race)
        for a, p in zip(r['armes'], pois):
            a['poison'] = p
        builds.append({'ids': ids, 'rotation': cp, 'poisons': pois, 'oh': oh,
                       'rogue': r, 'boss': b, 'notes': notes, 'buffs': actifs, 'builder': builder})
        if len(builds) >= limite:
            break
    if not builds:
        raise ValueError('Aucune combinaison valide. Vérifier les mains, uniques, phases ou effets non intégrés.')
    return builds, total, rejetes


def evaluer(tache):
    build, n, graine = tache
    return dict(build, resultat=comparer(build['rogue'], build['boss'], n, graine))


def optimiser(builds, plan=((500, 40), (5000, 5), (20000, 5)), coeurs=4, graine=0):
    """Top N par étape. Nouvelles graines à chaque étape ; pas une preuve de BiS."""
    if not builds or coeurs < 1 or not plan or any(n < 2 or k < 1 for n, k in plan):
        raise ValueError('Plan invalide.')
    retenus = builds
    historique = []
    pool = ProcessPoolExecutor(max_workers=coeurs, mp_context=get_context('spawn')) if coeurs > 1 else None
    try:
        for n, k in plan:
            taches = [(build, n, graine) for build in retenus]
            resultats = pool.map(evaluer, taches) if pool else map(evaluer, taches)
            notes = []
            for i, result in enumerate(resultats, 1):
                notes.append(result)
                if i % 10 == 0 or i == len(taches):
                    print(f'{n} combats/build : {i}/{len(taches)}', flush=True)
            notes.sort(key=lambda x: x['resultat']['dps'], reverse=True)
            historique.append({'candidats': len(notes), 'combats': n, 'retenus': min(k, len(notes))})
            retenus = notes[:k]
            graine += n
        return retenus, historique
    finally:
        if pool:
            pool.shutdown()
