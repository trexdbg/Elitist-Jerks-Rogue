from time import perf_counter
from multiprocessing import freeze_support
from profils import ROGUE, BOSS
from talents import PRESETS, appliquer_talents
from moteur import comparer
from equipement import appliquer
from optimiseur import optimiser

if __name__ == '__main__':
    freeze_support()
    for nom,rangs in PRESETS.items():
        r,b=appliquer_talents(ROGUE,BOSS,rangs)
        t=perf_counter()
        resultat=comparer(r,b,500)
        dt=perf_counter()-t
        print(f'{nom}: 500 combats en {dt:.3f}s ({500/dt:.0f}/s), {resultat["dps"]:.2f} DPS expérimental')
    # Un build avec deux dagues réelles, deux trinkets à proc et Crusader.
    r,b,_=appliquer({'mh':12590,'oh':13368,'bijou1':22321,'bijou2':11815},ROGUE,BOSS,{'enchant_mh':1900})
    r,b=appliquer_talents(r,b,PRESETS['combat'])
    t=perf_counter()
    resultat=comparer(r,b,500)
    dt=perf_counter()-t
    print(f'Equipement dynamique: 500 combats en {dt:.3f}s ({500/dt:.0f}/s), {resultat["dps"]:.2f} DPS expérimental')
    builds=[]
    for nom,rangs in PRESETS.items():
        r,b=appliquer_talents(ROGUE,BOSS,rangs)
        builds.append({'rogue':r,'boss':b,'talent_nom':nom})
    res,hist=optimiser(builds,((10,3),(20,2)),2,42)
    assert len(res)==2
    print('Multiprocessing spawn: OK')
