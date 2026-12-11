import unittest
from threading import Event, Thread
from time import sleep, monotonic
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
import jobs
from web_app import Serveur
from web_opt import page

def attendre(ident):
    debut=monotonic()
    while monotonic()-debut<10:
        s=jobs.statut(ident)
        if s['etat'] not in ('running','stopping'): return s
        sleep(.02)
    raise AssertionError('Recherche non terminée')

class TestsJobs(unittest.TestCase):
    def test_progression_resultat(self):
        def calcul(v,progress):
            progress(1,1,1,10)
            return v
        ident=jobs.demarrer({'test':1},calcul)
        self.assertEqual(attendre(ident)['etat'],'done')
        self.assertEqual(jobs.resultat(ident),({'test':1},{'test':1}))

    def test_interruption(self):
        pret=Event()
        relache=Event()
        def calcul(v,progress):
            pret.set()
            relache.wait(5)
            progress(1,1,2,10)
            return v
        ident=jobs.demarrer({},calcul)
        self.assertTrue(pret.wait(5))
        try:
            with self.assertRaises(ValueError): jobs.demarrer({},calcul)
            jobs.arreter(ident)
        finally:
            relache.set()
        self.assertEqual(attendre(ident)['etat'],'cancelled')

    def test_routes_http(self):
        server=ThreadingHTTPServer(('127.0.0.1',0),Serveur)
        port=server.server_address[1]
        th=Thread(target=server.serve_forever,daemon=True)
        th.start()
        def requete(method,path,body=None,host='127.0.0.1:8765'):
            h=HTTPConnection('127.0.0.1',port,timeout=10)
            try:
                h.request(method,path,body=body,headers={'Host':host,'Content-Type':'application/x-www-form-urlencoded'})
                r=h.getresponse()
                return r.status,r.read().decode('utf-8')
            finally: h.close()
        try:
            code,html=requete('GET','/optimiseur')
            self.assertEqual(code,200)
            self.assertIn('job-panel',html)
            self.assertEqual(requete('GET','/jobs.js')[0],200)
            self.assertEqual(requete('GET','/optimiseur',host='other.example')[0],403)
            code,body=requete('POST','/optimiseur/demarrer','limite=2&n1=10&n2=10&n3=10&k1=2&k2=1&coeurs=1&duree=10')
            self.assertEqual(code,202)
            ident=json.loads(body)['id']
            self.assertEqual(attendre(ident)['etat'],'done')
            self.assertEqual(requete('GET','/optimiseur/statut?id='+ident)[0],200)
            code,html=requete('GET','/optimiseur/resultat?id='+ident)
            self.assertEqual(code,200)
            self.assertIn('Classement expérimental',html)
        finally:
            server.shutdown()
            server.server_close()
            th.join(5)

if __name__=='__main__': unittest.main()
