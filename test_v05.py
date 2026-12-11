import unittest
from copy import deepcopy
from talents import ARBRES, PRESETS, valider, appliquer_talents
from moteur import simuler, comparer
from profils import ROGUE, BOSS
import web_opt
from optimiseur import generer

class TestsV05(unittest.TestCase):
    def setUp(self):
        self.b=deepcopy(BOSS)
        self.b.update(duree=120, blanc={}, jaune={})

    def test_trois_builds_legaux(self):
        self.assertEqual(sum(map(len,ARBRES.values())),54)
        for nom,rangs in PRESETS.items():
            with self.subTest(nom=nom):
                self.assertEqual(sum(rangs.values()),51)
                valider(rangs)

    def test_prerequis_et_rangs(self):
        for mauvais in ({'Malice':6},{'Mutilate':1},{'Hemorrhage':1}):
            with self.assertRaises(ValueError):
                valider(mauvais,complet=False)

    def test_moteur_trois_specs(self):
        for nom,rangs in PRESETS.items():
            with self.subTest(nom=nom):
                r,b=appliquer_talents(ROGUE,self.b,rangs)
                r.update(rupture=True)
                for graine in range(5):
                    a=simuler(r,b,graine)
                    self.assertEqual(a,simuler(r,b,graine))
                    self.assertGreater(a['dps'],0)
                    s=a['stats']
                    self.assertGreater(s.get('Shank_casts',0),0)
                    self.assertGreater(s.get(r['builder']['nom']+'_casts',0),0)
                    self.assertAlmostEqual(r['energie_max']+sum(x for k,x in s.items() if k.endswith('_utile'))-s['energie_depensee'],s['energie_finale'])
                    self.assertTrue(0<=s['energie_finale']<=r['energie_max'])

    def test_immunite_et_position(self):
        r,b=appliquer_talents(ROGUE,self.b,PRESETS['combat'])
        b.update(nature=0,dos=False)
        a=simuler(r,b,42)
        self.assertEqual(a['degats'].get('Instant Poison',0)+a['degats'].get('Deadly Poison',0),0)
        self.assertEqual(a['stats'].get('Backstab_casts',0),0)
        self.assertGreater(a['stats'].get('Sinister Strike_casts',0),0)

    def test_interface(self):
        html=web_opt.page()
        for mot in ('talent_Malice','gear-search','Mutilate','save-config','set_ppm','talent-total'):
            self.assertIn(mot,html)

    def test_catalogue_et_optimiseur(self):
        # Lancer le vrai calcul de formulaire, pas seulement le rendu HTML.
        res,hist,total,rejetes,temps=web_opt.calcul({
          'limite':['6'],'coeurs':['1'],'n1':['10'],'n2':['10'],'n3':['10'],
          'k1':['6'],'k2':['3'],'duree':['30'],
          'specs':['combat','assassination','subtlety'],'rotation':['3'],
          'refresh':['0'],'bleeds':['0']})
        self.assertTrue(res)
        self.assertEqual(len(hist),3)
        self.assertGreater(res[0]['resultat']['dps'],0)
        self.assertEqual(sum(res[0]['rogue']['talents'].values()),51)
        self.assertIn('reload-build',web_opt.page(r=(res,hist,total,rejetes,temps)))

if __name__=='__main__':
    unittest.main()
