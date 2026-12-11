"""Interface locale : HTML généré par Python, aucune dépendance externe."""
from copy import deepcopy
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import math
import os
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context, freeze_support
from time import perf_counter
import webbrowser
from threading import Timer

from moteur import comparer
from profils import ROGUE, BOSS
import web_opt
import jobs
import json

RACINE = Path(__file__).resolve().parent

# Un champ = (clé, libellé, défaut, minimum, maximum, pas).
CHAMPS_ROGUE = [
    ('ap', 'Puissance d’attaque (hors bonus T0)', 900, 0, 10000, 1),
    ('haste', 'Hâte hors Slice and Dice (%)', 0, 0, 200, 1),
    ('crit', 'Critique mêlée effectif (%)', 25, 0, 100, 0.1),
    ('miss_blanc', 'Ratés blancs effectifs (%)', 19, 0, 100, 0.1),
    ('miss_jaune', 'Ratés jaunes effectifs (%)', 0, 0, 100, 0.1),
    ('dodge', 'Esquive effective (%)', 3, 0, 100, 0.1),
    ('hit_poison', 'Toucher des poisons (%)', 90, 0, 100, 0.1),
    ('oh', 'Dégâts main gauche (%)', 100, 0, 100, 1),
    ('energie', 'Énergie maximale', 100, 60, 200, 1),
    ('t0', 'Pièces Shadowcraft (T0)', 0, 0, 8, 1),
    ('t05', 'Pièces Darkmantle (T0.5)', 4, 0, 8, 1),
    ('ppm', 'Taux PPM du set', 0.8, 0, 10, 0.01),
    ('chance', 'Chance fixe alternative (%)', 2, 0, 100, 0.1),
    ('snd_cp', 'CP pour Slice and Dice', 3, 0, 5, 1),
]
CHAMPS_BOSS = [
    ('duree', 'Durée du combat (s)', 180, 10, 600, 1),
    ('armure', 'Armure après debuffs', 2500, 0, 50000, 1),
    ('nature', 'Dégâts Nature conservés (%)', 100, 0, 100, 1),
    ('parade', 'Parade (%) — 0 de dos', 0, 0, 100, 0.1),
    ('glancing', 'Coups blancs glancing (%)', 40, 0, 100, 0.1),
    ('glancing_degats', 'Dégâts glancing conservés (%)', 85, 0, 100, 1),
]


def champs_arme(main):
    a = ROGUE['armes'][main]
    return [('min', 'Dégâts min.', a['min'], 0, 2000, 1),
            ('max', 'Dégâts max.', a['max'], 0, 2000, 1),
            ('vitesse', 'Vitesse de base (s)', a['vitesse'], 0.5, 5, 0.05)]


def nombre(valeurs, cle, defaut, mini, maxi, pas=1):
    try:
        v = float(valeurs.get(cle, defaut))
    except (ValueError, TypeError):
        raise ValueError(f'Valeur numérique invalide : {cle}')
    if not math.isfinite(v) or not mini <= v <= maxi:
        raise ValueError(f'{cle} doit être entre {mini} et {maxi}.')
    if pas == 1 and not v.is_integer():
        raise ValueError(f'{cle} doit être un entier.')
    return v


def choix(valeurs, cle, defaut, options):
    v = valeurs.get(cle, defaut)
    if v not in options:
        raise ValueError(f'Choix invalide : {cle}')
    return v


def defaut_rogue(prefixe, cle, defaut):
    return 0 if prefixe == 'b' and cle == 't05' else defaut


def profil_rogue(valeurs, prefixe):
    r = deepcopy(ROGUE)
    v = {c: nombre(valeurs, prefixe+'_'+c, defaut_rogue(prefixe, c, d), lo, hi, pas)
         for c, _, d, lo, hi, pas in CHAMPS_ROGUE}
    if v['t0'] + v['t05'] > 8:
        raise ValueError('T0 et T0.5 ne peuvent dépasser 8 pièces au total.')
    r.update(ap=v['ap'], haste=1+v['haste']/100, offhand=v['oh']/100,
             energie_max=v['energie'], t0=int(v['t0']), t05=int(v['t05']),
             set_ppm=v['ppm'], set_chance=v['chance']/100,
             snd=v['snd_cp'] > 0, snd_cp=int(v['snd_cp']))
    r['set_mode'] = choix(valeurs, prefixe+'_mode', 'ppm', ('ppm', 'fixe'))
    r['tick'] = float(choix(valeurs, prefixe+'_tick', '2', ('2', '0.1')))
    for i, a in enumerate(r['armes']):
        p = f'{prefixe}_{i}_'
        for c, _, d, lo, hi, pas in champs_arme(i):
            a[c] = nombre(valeurs, p+c, d, lo, hi, pas)
        if a['min'] > a['max']:
            raise ValueError('Dégâts min. supérieurs aux dégâts max.')
        a['normalisation'] = float(choix(valeurs, p+'type', str(a['normalisation']), ('1.7', '2.4')))
        a['poison'] = choix(valeurs, p+'poison', a['poison'], ('instant', 'deadly', 'aucun'))
    return r, v


def profil_boss(valeurs, prefixe, stats):
    b = deepcopy(BOSS)
    v = {c: nombre(valeurs, prefixe+'_'+c, 0 if prefixe == 'y' and c == 'nature' else d, lo, hi, pas)
         for c, _, d, lo, hi, pas in CHAMPS_BOSS}
    b.update(duree=v['duree'], armure_effective=v['armure'], nature=v['nature']/100,
             toucher_poison=stats['hit_poison']/100, glancing_facteur=v['glancing_degats']/100)
    b['blanc'] = {'rate': stats['miss_blanc']/100, 'esquive': stats['dodge']/100,
                  'parade': v['parade']/100, 'glancing': v['glancing']/100, 'crit': stats['crit']/100}
    b['jaune'] = dict(b['blanc'], rate=stats['miss_jaune']/100, glancing=0)
    for table in (b['blanc'], b['jaune']):
        if sum(v for k, v in table.items() if k != 'crit') > 1.00000001:
            raise ValueError('Ratés + esquives + parades + glancing dépassent 100 %.')
    return b


def calcul_scenario(config):
    # Fonction au niveau du module : nécessaire pour multiprocessing sous Windows.
    r, b, iterations, graine = config
    return comparer(r, b, iterations, graine), b['duree']


def calculer(valeurs):
    iterations = int(nombre(valeurs, 'iterations', 500, 10, 20000))
    graine = int(nombre(valeurs, 'graine', 0, 0, 2147483647))
    coeurs = int(nombre(valeurs, 'coeurs', 0, 0, 4))
    profils = [profil_rogue(valeurs, p) for p in ('a', 'b')]
    configs = [(r, profil_boss(valeurs, p, stats), iterations, graine)
               for p in ('x', 'y') for r, stats in profils]
    coeurs = coeurs or min(4, os.cpu_count() or 1)
    # Un processus par scénario. Les petits calculs évitent le coût de démarrage.
    if coeurs == 1 or iterations < 500:
        return [calcul_scenario(c) for c in configs]
    with ProcessPoolExecutor(max_workers=coeurs, mp_context=get_context('spawn')) as pool:
        return list(pool.map(calcul_scenario, configs))


def champ(valeurs, cle, libelle, defaut, mini, maxi, pas):
    v = escape(str(valeurs.get(cle, defaut)), quote=True)
    return f'<label>{escape(libelle)}<input name="{cle}" type="number" value="{v}" min="{mini}" max="{maxi}" step="{pas}" required></label>'


def select(valeurs, cle, libelle, defaut, options):
    v = valeurs.get(cle, defaut)
    items = ''.join(f'<option value="{k}" {"selected" if v == k else ""}>{escape(n)}</option>' for k, n in options)
    return f'<label>{escape(libelle)}<select name="{cle}">{items}</select></label>'


def carte_rogue(valeurs, p, titre):
    html = ''.join(champ(valeurs, p+'_'+c, n, defaut_rogue(p,c,d), lo, hi, pas)
                   for c,n,d,lo,hi,pas in CHAMPS_ROGUE)
    html += select(valeurs,p+'_mode','Modèle de proc set','ppm',[('ppm','PPM normalisé'),('fixe','Chance fixe')])
    html += select(valeurs,p+'_tick','Tick énergie (hypothèse)','2',[('2','20 énergie / 2 s'),('0.1','1 énergie / 0,1 s')])
    armes = ''
    for i, a in enumerate(ROGUE['armes']):
        pre = f'{p}_{i}_'
        h = ''.join(champ(valeurs,pre+c,n,d,lo,hi,pas) for c,n,d,lo,hi,pas in champs_arme(i))
        h += select(valeurs,pre+'type','Normalisation',str(a['normalisation']),[('1.7','Dague (1,7)'),('2.4','Autre 1M (2,4)')])
        h += select(valeurs,pre+'poison','Poison',a['poison'],[('instant','Instant Poison'),('deadly','Deadly Poison'),('aucun','Aucun')])
        armes += f'<h3>{["Main droite", "Main gauche"][i]}</h3><div class="fields">{h}</div>'
    return f'<section class="panel"><h2>{titre}</h2><p class="muted">Sinister Strike · Eviscerate · Slice and Dice</p><div class="fields">{html}</div>{armes}</section>'


def carte_boss(valeurs, p, titre):
    h = ''.join(champ(valeurs,p+'_'+c,n,0 if p=='y' and c=='nature' else d,lo,hi,pas)
                for c,n,d,lo,hi,pas in CHAMPS_BOSS)
    return f'<section class="panel"><h2>{titre}</h2><div class="fields">{h}</div></section>'


def resultats_html(resultats, secondes=None):
    if not resultats:
        return '<section class="panel empty">Lance une simulation pour comparer les quatre scénarios.</section>'
    n = resultats[0][0]['iterations']
    temps = f' · {secondes:.2f} s de calcul' if secondes is not None else ''
    resume = f'<p class="muted">{n:,} combats par scénario · {4*n:,} au total{temps}. IC95 : incertitude sur le DPS moyen, pas sur les règles du jeu.</p>'
    h = ''
    for i in (0, 2):
        a, b = resultats[i][0], resultats[i+1][0]
        titre = 'Boss '+str(i//2+1)
        delta = (b['dps']/a['dps']-1)*100 if a['dps'] else None
        diff = f'{delta:+.2f} %' if delta is not None else 'n/a (A = 0)'
        h += f'<section class="panel"><h2>{titre} <span class="tag">B vs A : {diff}</span></h2><div class="scores">'
        for nom, r in [('A',a),('B',b)]:
            h += f'<div><small>Profil {nom}</small><strong>{r["dps"]:.2f} <small>DPS</small></strong><span>IC95 moyen : ± {r["marge_95"]:.2f} DPS</span><span>σ combat : {r["ecart_type"]:.2f} DPS</span><span>Min / max : {r["dps_min"]:.1f} / {r["dps_max"]:.1f}</span></div>'
        h += '</div><table><thead><tr><th>Source / indicateur</th><th>A</th><th>B</th></tr></thead><tbody>'
        maximum = max(a['dps'],b['dps'],1)
        for s in sorted(set(a['dps_sources']) | set(b['dps_sources'])):
            x,y = (r['dps_sources'].get(s,0) for r in (a,b))
            h += f'<tr><td>{escape(s)} (DPS)</td><td>{x:.2f}<div class="bar" style="width:{100*x/maximum:.2f}%"></div></td><td>{y:.2f}<div class="bar alt" style="width:{100*y/maximum:.2f}%"></div></td></tr>'
        for cle, nom in [('set_procs','Procs T0/T0.5'),('set_energie_brut','Énergie set brute'),('set_energie_utile','Énergie set utile'),('energie_perdue','Énergie totale perdue au cap'),('snd_secondes','Slice and Dice (%)')]:
            facteur = 100/resultats[i][1] if cle=='snd_secondes' else 1
            h += f'<tr><td>{nom}</td><td>{a["stats"].get(cle,0)*facteur:.2f}</td><td>{b["stats"].get(cle,0)*facteur:.2f}</td></tr>'
        h += '</tbody></table></section>'
    return resume+'<div class="grid">'+h+'</div>'


def page(valeurs=None, resultats=None, erreur='', secondes=None):
    valeurs = valeurs or {}
    message = f'<p class="error" role="alert">{escape(erreur)}</p>' if erreur else ''
    return f'''<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Elitist Jerks Rogue</title><link rel="stylesheet" href="/style.css"></head><body><main>
<header><div class="eyebrow">WOW FOREVER / THEORYCRAFT LOCAL</div><h1>Elitist Jerks <span>Rogue</span></h1><p>Comparer le stuff, les procs et les rencontres.</p><p><a href="/optimiseur">Ouvrir l’optimiseur de builds dagues</a></p><span class="tag">Prototype v0.6</span></header>
<aside>Modèle expérimental : profils fictifs, rotation Combat simplifiée. Pas de BiS ni de DPS validé en jeu. L’optimiseur propose les trois spécialisations et le catalogue d’objets. Les pourcentages de combat saisis sont déjà effectifs, après toucher/expertise.</aside>
{message}<h2 class="section-title" id="resultats">Résultats</h2>{resultats_html(resultats, secondes)}
<form action="/simulate#resultats" method="post"><div class="section-head"><h2>Configurations</h2><a href="/">Réinitialiser</a></div><div class="grid">{carte_rogue(valeurs,'a','Profil A · référence')}{carte_rogue(valeurs,'b','Profil B · comparaison')}</div>
<h2 class="section-title">Rencontres</h2><div class="grid">{carte_boss(valeurs,'x','Boss 1 · standard')}{carte_boss(valeurs,'y','Boss 2 · personnalisable')}</div>
<div class="run panel">{champ(valeurs,'iterations','Combats par scénario',500,10,20000,1)}{champ(valeurs,'graine','Graine de départ',0,0,2147483647,1)}{select(valeurs,'coeurs','Processus CPU','0',[('0','Auto (max. 4)'),('1','1 — séquentiel'),('2','2'),('3','3'),('4','4')])}<button type="submit">Lancer la comparaison</button><small>4 scénarios · graines reproductibles · jusqu’à 80 000 combats</small></div></form>
<footer>Python standard · calcul local · aucune donnée envoyée à Internet</footer></main></body></html>'''


class Serveur(BaseHTTPRequestHandler):
    def envoyer(self, contenu, type_mime='text/html; charset=utf-8', statut=200):
        data = contenu.encode('utf-8') if isinstance(contenu, str) else contenu
        self.send_response(statut)
        self.send_header('Content-Type', type_mime)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    def json(self, data, statut=200):
        self.envoyer(json.dumps(data,ensure_ascii=False), 'application/json; charset=utf-8',statut)

    def autorise(self):
        # Interface locale uniquement ; refuser les requêtes de sites tiers.
        return (self.headers.get('Host') in ('127.0.0.1:8765','localhost:8765')
                and self.headers.get('Origin') in (None,'http://127.0.0.1:8765','http://localhost:8765'))

    def do_GET(self):
        if not self.autorise():
            self.send_error(403)
            return
        url=urlsplit(self.path)
        ident=parse_qs(url.query).get('id',[''])[-1]
        try:
            if url.path == '/':
                self.envoyer(page())
            elif url.path == '/optimiseur':
                self.envoyer(web_opt.page())
            elif url.path == '/optimiseur/statut':
                self.json(jobs.statut(ident))
            elif url.path == '/optimiseur/resultat':
                v,r=jobs.resultat(ident)
                self.envoyer(web_opt.page(v,r))
            elif url.path in ('/style.css','/jobs.js'):
                mime='text/css' if url.path.endswith('.css') else 'application/javascript'
                self.envoyer((RACINE/'web'/url.path[1:]).read_bytes(),mime+'; charset=utf-8')
            else:
                self.send_error(404)
        except ValueError as exc:
            self.json({'erreur':str(exc)},400)

    def do_POST(self):
        if not self.autorise():
            self.send_error(403)
            return
        route=urlsplit(self.path).path
        if route not in ('/simulate','/optimiseur','/optimiseur/demarrer','/optimiseur/arreter'):
            self.send_error(404)
            return
        valeurs={}
        try:
            if self.headers.get_content_type() != 'application/x-www-form-urlencoded':
                raise ValueError('Format de formulaire invalide.')
            taille=int(self.headers.get('Content-Length','0'))
            if not 0 < taille <= 64000:
                raise ValueError('Taille de formulaire invalide.')
            champs=parse_qs(self.rfile.read(taille).decode('utf-8'),max_num_fields=2000)
            if route=='/optimiseur/demarrer':
                self.json({'id':jobs.demarrer(champs,web_opt.calcul)},202)
                return
            if route=='/optimiseur/arreter':
                jobs.arreter(champs.get('id',[''])[-1])
                self.json({'ok':True})
                return
            if route=='/optimiseur':
                valeurs=champs
                self.envoyer(web_opt.page(valeurs,web_opt.calcul(valeurs)))
                return
            valeurs={k:v[-1] for k,v in champs.items()}
            debut=perf_counter()
            resultats=calculer(valeurs)
            self.envoyer(page(valeurs,resultats,secondes=perf_counter()-debut))
        except ValueError as exc:
            if route in ('/optimiseur/demarrer','/optimiseur/arreter'):
                self.json({'erreur':str(exc)},400)
            else:
                html=web_opt.page(valeurs,erreur=str(exc)) if route=='/optimiseur' else page(valeurs,erreur=str(exc))
                self.envoyer(html,statut=400)


def lancer():
    adresse = 'http://127.0.0.1:8765/optimiseur'
    with ThreadingHTTPServer(('127.0.0.1',8765), Serveur) as serveur:
        print('Interface locale : '+adresse+' (Ctrl+C pour quitter)')
        Timer(0.5, lambda: webbrowser.open(adresse)).start()
        try:
            serveur.serve_forever()
        except KeyboardInterrupt:
            print('Serveur arrêté.')


if __name__ == '__main__':
    freeze_support()
    lancer()
