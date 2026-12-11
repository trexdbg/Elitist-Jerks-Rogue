# Interface Web locale v0.2

## Installation Windows

Installer Python 3.10 ou plus récent depuis https://www.python.org/downloads/windows/ (cocher Add Python to PATH). Télécharger le dépôt via Code > Download ZIP et extraire l'intégralité, ou cloner avec Git.

Double-cliquer sur lancer.bat. Le navigateur doit ouvrir http://127.0.0.1:8765/. Sinon saisir cette adresse. Garder la console ouverte ; Ctrl+C pour arrêter. Alternative PowerShell : py -3 web_app.py. Si le port est occupé, fermer le serveur déjà lancé. Pas de pip install ni de Node.js.

## Utilisation

Deux profils et deux boss personnalisables, quatre scénarios. Par défaut, A a 4 pièces T0.5, B n'a pas le bonus. Le boss 2 a une immunité Nature fictive. Tous les nombres sont modifiables ; ils ne représentent pas un équipement ni un boss nommé. Les chances saisies sont effectives (après toucher et expertise) et ne se convertissent pas automatiquement depuis les ratings. Les résultats incluent DPS, écart-type, delta B/A, dégâts par source, procs, énergie utile/brute/perdue et uptime Slice and Dice. 500 combats par scénario par défaut (10–2000). Plus d'itérations = calcul plus long. Le formulaire conserve les valeurs au retour, mais pas après fermeture ou réinitialisation.

Le mode PPM et le mode chance fixe sont des hypothèses alternatives. CP = 0 désactive Slice and Dice. La table de coups blancs/jaunes reste partagée entre les mains. Le moteur v0.1 est inchangé : pas de sélecteur de spécialisation complet, de base d'objets réelle, ni d'export des configurations. Voir moteur_v01.md.

## Code

- web_app.py : serveur local, formulaire HTML, validation et appel à comparer() de moteur.py.
- web/style.css : présentation (thème sombre).
- lancer.bat : lance Python dans le bon dossier.
- test_web.py : 4 tests spécifiques.

Tests : python -m unittest -v (11 tests avec le moteur). Tests HTTP locaux GET /, CSS, POST valide et rejet d'un POST invalide réussis. L'environnement de développement n'a pas autorisé une navigation Chromium vers localhost ; test graphique et Windows restent à réaliser. Le serveur écoute uniquement sur 127.0.0.1 ; ne pas exposer ce serveur de développement à Internet.
