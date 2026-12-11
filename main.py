from moteur import comparer
from profils import ROGUE, SANS_SET, BOSS, BOSS_IMMUNISE

if __name__ == '__main__':
    print('DEMONSTRATION : chiffres non valides en jeu')
    for nom_boss, boss in [('Standard', BOSS), ('Immunite Nature', BOSS_IMMUNISE)]:
        for nom, rogue in [('4p T0.5', ROGUE), ('Sans set', SANS_SET)]:
            r = comparer(rogue, boss)
            print(f'\n{nom_boss} / {nom}: {r["dps"]:.2f} DPS (ecart-type {r["ecart_type"]:.2f})')
            for source, dps in sorted(r['dps_sources'].items()):
                print(f'  {source}: {dps:.2f} DPS')
            print(f'  Procs set: {r["stats"].get("set_procs", 0):.2f}')
            print(f'  Energie set utile: {r["stats"].get("set_energie_utile", 0):.2f}')
