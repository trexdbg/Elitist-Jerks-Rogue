"""Une recherche locale à la fois, résultats conservés en mémoire."""
from threading import Lock, Thread, Event
from time import monotonic
from uuid import uuid4
import traceback

_LOCK = Lock()
_JOBS = {}

def demarrer(v, calcul):
    with _LOCK:
        if any(j['etat'] in ('running','stopping') for j in _JOBS.values()):
            raise ValueError('Une recherche est déjà en cours.')
        for ident in list(_JOBS)[:-4]:
            del _JOBS[ident]
        ident=uuid4().hex
        j=dict(etat='running',debut=monotonic(),v=v,stop=Event(),
               etape=0,fait=0,total=1,combats=0,erreur='')
        _JOBS[ident]=j

    def progress(etape,fait,total,combats):
        with _LOCK:
            if j['stop'].is_set():
                raise InterruptedError('Recherche annulée.')
            j.update(etape=etape,fait=fait,total=total,combats=combats)
    def travail():
        try:
            r=calcul(v,progress)
            with _LOCK:
                if j['stop'].is_set(): j['etat']='cancelled'
                else: j.update(etat='done',resultat=r)
        except InterruptedError:
            with _LOCK: j['etat']='cancelled'
        except ValueError as exc:
            with _LOCK: j.update(etat='error',erreur=str(exc))
        except Exception:
            traceback.print_exc()
            with _LOCK: j.update(etat='error',erreur='Erreur interne. Consulter la console Python.')
        finally:
            with _LOCK: j['fin']=monotonic()
    Thread(target=travail,daemon=True,name='rogue-simulation').start()
    return ident

def statut(ident):
    with _LOCK:
        if ident not in _JOBS: raise ValueError('Recherche inconnue ou expirée.')
        j=_JOBS[ident]
        return {k:j[k] for k in ('etat','etape','fait','total','combats','erreur')} | {
            'secondes':round(j.get('fin',monotonic())-j['debut'],1)}

def arreter(ident):
    with _LOCK:
        if ident not in _JOBS: raise ValueError('Recherche inconnue ou expirée.')
        j=_JOBS[ident]
        if j['etat']=='running':
            j['stop'].set()
            j['etat']='stopping'

def resultat(ident):
    with _LOCK:
        j=_JOBS.get(ident)
        if not j or j['etat']!='done': raise ValueError('Résultat indisponible.')
        return j['v'],j['resultat']
