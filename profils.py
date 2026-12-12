"""Profils de démonstration : PAS des builds BiS ni des boss réels."""
from copy import deepcopy

# Valeurs de test, sauf coefficients documentés dans moteur.py.
ROGUE = {
    'ap': 900, 'energie_max': 100, 'tick': 2.0, 'haste': 1.0,
    't0': 0, 't05': 4, 'set_mode': 'ppm', 'set_ppm': 0.8, 'set_chance': 0.02,
    'offhand': 1.0,  # Dual Wield Specialization 2/2 (coups blancs)
    'armes': [
        {'min': 80, 'max': 120, 'vitesse': 2.6, 'normalisation': 2.4, 'poison': 'instant'},
        {'min': 40, 'max': 60, 'vitesse': 1.4, 'normalisation': 1.7, 'poison': 'deadly'},
    ],
    'chance_poison': {'instant': 0.20, 'deadly': 0.30},
    'instant_base': (91, 121), 'deadly_base_tick': 31,
    'builder': {'nom': 'Sinister Strike', 'cout': 45, 'bonus': 68, 'mult': 1.0, 'cp': 1},
    'evis_cout': 35, 'evis_base': (60, 180), 'evis_par_cp': 189,
    'refund': 0.80, 'snd': True, 'snd_cp': 3, 'snd_haste': 1.30, 'snd_duree_facteur': 1.45,
}
# Tables effectives (après toucher et expertise), pas des caps Forever validés.
BOSS = {
    'duree': 180, 'armure_effective': 2500, 'nature': 1.0, 'toucher_poison': 0.90,
    'blanc': {'rate': 0.19, 'esquive': 0.03, 'parade': 0, 'glancing': 0.40, 'crit': 0.25},
    'jaune': {'rate': 0.0, 'esquive': 0.03, 'parade': 0, 'crit': 0.25},
    'glancing_facteur': 0.85,
}

SANS_SET = deepcopy(ROGUE)
SANS_SET['t05'] = 0
BOSS_IMMUNISE = deepcopy(BOSS)
BOSS_IMMUNISE['nature'] = 0
