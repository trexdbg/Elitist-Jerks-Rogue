"""Mesure locale : python benchmark.py (aucun module externe)."""
from time import perf_counter
from multiprocessing import freeze_support
from web_app import calculer


def mesurer(iterations, coeurs):
    debut = perf_counter()
    r = calculer({'iterations': str(iterations), 'coeurs': str(coeurs)})
    temps = perf_counter() - debut
    print(f'{iterations:>5} x 4 | {coeurs} processus | {temps:.2f} s | {4*iterations/temps:.0f} combats/s | A: {r[0][0]["dps"]:.2f} ± {r[0][0]["marge_95"]:.2f} DPS', flush=True)


if __name__ == '__main__':
    freeze_support()
    for n in (500, 2000, 5000):
        for coeurs in (1, 4):
            mesurer(n, coeurs)
