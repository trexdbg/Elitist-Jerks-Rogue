"""Tests déterministes des nouvelles règles et de leur intégration."""
import unittest
from copy import deepcopy
from unittest.mock import patch
from moteur import simuler, comparer, configurer_builder
from profils import ROGUE, BOSS
from web_app import profil_rogue
from web_opt import page, calcul


class TestsV06(unittest.TestCase):
    def config(self, duree=1.1):
        r,b = deepcopy(ROGUE),deepcopy(BOSS)
        r.update(ap=0,snd=False,t0=0,t05=0,offhand=1, instant_base=(100,100))
        r['builder']['cout']=40  # fixture historique pour les tests v0.6
        for a in r['armes']:
            a.update(min=10,max=10,vitesse=3,normalisation=1.7,poison='aucun')
        b.update(duree=duree,armure_effective=0,blanc={},jaune={},toucher_poison=1,nature=1)
        return r,b

    def test_shank(self):
        r,b=self.config()
        r['shank']=True
        x=simuler(r,b)
        s=x['stats']
        self.assertEqual(s['Shank_casts'],1)
        self.assertEqual(x['degats']['Shank'],5)
        self.assertEqual(s['shank_brut'],25)
        self.assertEqual(s['energie_finale'],80)
        self.assertEqual(s['cp_finaux'],1)

    def test_flash_boot_venom(self):
        r,b=self.config()
        r['shank']=True
        r['talents_energie']={'flash':5,'boot':5,'venom':1}
        r['armes'][1]['poison']='instant'
        r['chance_poison']['instant']=1
        x=simuler(r,b)
        s=x['stats']
        self.assertEqual(s['shank_brut'],40)
        self.assertEqual(s['boot_procs'],1)
        self.assertEqual(s['cp_finaux'],3)
        self.assertEqual(s['energie_finale'],95)
        self.assertAlmostEqual(x['degats']['Instant Poison'],130)
        self.assertAlmostEqual(s['venom_secondes'],0.1)

    def test_boot_discount(self):
        r,b=self.config(2.1)
        r.update(shank=True,snd=True,snd_cp=3)
        r['talents_energie']={'boot':5}
        s=simuler(r,b)['stats']
        self.assertEqual(s['boot_charges_depensees'],1)
        self.assertEqual(s['Slice and Dice_casts'],1)
        self.assertEqual(s['energie_depensee'],40+5+15)
        self.assertEqual(s['cp_finaux'],0)

    def test_shank_cooldown(self):
        r,b=self.config(25)
        r['shank']=True
        for rank, cd in ((0,10),(5,8)):
            r['talents_energie']={'flash':rank}
            s=simuler(r,b)['stats']
            self.assertGreaterEqual(s['Shank_casts'],2)
            self.assertLessEqual(s['Shank_casts'],1+int(b['duree']/cd))

    def test_relentless_et_vigueur(self):
        r,b=self.config()
        r['builder']['cp']=5
        r['talents_energie']={'relentless':5,'vigor':2}
        s=simuler(r,b)['stats']
        self.assertEqual(s['energie_initiale'],110)
        self.assertEqual(s['relentless_procs'],1)
        self.assertEqual(s['relentless_brut'],25)
        self.assertEqual(s['cp_depenses'],5)
        self.assertEqual(s['energie_finale'],60)

    def test_poison_critique(self):
        r,b=self.config(0.1)
        r['armes'][0]['poison']='instant'
        r['chance_poison']['instant']=1
        r['crit_poison']=1
        r['talents_energie']={'vile':5}
        x=simuler(r,b)
        self.assertAlmostEqual(x['degats']['Instant Poison'],180)
        self.assertEqual(x['stats']['instant_crits'],1)
        b['nature']=0
        self.assertNotIn('Instant Poison',simuler(r,b)['degats'])

    def test_estropier_commun(self):
        r,b=self.config(0.1)
        configurer_builder(r,'Mutilate')
        with patch('moteur.jet_melee',side_effect=['rate']):
            x=simuler(r,b)
        self.assertEqual(x['stats']['cp_finaux'],0)
        self.assertEqual(x['stats']['refund_brut'],48)
        self.assertEqual(x['dps'],0)
        with patch('moteur.jet_melee',side_effect=['normal','crit','crit']):
            r['mutilate_talents']={'seal_fate':3}
            x=simuler(r,b)
        self.assertEqual(x['stats']['cp_finaux'],3)
        self.assertEqual(x['stats']['seal_fate_procs'],1)
        self.assertEqual(x['degats']['Mutilate MH'],196)
        b['poison_externe']=True
        self.assertEqual(simuler(r,b)['degats']['Mutilate MH'],147)

    def test_energie_et_reproductibilite(self):
        r,b=self.config(180)
        r['shank']=True
        r['talents_energie']={'relentless':5,'venom':1,'vigor':2,'boot':5,'flash':5,'ruthlessness':3}
        for seed in range(10):
            s=simuler(r,b,seed)['stats']
            self.assertAlmostEqual(s['energie_initiale']+sum(v for k,v in s.items() if k.endswith('_utile'))-s['energie_depensee'],s['energie_finale'])
            self.assertLessEqual(s['energie_finale'],110)
            self.assertGreaterEqual(s['energie_finale'],0)
        self.assertEqual(comparer(r,b,5,12),comparer(r,b,5,12))

    def test_interface(self):
        r,_=profil_rogue({'a_shank':'1','a_flash':'5','a_crit_poison':'12'},'a')
        self.assertTrue(r['shank'])
        self.assertEqual(r['talents_energie']['flash'],5)
        self.assertAlmostEqual(r['crit_poison'],.12)
        with self.assertRaises(ValueError):
            calcul({'soumis':['1']})
        v={'mh':['12783'],'oh':['13368'],'shank':['1'],'flash':['5'],'limite':['1'],
           'n1':['10'],'n2':['10'],'n3':['10'],'coeurs':['1'],'duree':['10']}
        x=calcul(v)
        self.assertGreater(x[0][0]['resultat']['stats']['Shank_casts'],0)
        self.assertIn('Surin',page(v,x))


if __name__ == '__main__':
    unittest.main()
