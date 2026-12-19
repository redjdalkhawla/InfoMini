# InfoMini — un mini-langage et son compilateur simplifié

Projet du module **Compilation (L3)** : conception d'un langage de programmation, puis analyse
**lexicale**, **syntaxique** (descente récursive) et **sémantique** de ses programmes, avec une
application interactive (éditeur + bouton *Analyser* + tokens + résultats + panneau d'erreurs).

```
programme InfoMini ──► [Lexer] ──► tokens ──► [Parser] ──► AST ──► [Sémantique] ──► erreurs / table des symboles
```

## Structure

```
infomini/
├── infomini/
│   ├── config.py       # tous les mots du langage (à personnaliser !)
│   ├── lexer.py        # analyse lexicale  (regex, positions ligne/colonne)
│   ├── parser.py       # analyse syntaxique par descente récursive + AST
│   ├── semantic.py     # table des symboles, portées, vérification des types
│   ├── compiler.py     # enchaîne les 3 phases
│   └── __main__.py     # ligne de commande
├── gui_tk.py           # interface Tkinter (bureau)
├── app_web.py          # interface web Flask (utilisée par Docker)
├── examples/           # programmes valides et invalides (.mini)
├── tests/              # tests automatiques (unittest)
├── docs/GRAMMAIRE.md   # définition du langage + grammaire formelle
├── docs/RESULTATS_TESTS.txt
├── Dockerfile  requirements.txt  .gitignore  .dockerignore
```

## Le langage en un coup d'œil

```
var n : entier;
var somme : entier = 0;
read(n);
tantque (n > 0) {
    somme = somme + n;
    n = n - 1;
}
si (somme > 10 et non (somme == 15)) { write("grand : ", somme); }
sinon { write("petit"); }
```

Types : `entier`, `reel`, `booleen`, `chaine`. Voir **docs/GRAMMAIRE.md** pour la grammaire complète.

## Installation

Python 3.8+ requis.

```bash
python -m venv .venv
# Windows : .venv\Scripts\activate        Linux/macOS : source .venv/bin/activate
pip install -r requirements.txt           # uniquement Flask (pour la version web)
```

## Lancer l'application

| Mode | Commande | Remarque |
|---|---|---|
| **Fenêtre Tkinter** | `python gui_tk.py` | Tkinter est fourni avec Python (Linux : `sudo apt install python3-tk`) |
| **Web (Flask)** | `python app_web.py` puis http://127.0.0.1:5000 | |
| **Ligne de commande** | `python -m infomini examples/04_erreur_semantique.mini` | |

Dans les deux interfaces : écrire le programme (ou choisir un exemple) puis **Analyser** (F5 / Ctrl+Entrée).
Les erreurs sont listées dans l'onglet **Erreurs** ; cliquer sur une erreur place le curseur à la bonne ligne.

## Docker

```bash
docker build -t infomini .
docker run --rm -p 5000:5000 infomini
# puis ouvrir http://localhost:5000
```

Le conteneur exécute la version **web** (une fenêtre Tkinter ne peut pas s'afficher depuis un conteneur).

## Tests

```bash
python -m unittest discover -v        # 42 tests : valides + erreurs lexicales / syntaxiques / sémantiques
```

Résultats enregistrés dans `docs/RESULTATS_TESTS.txt`.

## Git / GitHub

```bash
git init
git add .
git commit -m "Version initiale : lexer, parser, sémantique, interfaces"
git branch -M main
git remote add origin https://github.com/<votre-compte>/<votre-depot>.git
git push -u origin main
```

Conseil à deux : une branche par fonctionnalité (`git switch -c lexer`, `git switch -c interface`), puis *Pull Request*
sur GitHub. Faites des commits réguliers et lisibles : ils comptent dans la notation.

## Personnaliser VOTRE langage (obligatoire)

Le sujet impose un langage **créé par vous**. Ouvrez `infomini/config.py` et changez le nom et les mots
(`var` → `soit`, `si` → `quand`, `tantque` → `repeter`, …). Tout le reste s'adapte. Pensez aussi à
adapter `examples/`, `tests/` (les programmes de test utilisent les mots actuels) et `docs/GRAMMAIRE.md`.
Idées d'extensions : boucle `pour`, fonctions, tableaux, interprète qui exécute réellement le programme.
