"""Régressions v0.5 : vérification du modèle, pas des logs live."""
import unittest
from copy import deepcopy
from unittest.mock import patch
from moteur import simuler, comparer, configurer_builder
from profils import ROGUE, BOSS
from optimiseur import generer
from web_app import profil_rogue
from web_opt import page, calcul


class TestsV05(unittest.TestCase):
    def config(self, duree=0.1):
        r, b = deepcopy(ROGUE), deepcopy(BOSS)
        r.update(ap=0, snd=False, t0=0, t05=0, offhand=1)
        for arme in r['armes']:
            arme.update(min=10, max=10, vitesse=1.5, normalisation=1.7, poison='aucun')
        configurer_builder(r, 'Mutilate')
        r['mutilate_mode'] = 'independant'
        b.update(duree=duree, armure_effective=0, blanc={}, jaune={}, toucher_poison=1)
        return r, b

    def test_deux_frappes_un_cast(self):
        r, b = self.config()
        x = simuler(r,b)
        self.assertEqual(x['degats'], {'Mutilate MH':98, 'Mutilate OH':98})
        self.assertEqual(x['stats']['Mutilate_casts'],1)
        self.assertEqual(x['stats']['cp_finaux'],2)
        self.assertEqual(x['stats']['energie_depensee'],60)
        self.assertEqual(x['stats']['energie_finale'],40)

    def test_offhand(self):
        r,b = self.config()
        r['offhand']=0.5
        self.assertEqual(simuler(r,b)['degats']['Mutilate OH'],49)

    def test_double_crit_destin_scelle(self):
        r,b = self.config()
        b['jaune']={'crit':1}
        r['mutilate_talents']={'seal_fate':3,'lethality':2,'opportunity':5}
        x=simuler(r,b)
        self.assertEqual(x['stats']['seal_fate_procs'],1)
        self.assertEqual(x['stats']['cp_finaux'],3)
        self.assertAlmostEqual(x['degats']['Mutilate MH'],98*1.2*2.2)

    def test_echecs(self):
        r,b=self.config()
        b['jaune']={'rate':1}
        x=simuler(r,b)
        self.assertEqual(x['dps'],0)
        self.assertEqual(x['stats']['cp_finaux'],0)
        self.assertEqual(x['stats']['refund_brut'],48)
        self.assertEqual(x['stats']['energie_finale'],88)
        b['jaune']={}
        with patch('moteur.jet_melee',side_effect=['normal','rate']):
            x=simuler(r,b)
        self.assertEqual(x['stats']['cp_finaux'],2)
        self.assertEqual(x['stats'].get('refund_brut',0),0)
        self.assertNotIn('Mutilate OH',x['degats'])

    def test_poison_persistant(self):
        r,b=self.config(20)
        r['chance_poison']={'deadly':1,'instant':1}
        r['armes'][0]['poison']='deadly'
        x=simuler(r,b)
        s=x['stats']
        self.assertGreater(s['Mutilate_poisoned_casts'],0)
        self.assertLess(s['Mutilate_poisoned_casts'],s['Mutilate_casts'])
        self.assertAlmostEqual(x['degats']['Mutilate MH'],
                               98*(s['Mutilate_casts']+0.5*s['Mutilate_poisoned_casts']))
        r['armes'][0]['poison']='instant'
        self.assertEqual(simuler(r,b)['stats'].get('Mutilate_poisoned_casts',0),0)
        r['armes'][0]['poison']='deadly'
        b['nature']=0
        self.assertEqual(simuler(r,b)['stats'].get('Mutilate_poisoned_casts',0),0)

    def test_validation(self):
        r,b=self.config()
        r['armes'][1]['normalisation']=2.4
        with self.assertRaises(ValueError):
            simuler(r,b)
        r,b=self.config()
        r['mutilate_talents']={'seal_fate':4}
        with self.assertRaises(ValueError):
            simuler(r,b)

    def test_raciaux(self):
        r,b=self.config()
        r['ap']=140
        base=simuler(r,b)
        r['race']='orc'
        orc=simuler(r,b)
        self.assertAlmostEqual(orc['degats']['Mutilate MH']-base['degats']['Mutilate MH'],1.7)
        self.assertEqual(orc['stats']['racial_uses'],1)
        r,b=self.config(181)
        for race, uptime in [('orc',30),('troll',16)]:
            r['race']=race
            x=simuler(r,b,42)['stats']
            self.assertEqual(x['racial_uses'],2)
            self.assertEqual(x['racial_secondes'],uptime)
            self.assertAlmostEqual(r['energie_max']+sum(v for k,v in x.items() if k.endswith('_utile'))-x['energie_depensee'],x['energie_finale'])

    def test_troll_swing(self):
        r,b=self.config(15)
        r['builder']['cout']=1000
        base=simuler(r,b)
        r['race']='troll'
        x=simuler(r,b)
        self.assertGreater(x['degats']['MH'],base['degats']['MH'])

    def test_recherche_et_ui(self):
        builds,total,_=generer({'mh':[12783],'oh':[13368]},ROGUE,BOSS,{},
            rotations=(3,),poisons=(('instant','deadly'),), builders=('Sinister Strike','Mutilate'),
            races=('neutre','orc'))
        self.assertEqual(total,4)
        self.assertEqual({(x['builder'],x['rogue']['race']) for x in builds},
                         {(n,r) for n in ('Sinister Strike','Mutilate') for r in ('neutre','orc')})
        v={'mh':['12783'],'oh':['13368'],'builder':['Mutilate'],'race':['orc'],
           'seal_fate':['3'],'limite':['1'],'n1':['10'],'n2':['10'],'n3':['10'],
           'coeurs':['1'],'duree':['10']}
        result=calcul(v)
        html=page(v,result)
        self.assertIn('Estropier (Assassinat)',html)
        self.assertIn('gear-search',html)
        self.assertIn('Fureur sanguinaire',html)
        self.assertIn('Mutilate MH',html)
        r,_=profil_rogue({'a_builder':'Mutilate','a_0_type':'1.7','a_seal_fate':'3','a_race':'troll'},'a')
        self.assertEqual(r['builder']['nom'],'Mutilate')
        self.assertEqual(r['mutilate_talents']['seal_fate'],3)
        self.assertEqual(r['race'],'troll')

    def test_reproductibilite(self):
        r,b=self.config(30)
        r['race']='troll'
        r['mutilate_talents']={'seal_fate':3}
        self.assertEqual(comparer(r,b,10,42),comparer(r,b,10,42))


if __name__ == '__main__':
    unittest.main()
