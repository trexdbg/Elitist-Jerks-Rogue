import unittest
from copy import deepcopy
from effets import EFFETS, effets_objet, effet_croise
from equipement import appliquer, objets
from moteur import simuler, comparer
from profils import ROGUE, BOSS
from stat_weights import poids, modifier, STATS
from web_opt import page, calcul

class TestsV06(unittest.TestCase):
    def setUp(self):
        self.r,self.b=deepcopy(ROGUE),deepcopy(BOSS)
        self.r.update(snd=False,t0=0,t05=0,effets=[])
        self.r['builder']['cout']=10000
        self.b.update(duree=120,blanc={},jaune={},toucher_poison=1,fire=1)
        for a in self.r['armes']: a['poison']='aucun'

    def test_effet_equipement(self):
        r,b,notes=appliquer({'mh':12590,'oh':13368,'bijou1':22321,'bijou2':11815},self.r,self.b,{'enchant_mh':1900},1)
        self.assertEqual({e['id'] for e in r['effets']},{12590,22321,11815,20034})
        self.assertEqual(next(e['main'] for e in r['effets'] if e['id']==12590),0)

    def test_proc_degats_et_immunite(self):
        self.r['effets']=[dict(EFFETS[22321],id=22321,ppm=60)]
        normal=simuler(self.r,self.b,7)
        self.assertGreater(normal['degats']['Heart of Wyrmthalak'],0)
        orc=simuler(self.r,dict(self.b,famille='orc'),7)
        self.assertAlmostEqual(orc['degats']['Heart of Wyrmthalak'],3*normal['degats']['Heart of Wyrmthalak'])
        immune=simuler(self.r,dict(self.b,fire=0),7)
        self.assertEqual(immune['degats'].get('Heart of Wyrmthalak',0),0)

    def test_main_felstriker(self):
        self.r['effets']=[dict(EFFETS[12590],id=12590,main=0,ppm=60)]
        self.b.update(duree=10,blanc={'crit':0})
        r=simuler(self.r,self.b,4)
        self.assertGreater(r['stats'].get('OH_crit',0),0)
        self.assertLessEqual(r['stats']['Felstriker_secondes'],10)

    def test_activations_partagees(self):
        self.r['effets']=[dict(id=1,nom='AP1',type='stats',valeur=100,duree=20,cd=120,partage=20),
                         dict(id=2,nom='AP2',type='stats',valeur=100,duree=20,cd=120,partage=20)]
        a=simuler(self.r,dict(self.b,duree=30),4)['stats']
        self.assertEqual(a['AP1_secondes'],20)
        self.assertEqual(a['AP2_secondes'],10)

    def test_extra_non_recursif(self):
        self.r['effets']=[dict(EFFETS[11815],id=11815,chance=1,icd=0)]
        a=simuler(self.r,self.b,1)
        self.assertGreater(a['stats']['Hand of Justice_procs'],0)
        self.assertEqual(a['stats']['Hand of Justice_procs'],a['stats'].get('MH_normal',0)+a['stats'].get('OH_normal',0))

    def test_pause(self):
        a=simuler(self.r,self.b,4)
        b=simuler(self.r,dict(self.b,cycle=30,pause=15),4)
        self.assertEqual(b['stats']['hors_melee_secondes'],60)
        self.assertLess(b['dps'],a['dps'])
        with self.assertRaises(ValueError): simuler(self.r,dict(self.b,cycle=30,pause=30),4)

    def test_ep(self):
        a=poids(self.r,self.b,10,42,20)
        self.assertEqual(len(a),len(STATS))
        self.assertGreater(a[0]['dps'],0)
        self.assertAlmostEqual(a[0]['ep'],1)
        self.assertEqual(a,poids(self.r,self.b,10,42,20))

    def test_windfury_and_stones(self):
        from optimiseur import generer
        r,b,_=appliquer({'mh':12590,'oh':13368},self.r,self.b,{'raid_windfury':1,'wf_chance':100,'wf_icd':0,'stone_mh':1})
        r['effets']=[e for e in r['effets'] if e.get('windfury')]
        b['blanc']={}
        a=simuler(r,b,1)
        self.assertEqual(a['stats']['Windfury Totem_procs'],a['stats'].get('MH_normal',0))
        builds,_,_=generer({'mh':[12590],'oh':[13368]},self.r,self.b,{'stone_mh':1},rotations=(0,),poisons=(('instant','deadly'),),limite=1)
        self.assertEqual(builds[0]['rogue']['armes'][0]['poison'],'instant')
        self.assertEqual(builds[0]['buffs']['stone_mh'],1)

    def test_cleave(self):
        from talents import appliquer_talents, PRESETS
        r,b=appliquer_talents(self.r,self.b,PRESETS['combat'])
        b.update(duree=30,cibles=1)
        x=simuler(r,b,42)
        y=simuler(r,dict(b,cibles=2),42)
        self.assertGreater(y['degats']['Blade Flurry (cible secondaire)'],0)
        self.assertAlmostEqual(y['dps']-x['dps'],y['degats']['Blade Flurry (cible secondaire)']/30)

    def test_interface_ep(self):
        self.assertIn('crusader_ppm',page())
        self.assertIn('ep_n',page())
        res=calcul({'limite':['2'],'coeurs':['1'],'n1':['10'],'n2':['10'],'n3':['10'],
            'k1':['2'],'k2':['1'],'duree':['10'],'ep':['1'],'ep_n':['50'],'cycle':['5'],'pause':['1']})
        self.assertIn('ep',res[0][0])
        self.assertIn('Poids des statistiques',page(r=res))

if __name__=='__main__': unittest.main()
