import unittest
from copy import deepcopy
from moteur import chance_ppm, reduction_armure, simuler, comparer
from profils import ROGUE, BOSS, SANS_SET, BOSS_IMMUNISE


class TestsMoteur(unittest.TestCase):
    def test_formules(self):
        self.assertAlmostEqual(chance_ppm(0.8, 1.5), 0.02)
        self.assertAlmostEqual(reduction_armure(5500), 0.5)
        self.assertEqual(reduction_armure(100000), 0.75)

    def test_reproductible(self):
        self.assertEqual(simuler(ROGUE, BOSS, 42), simuler(ROGUE, BOSS, 42))

    def test_sans_set(self):
        self.assertEqual(simuler(SANS_SET, BOSS)['stats'].get('set_procs', 0), 0)

    def test_immunite(self):
        d = simuler(ROGUE, BOSS_IMMUNISE)['degats']
        self.assertEqual(d.get('Instant Poison', 0) + d.get('Deadly Poison', 0), 0)

    def test_energie(self):
        for graine in range(10):
            s = simuler(ROGUE, BOSS, graine)['stats']
            gains = sum(v for k, v in s.items() if k.endswith('_utile'))
            self.assertAlmostEqual(100 + gains - s['energie_depensee'], s['energie_finale'])
            self.assertGreaterEqual(s['energie_finale'], 0)
            self.assertLessEqual(s['energie_finale'], 100)
            self.assertAlmostEqual(s.get('set_energie_brut', 0), s.get('set_procs', 0) * 20)

    def test_coups_rates(self):
        b = deepcopy(BOSS)
        b['blanc'] = b['jaune'] = {'rate': 1}
        r = simuler(ROGUE, b)
        self.assertEqual(r['dps'], 0)
        self.assertEqual(r['stats'].get('set_procs', 0), 0)

    def test_ppm_vitesse(self):
        # Deux armes, coups réussis, pas de hâte, 600 secondes.
        b, r = deepcopy(BOSS), deepcopy(ROGUE)
        b.update(duree=600, blanc={}, jaune={})
        r['snd'] = False
        r['builder']['cout'] = 1000
        for a in r['armes']:
            a['poison'] = 'aucun'
        for vitesse in (1.5, 2.8):
            for a in r['armes']:
                a['vitesse'] = vitesse
            procs = comparer(r, b, 300)['stats']['set_procs']
            self.assertAlmostEqual(procs, 16, delta=1.5)


if __name__ == '__main__':
    unittest.main()
