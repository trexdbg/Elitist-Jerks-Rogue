"""Non-régression v0.7 : talents, saignements, marque, cooldowns et procs."""
import unittest
from copy import deepcopy
from unittest.mock import patch
from moteur import simuler,configurer_builder,comparer
from profils import ROGUE,BOSS
from talents import arbres,valider,appliquer_arbre
from equipement import appliquer
from web_opt import page,calcul

class TestsV07(unittest.TestCase):
    def config(self,duree=1):
        r,b=deepcopy(ROGUE),deepcopy(BOSS)
        r.update(ap=0,snd=False,t0=0,t05=0,offhand=1)
        for a in r['armes']:
            a.update(min=100,max=100,vitesse=3,normalisation=1.7,poison='aucun')
        b.update(duree=duree,armure_effective=0,blanc={},jaune={},nature=1,toucher_poison=1)
        return r,b

    def test_arbre(self):
        self.assertEqual([len(a['talents']) for a in arbres()],[17,19,18])
        for bad in ({'mutilate':1},{'malice':6},{'lethality':1},{'unknown':1}):
            with self.assertRaises(ValueError): valider(bad)
        r,b=self.config()
        appliquer_arbre(r,b,{'malice':5,'ruthlessness':3,'improvedSliceAndDice':3,'precision':0})
        self.assertEqual(r['talents_energie']['malice'],5)
        self.assertAlmostEqual(r['snd_duree_facteur'],1.45)
        self.assertEqual(r['offhand'],.5)
        self.assertIn('tree_mutilate',page())

    def test_backstab_hemo(self):
        for nom,damage in (('Backstab',300),('Hemorrhage',210)):
            r,b=self.config()
            configurer_builder(r,nom)
            self.assertEqual(simuler(r,b)['degats'][nom],damage)

    def test_rupture(self):
        r,b=self.config(20)
        r['builder']['cp']=5
        r['finisher']='Rupture'
        x=simuler(r,b)
        self.assertGreater(x['degats']['Rupture'],0)
        self.assertGreater(x['stats']['rupture_ticks'],0)
        b['armure_effective']=10000
        self.assertEqual(simuler(r,b)['degats']['Rupture'],x['degats']['Rupture'])
        b['saignements']=False
        self.assertNotIn('Rupture',simuler(r,b)['degats'])

    def test_garrote(self):
        r,b=self.config(19)
        r['ouverture']='Garrote'
        x=simuler(r,b)
        self.assertEqual(x['stats']['garrote_ticks'],6)
        self.assertEqual(x['degats']['Garrote'],654)

    def test_mark(self):
        r,b=self.config(10)
        r['builder']['cp']=5
        r['finisher']='Death Mark'
        x=simuler(r,b)
        self.assertGreater(x['degats']['Death Mark'],0)
        self.assertGreaterEqual(x['stats']['mark_paiements'],1)
        b['duree']=5
        self.assertNotIn('Death Mark',simuler(r,b)['degats'])

    def test_cooldowns(self):
        r,b=self.config(40)
        r['talents_combat']={'bladeFlurry':1,'adrenalineRush':1,'coldBlood':1}
        s=simuler(r,b)['stats']
        for k in ('Blade Flurry_casts','Adrenaline Rush_casts','Cold Blood_casts'):
            self.assertEqual(s[k],1)
        self.assertEqual(s['blade_flurry_secondes'],15)

    def test_storm_fel_hoj(self):
        r,b=self.config(10)
        r.update(stormshroud=3,felstriker=[True,False],hoj=True)
        with patch('moteur.random.Random.random',return_value=0):
            x=simuler(r,b)
        for k in ('stormshroud_procs','felstriker_procs','hoj_procs'):
            self.assertGreater(x['stats'][k],0)
        self.assertIn('Hand of Justice',x['degats'])
        self.assertAlmostEqual(x['stats']['stormshroud_brut'],18*x['stats']['stormshroud_procs'])

    def test_races(self):
        r,b=self.config()
        r['race']='gnome'
        x=simuler(r,b)
        self.assertEqual(x['stats']['energie_initiale'],105)
        self.assertEqual(x['stats']['racial_uses'],1)
        r['race']='nain'
        b['creature']='bete'
        self.assertAlmostEqual(simuler(r,b)['degats']['Sinister Strike'],168*1.05)

    def test_ambush_expose_et_rangs(self):
        r,b=self.config()
        self.assertEqual(r['builder']['cout'],45)
        self.assertEqual(r['evis_base'],(60,180))
        r['ouverture']='Ambush'
        self.assertEqual(simuler(r,b)['degats']['Ambush'],540)
        r,b=self.config(20)
        r['builder']['cp']=5
        r['finisher']='Expose Armor'
        b['armure_effective']=2500
        x=simuler(r,b)
        self.assertGreater(x['stats']['expose_secondes'],0)

    def test_enchantement_et_bijou(self):
        r,b=self.config(20)
        r.update(enchants_arme=[1900,803],ap_activables=[
            {'nom':'A','ap':100,'duree':5,'cd':120,'partage':10},
            {'nom':'B','ap':100,'duree':5,'cd':120,'partage':10}])
        with patch('moteur.random.Random.random',return_value=0):
            x=simuler(r,b)
        self.assertGreater(x['stats']['crusader_procs'],0)
        self.assertGreater(x['degats']['Fiery Weapon'],0)
        self.assertEqual(x['stats']['A_uses'],1)
        self.assertEqual(x['stats']['B_uses'],1)
        self.assertEqual(x['stats']['A_secondes'],5)
        self.assertIn('Croisé',page())

    def test_energie(self):
        r,b=self.config(180)
        r.update(shank=True,stormshroud=3,hoj=True,felstriker=[True,False],race='gnome',finisher='Death Mark')
        r['talents_combat']={'bladeFlurry':1,'adrenalineRush':1,'coldBlood':1}
        for seed in range(5):
            s=simuler(r,b,seed)['stats']
            self.assertAlmostEqual(s['energie_initiale']+sum(v for k,v in s.items() if k.endswith('_utile'))-s['energie_depensee'],s['energie_finale'])
        self.assertEqual(comparer(r,b,5,12),comparer(r,b,5,12))

if __name__=='__main__': unittest.main()
