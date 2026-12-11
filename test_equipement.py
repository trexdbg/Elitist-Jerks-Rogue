import unittest
from copy import deepcopy
from equipement import (appliquer, selectionner, lire, EMPLACEMENTS, objets)
from optimiseur import generer, optimiser
from profils import ROGUE, BOSS


class TestsEquipement(unittest.TestCase):
    def test_catalogue(self):
        unique = {o['id']:o for k in EMPLACEMENTS for o in objets(k)}
        self.assertEqual(len(unique),567)
        self.assertTrue(all(o['quality'] in (3,4) and o['scalingOptions']['0']['ilvl']>50 for o in unique.values()))
        self.assertEqual(len(lire('forever/consumables.json')),434)

    def test_dagues(self):
        r,b,_=appliquer({'mh':12783,'oh':13368},ROGUE,BOSS)
        self.assertEqual(r['ap'],ROGUE['ap']+34)
        self.assertAlmostEqual(b['blanc']['crit'],BOSS['blanc']['crit']+0.01138)
        with self.assertRaises(ValueError):
            selectionner({'mh':18392,'oh':13368})
        with self.assertRaises(ValueError):
            selectionner({'mh':12783,'oh':12783})

    def test_set_et_conso(self):
        ids={'mh':12783,'oh':13368,'tete':226829,'torse':226825,'mains':226828,'taille':226832}
        r,b,_=appliquer(ids,ROGUE,BOSS)
        r2,b2,_=appliquer(ids,ROGUE,BOSS,{'elixir':13452,'food':250072})
        self.assertEqual(r['t05'],4)
        self.assertEqual(r2['ap']-r['ap'],45)
        self.assertAlmostEqual(b2['blanc']['crit']-b['blanc']['crit'],0.035525)
        r3,b3,_=appliquer(ids,ROGUE,BOSS,{'elixir':274273,'zone':616})
        self.assertAlmostEqual(b['blanc']['rate']-b3['blanc']['rate'],0.02)

    def test_recherche(self):
        choix={'mh':[12783,13368],'oh':[12783,13368]}
        b=dict(BOSS,duree=10)
        builds,total,rejetes=generer(choix,ROGUE,b,{},rotations=(3,),limite=100)
        self.assertEqual(total,12)
        self.assertEqual(len(builds),9)
        x,h=optimiser(builds,((3,4),(5,2)),1)
        self.assertEqual(len(x),2)
        self.assertEqual(x,h and optimiser(builds,((3,4),(5,2)),2)[0])
        self.assertGreaterEqual(x[0]['resultat']['dps'],x[1]['resultat']['dps'])

if __name__=='__main__':
    unittest.main()
