"""Recherche progressive et reproductible sur les combinaisons sélectionnées."""
import random
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from itertools import product
from math import prod
from multiprocessing import get_context

from equipement import EMPLACEMENTS, appliquer
from moteur import comparer
from talents import appliquer_talents, non_modelises


def generer(choix, rogue, boss, buffs, rotations=(1, 3, 5),
            poisons=(('instant', 'deadly'), ('deadly', 'instant'), ('instant', 'instant')),
            talents=(1.0,), limite=400, graine=0, phase=1, strict=False,
            builds_talents=None, politiques=None):
    """Énumérer si petit espace, échantillonner sans doublon si trop grand."""
    axes = [tuple(dict.fromkeys(choix.get(k, (0,)))) for k in EMPLACEMENTS]
    axes += [tuple(dict.fromkeys(rotations)), tuple(dict.fromkeys(poisons)),
             tuple(dict.fromkeys(talents))]
    base_buffs = {k:v for k,v in buffs.items() if k != 'variantes'}
    variantes = buffs.get('variantes', [{}])
    axes.append(tuple(variantes))
    axes.append(tuple(builds_talents or [('historique',None)]))
    axes.append(tuple(politiques or [('auto',5,0,False)]))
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
        cp, pois, oh, variante, (nom_talent,rangs), (style,finisher_cp,refresh,rupture) = v[-6:]
        actifs = dict(base_buffs, **variante)
        if any(actifs.get(cle,0) and p != 'aucun' for cle,p in zip(('stone_mh','stone_oh'),pois)):
            rejetes += 1
            continue
        try:
            r, b, notes = appliquer(ids, rogue, boss, actifs, phase, strict)
        except ValueError:
            rejetes += 1
            continue
        r.update(snd=cp > 0, snd_cp=cp, offhand=oh)
        if rangs is not None:
            try:
                r,b = appliquer_talents(r,b,rangs,style)
            except ValueError:
                rejetes += 1
                continue
            notes.extend('Talent non modélisé : '+n for n in non_modelises(rangs))
            r.update(finisher_cp=finisher_cp,snd_refresh=refresh,rupture=rupture)
            oh = r['offhand']
        for a, p in zip(r['armes'], pois):
            a['poison'] = p
        builds.append({'ids': ids, 'rotation': cp, 'poisons': pois, 'oh': oh,
                       'rogue': r, 'boss': b, 'notes': notes, 'buffs': actifs,
                       'talent_nom':nom_talent,'style':r.get('style','sinister'),
                       'finisher_cp':finisher_cp,'refresh':refresh,'rupture':rupture})
        if len(builds) >= limite:
            break
    if not builds:
        raise ValueError('Aucune combinaison valide. Vérifier les mains, uniques, phases ou effets non intégrés.')
    return builds, total, rejetes


def evaluer(tache):
    build, n, graine = tache
    return dict(build, resultat=comparer(build['rogue'], build['boss'], n, graine))


def optimiser(builds, plan=((500, 40), (5000, 5), (20000, 5)), coeurs=4, graine=0, progress=None):
    """Top N par étape. Nouvelles graines à chaque étape ; pas une preuve de BiS."""
    if not builds or coeurs < 1 or not plan or any(n < 2 or k < 1 for n, k in plan):
        raise ValueError('Plan invalide.')
    retenus = builds
    historique = []
    pool = ProcessPoolExecutor(max_workers=coeurs, mp_context=get_context('spawn')) if coeurs > 1 else None
    try:
        for etape,(n,k) in enumerate(plan,1):
            taches = [(build, n, graine) for build in retenus]
            if progress: progress(etape,0,len(taches),n)
            def resultats_lots():
                # Lots bornés : une interruption du callback ne laisse pas
                # des centaines de tâches soumises au pool.
                taille = max(1,coeurs*2) if pool else 1
                for debut in range(0,len(taches),taille):
                    lot=taches[debut:debut+taille]
                    yield from pool.map(evaluer,lot) if pool else map(evaluer,lot)
            resultats = resultats_lots()
            notes = []
            for i, result in enumerate(resultats, 1):
                notes.append(result)
                if progress: progress(etape,i,len(taches),n)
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
