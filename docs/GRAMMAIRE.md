# InfoMini — Définition du langage et grammaire formelle

> Tous les mots-clés sont définis dans `algomini/config.py` : modifiez-les pour obtenir **votre** langage.

## 1. Vocabulaire (analyse lexicale)

| Token | Motif (expression régulière) | Exemples |
|---|---|---|
| `MOT_CLE` | `var entier reel booleen chaine read write si sinon tantque vrai faux et ou non` | `si`, `tantque` |
| `ID` | `[A-Za-z_][A-Za-z0-9_]*` (sauf mots-clés) | `x`, `total_1` |
| `ENTIER` | `[0-9]+` | `42` |
| `REEL` | `[0-9]+\.[0-9]+` | `3.14` |
| `CHAINE` | `"([^"\\\n]\|\\.)*"` | `"bonjour"` |
| `OPERATEUR` | `== != <= >= + - * / % = < >` | |
| `SEPARATEUR` | `( ) { } ; , :` | |
| `COMMENTAIRE` | `//[^\n]*` et `/* ... */` (ignorés par le parser) | |

Règles : espaces, tabulations et retours à la ligne sont ignorés ; les opérateurs composés
(`==`, `<=`…) sont reconnus avant les simples (règle du plus long lexème) ; `REEL` est testé avant `ENTIER`.

**Erreurs lexicales** : caractère inconnu, chaîne non fermée, commentaire `/*` non fermé.

## 2. Types, opérateurs, priorités

* Types : `entier`, `reel`, `booleen`, `chaine`. Conversion implicite autorisée : **entier → reel** uniquement.
* Priorité (de la plus faible à la plus forte) :
  `ou` < `et` < `== !=` < `< <= > >=` < `+ -` < `* / %` < unaires (`-`, `non`).
* `+` : numérique, ou concaténation `chaine + chaine`. `/` entre deux entiers = division entière. `%` : deux entiers.

## 3. Grammaire (EBNF) — celle implémentée dans `parser.py`

```
programme    → { instruction } EOF
instruction  → declaration | affectation | lecture | ecriture | condition | boucle | bloc

declaration  → "var" ID ":" type [ "=" expression ] ";"
type         → "entier" | "reel" | "booleen" | "chaine"
affectation  → ID "=" expression ";"
lecture      → "read" "(" ID ")" ";"
ecriture     → "write" "(" expression { "," expression } ")" ";"
condition    → "si" "(" expression ")" bloc [ "sinon" ( condition | bloc ) ]
boucle       → "tantque" "(" expression ")" bloc
bloc         → "{" { instruction } "}"

expression   → ou
ou           → et { "ou" et }
et           → egalite { "et" egalite }
egalite      → comparaison { ( "==" | "!=" ) comparaison }
comparaison  → addition { ( "<" | "<=" | ">" | ">=" ) addition }
addition     → terme { ( "+" | "-" ) terme }
terme        → unaire { ( "*" | "/" | "%" ) unaire }
unaire       → ( "-" | "non" ) unaire | primaire
primaire     → ENTIER | REEL | CHAINE | "vrai" | "faux" | ID | "(" expression ")"
```

### Lien avec la forme LL(1) du TP 02

Les répétitions `{ ... }` sont l'écriture compacte de la suppression de la récursivité gauche. Par exemple :

```
addition  → terme addition'                 E  → T E'
addition' → ( "+" | "-" ) terme addition' | ε        E' → + T E' | - T E' | ε
terme     → unaire terme'                   T  → F T'
terme'    → ( "*" | "/" | "%" ) unaire terme' | ε    T' → * F T' | / F T' | ε
```

### Pourquoi la grammaire est LL(1) (un seul token suffit pour choisir)

| Choix à faire | Token qui décide |
|---|---|
| `instruction` | `var` / `read` / `write` / `si` / `tantque` / `ID` (affectation) / `{` |
| `[ "=" expression ]` dans `declaration` | `=` présent ou non (sinon `;`) |
| `[ "sinon" … ]` | `sinon` présent ou non |
| `sinon ( condition \| bloc )` | `si` ou `{` |
| `{ op … }` dans les expressions | l'opérateur courant ; sinon ε (FOLLOW : `) ; , ] }` …) |
| `primaire` | `ENTIER` / `REEL` / `CHAINE` / `vrai` / `faux` / `ID` / `(` |

Les accolades de `bloc` sont obligatoires : il n'y a donc **pas** d'ambiguïté du « sinon pendant » (dangling else).

## 4. Règles sémantiques vérifiées

| Règle | Exemple d'erreur |
|---|---|
| Variable utilisée/affectée/lue doit être déclarée | `total = 1;` sans `var total` |
| Pas de double déclaration dans la même portée (chaque bloc `{ }` a sa portée) | `var x : entier; var x : reel;` |
| Type de la valeur compatible avec la variable | `x = "abc";` avec `x : entier` |
| La condition de `si` / `tantque` est `booleen` | `si (x) {…}` avec `x : entier` |
| Opérandes valides pour chaque opérateur | `"a" + 1`, `vrai + faux`, `2.5 % 2`, `non 5` |
| Pas de division par zéro littérale | `10 / 0` |
| *(avertissement)* variable utilisée avant d'avoir reçu une valeur | `var y : entier; write(y);` |

## 5. Récupération d'erreurs

* Chaque phase signale **toutes** ses erreurs puis la phase suivante est ignorée si elle a échoué.
* Syntaxe : mode panique (on saute jusqu'à `;`, `}` ou un mot-clé d'instruction) + insertion virtuelle d'un `;` oublié en fin de ligne.
* Sémantique : un type inconnu (erreur déjà signalée) ne provoque pas d'erreurs en cascade.