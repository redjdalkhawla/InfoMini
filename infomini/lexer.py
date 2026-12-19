"""Analyse lexicale : transforme le texte source en liste de tokens.

Même principe que les TP 1 à 5 : une expression régulière par type de token,
l'ordre des motifs est important (le plus long / le plus précis d'abord).
"""
import bisect
import re
from dataclasses import dataclass

from .config import MOTS_CLES
from .diagnostics import Diagnostic


@dataclass
class Token:
    type: str      # MOT_CLE, ID, ENTIER, REEL, CHAINE, OPERATEUR, SEPARATEUR, COMMENTAIRE, EOF
    lexeme: str
    line: int
    col: int


# (nom, motif) : l'ordre compte, le premier motif qui réussit gagne
SPEC = [
    ("COMMENT_BLOC",   r"/\*.*?\*/"),               # /* ... */
    ("COMMENT_OUVERT", r"/\*.*"),                   # /* jamais fermé  -> erreur
    ("COMMENTAIRE",    r"//[^\n]*"),                # // jusqu'à la fin de ligne
    ("CHAINE",         r'"(?:[^"\\\n]|\\.)*"'),     # "texte" avec échappements
    ("CHAINE_OUVERTE", r'"[^\n]*'),                 # " jamais fermé   -> erreur
    ("REEL",           r"\d+\.\d+"),                # avant ENTIER !
    ("ENTIER",         r"\d+"),
    ("ID",             r"[A-Za-z_][A-Za-z0-9_]*"),
    ("OPERATEUR",      r"==|!=|<=|>=|[-+*/%=<>]"),  # composés avant simples
    ("SEPARATEUR",     r"[(){};,:]"),
    ("ESPACE",         r"[ \t\r]+"),
    ("NL",             r"\n"),
    ("ERREUR",         r"."),                       # tout le reste = erreur
]
MASTER = re.compile("|".join(f"(?P<{nom}>{motif})" for nom, motif in SPEC), re.DOTALL)


class Lexer:
    def __init__(self, source):
        self.source = source
        # positions de tous les '\n' : permet de retrouver (ligne, colonne) de n'importe quel index
        self.sauts = [i for i, c in enumerate(source) if c == "\n"]

    def position(self, index):
        k = bisect.bisect_left(self.sauts, index)          # nb de '\n' avant index
        debut_ligne = self.sauts[k - 1] + 1 if k > 0 else 0
        return k + 1, index - debut_ligne + 1               # (ligne, colonne) à partir de 1

    def tokenize(self):
        tokens, erreurs = [], []
        for m in MASTER.finditer(self.source):
            genre, lex = m.lastgroup, m.group()
            ligne, col = self.position(m.start())           # position AVANT consommation

            if genre in ("ESPACE", "NL"):
                continue
            elif genre == "COMMENT_OUVERT":
                erreurs.append(Diagnostic("lexicale", "commentaire '/*' non fermé (il manque '*/')", ligne, col))
            elif genre == "CHAINE_OUVERTE":
                erreurs.append(Diagnostic("lexicale", "chaîne de caractères non fermée (il manque le guillemet fermant)", ligne, col))
            elif genre == "ERREUR":
                erreurs.append(Diagnostic("lexicale", f"caractère inconnu '{lex}'", ligne, col))
            elif genre == "COMMENT_BLOC":
                tokens.append(Token("COMMENTAIRE", lex, ligne, col))
            else:
                if genre == "ID" and lex in MOTS_CLES:      # mot-clé = identificateur réservé
                    genre = "MOT_CLE"
                tokens.append(Token(genre, lex, ligne, col))

        ligne, col = self.position(len(self.source))
        tokens.append(Token("EOF", "", ligne, col))         # marqueur de fin (comme le $)
        return tokens, erreurs
