import json
import unittest
from copy import deepcopy
from web_builder import arbres, talents_valides, configuration, appliquer_configuration, RACES, DESCRIPTIONS
from web_opt import page, calcul
from profils import ROGUE, BOSS


class TestCharacterBuilder(unittest.TestCase):
    def test_catalogue_talents(self):
        self.assertEqual([len(a['talents']) for a in arbres()], [17,19,18])
        self.assertEqual(len(RACES),9)
        self.assertEqual(set(DESCRIPTIONS),{t['fieldName'] for a in arbres() for t in a['talents']})

    def test_rangs_et_paliers(self):
        self.assertEqual(talents_valides({'malice':5,'ruthlessness':1}),{'malice':5,'ruthlessness':1})
        for rangs in ({'malice':6}, {'malice':True}, {'x':1}, {'ruthlessness':1},
                      {'improvedGouge':3,'remorselessAttacks':2,'ruthlessness':3,'improvedSliceAndDice':2,'lethality':1}):
            with self.assertRaises(ValueError):
                talents_valides(rangs)
        all_max={t['fieldName']:t['maxPoints'] for a in arbres() for t in a['talents']}
        with self.assertRaises(ValueError):
            talents_valides(all_max)

    def test_racial_selection(self):
        v={'builder':['1'],'race':['orc'],'talent_ranks':['{"malice":5}'],'racial_actions':['["Blood Fury"]']}
        c=configuration(v)
        self.assertEqual(c['racial_actions'],['Blood Fury'])
        with self.assertRaises(ValueError):
            configuration(dict(v,race=['human']))
        with self.assertRaises(ValueError):
            configuration(dict(v,talent_ranks=['[]']))

    def test_passifs(self):
        r,b=deepcopy(ROGUE),deepcopy(BOSS)
        buffs={'crit':0,'hit':0,'haste':0}
        c={'race':'gnome','talents':{'malice':5},'racial_actions':['Eureka!']}
        oh,notes=appliquer_configuration(c,r,b,buffs)
        self.assertAlmostEqual(r['energie_max'],ROGUE['energie_max']*1.05)
        self.assertEqual(buffs['crit'],5)
        self.assertEqual(oh,.5)
        self.assertTrue(any('Eureka!' in n for n in notes))
        self.assertEqual(r['character_config'],c)

    def test_page_et_simulation(self):
        v={'builder':['1'],'race':['orc'],'talent_ranks':['{"malice":5}'],
           'racial_actions':['["Blood Fury"]'],'mh':['12783'],'oh':['13368'],
           'limite':['1'],'n1':['10'],'n2':['10'],'n3':['10'],'coeurs':['1'],
           'duree':['10'],'rotation':['3'],'poisons':['id']}
        resultat=calcul(v)
        self.assertEqual(resultat[0][0]['rogue']['character_config']['race'],'orc')
        self.assertEqual(resultat[0][0]['oh'],.5)
        h=page(v,resultat)
        for token in ('Character Builder','cb-dialog','cb-talent-view','Blood Fury','5/0/0','EN ATTENTE'):
            self.assertIn(token,h)

if __name__=='__main__':
    unittest.main()
