import unittest
from web_app import calculer, page, profil_rogue


class TestsWeb(unittest.TestCase):
    def test_defauts(self):
        r = calculer({'iterations':'10'})
        self.assertEqual(len(r), 4)
        self.assertGreater(r[0][0]['dps'], 0)
        self.assertEqual(r[1][0]['stats'].get('set_procs', 0), 0)
        self.assertEqual(r[2][0]['dps_sources'].get('Instant Poison', 0), 0)
        self.assertIn('Lancer la comparaison', page({}, r))

    def test_parallelisme(self):
        v = {'iterations':'500', 'x_duree':'10', 'y_duree':'10', 'graine':'42'}
        self.assertEqual(calculer(dict(v, coeurs='1')), calculer(dict(v, coeurs='2')))

    def test_validation(self):
        for v in ({'a_0_vitesse':'0'}, {'a_ap':'nan'}, {'a_t0':'8'}, {'x_glancing':'99'}, {'iterations':'0'}, {'iterations':'20001'}, {'graine':'-1'}, {'coeurs':'5'}):
            with self.assertRaises(ValueError):
                calculer(v)

    def test_modification(self):
        r, _ = profil_rogue({'a_mode':'fixe','a_chance':'5','a_0_poison':'aucun'}, 'a')
        self.assertEqual(r['set_mode'], 'fixe')
        self.assertEqual(r['set_chance'], 0.05)
        self.assertEqual(r['armes'][0]['poison'], 'aucun')

    def test_echappement(self):
        self.assertNotIn('<script>', page({'a_ap':'<script>'}, erreur='<script>'))


if __name__ == '__main__':
    unittest.main()
