"""Analyse syntaxique par DESCENTE RÉCURSIVE (même principe que le TP 02, exercice 2).

Une méthode par règle de la grammaire (voir docs/GRAMMAIRE.md).
Les erreurs sont collectées (mode panique) pour pouvoir en signaler plusieurs.
"""
from .config import MOTS, TYPES
from .diagnostics import Diagnostic


class ParseError(Exception):
    def __init__(self, message, ligne, col):
        super().__init__(message)
        self.message, self.line, self.col = message, ligne, col


class Node:
    """Noeud de l'arbre syntaxique abstrait (AST)."""

    def __init__(self, kind, tok, **champs):
        self.kind = kind
        self.line = tok.line
        self.col = tok.col
        self.__dict__.update(champs)


def afficher_ast(noeud, niveau=0):
    """Représentation texte de l'AST (indentée)."""
    marge = "  " * niveau
    simples = [f"{k}={v!r}" for k, v in vars(noeud).items()
               if k not in ("kind", "line", "col") and not k.startswith("pos_")
               and not isinstance(v, (Node, list)) and v is not None]
    lignes = [f"{marge}{noeud.kind} {' '.join(simples)}  @{noeud.line}:{noeud.col}"]
    for cle, v in vars(noeud).items():
        if isinstance(v, Node):
            lignes.append(f"{marge}  {cle}:")
            lignes.append(afficher_ast(v, niveau + 2))
        elif isinstance(v, list) and v:
            lignes.append(f"{marge}  {cle}:")
            lignes.extend(afficher_ast(e, niveau + 2) for e in v)
    return "\n".join(lignes)


DEBUTS_INSTRUCTION = {MOTS[k] for k in ("DECLARER", "LIRE", "ECRIRE", "SI", "TANTQUE")}


class Parser:
    def __init__(self, tokens):
        self.tokens = [t for t in tokens if t.type != "COMMENTAIRE"]   # le parser ignore les commentaires
        self.pos = 0
        self.erreurs = []

    # ---------------------------------------------------------------- utilitaires
    def peek(self):
        return self.tokens[self.pos]

    def advance(self):
        tok = self.tokens[self.pos]
        if tok.type != "EOF":
            self.pos += 1
        return tok

    def at_end(self):
        return self.peek().type == "EOF"

    def is_kw(self, nom):
        t = self.peek()
        return t.type == "MOT_CLE" and t.lexeme == MOTS[nom]

    def is_sym(self, symbole):
        t = self.peek()
        return t.type in ("OPERATEUR", "SEPARATEUR") and t.lexeme == symbole

    @staticmethod
    def decrire(tok):
        return "fin de fichier" if tok.type == "EOF" else f"'{tok.lexeme}'"

    def expect_sym(self, symbole):
        """Consomme le symbole attendu, sinon lève une erreur."""
        if self.is_sym(symbole):
            return self.advance()
        t = self.peek()
        msg = f"'{symbole}' attendu, trouvé {self.decrire(t)}"
        if symbole in (")", "}") and self.pos > 0:           # on signale juste après le dernier token valide
            prec = self.tokens[self.pos - 1]
            raise ParseError(msg, prec.line, prec.col + len(prec.lexeme))
        raise ParseError(msg, t.line, t.col)

    def point_virgule(self):
        """';' obligatoire. S'il manque en fin de ligne, on signale l'erreur
        et on continue comme s'il était présent (récupération par insertion)."""
        if self.is_sym(";"):
            return self.advance()
        t = self.peek()
        prec = self.tokens[self.pos - 1]
        err = ParseError(f"';' attendu, trouvé {self.decrire(t)}", prec.line, prec.col + len(prec.lexeme))
        if t.type == "EOF" or t.line > prec.line or self.is_sym("}"):
            self.erreurs.append(err)
            return None
        raise err

    def expect_id(self):
        t = self.peek()
        if t.type == "ID":
            return self.advance()
        raise ParseError(f"identificateur attendu, trouvé {self.decrire(t)}", t.line, t.col)

    def synchroniser(self):
        """Mode panique : on saute des tokens jusqu'à un point de reprise sûr."""
        while not self.at_end():
            t = self.peek()
            if t.type == "SEPARATEUR" and t.lexeme == ";":
                self.advance()
                return
            if t.type == "SEPARATEUR" and t.lexeme == "}":
                return
            if t.type == "MOT_CLE" and t.lexeme in DEBUTS_INSTRUCTION:
                return
            self.advance()

    # ---------------------------------------------------------------- grammaire
    def parse(self):
        debut = self.peek()
        return Node("programme", debut, instructions=self.suite(dans_bloc=False))

    def suite(self, dans_bloc):
        instructions = []
        while not self.at_end():
            if dans_bloc and self.is_sym("}"):
                break
            debut = self.pos
            try:
                instructions.append(self.instruction())
            except ParseError as e:
                self.erreurs.append(e)
                self.synchroniser()
                if self.pos == debut:            # garantit qu'on avance (pas de boucle infinie)
                    self.advance()
        return instructions

    def instruction(self):
        t = self.peek()
        if self.is_kw("DECLARER"):
            return self.declaration()
        if self.is_kw("LIRE"):
            return self.lecture()
        if self.is_kw("ECRIRE"):
            return self.ecriture()
        if self.is_kw("SI"):
            return self.condition()
        if self.is_kw("TANTQUE"):
            return self.boucle()
        if t.type == "ID":
            return self.affectation()
        if self.is_sym("{"):
            return self.bloc()
        raise ParseError(f"instruction attendue, trouvé {self.decrire(t)}", t.line, t.col)

    def bloc(self):
        ouv = self.expect_sym("{")
        instructions = self.suite(dans_bloc=True)
        if self.is_sym("}"):
            self.advance()
        else:
            fin = self.peek()
            raise ParseError(f"'}}' manquant : le bloc ouvert à la ligne {ouv.line} n'est pas fermé",
                             fin.line, fin.col)
        return Node("bloc", ouv, instructions=instructions)

    def declaration(self):
        # declaration -> "var" ID ":" type [ "=" expression ] ";"
        kw = self.advance()
        nom = self.expect_id()
        self.expect_sym(":")
        typ = self.type_()
        init = None
        if self.is_sym("="):
            self.advance()
            init = self.expression()
        self.point_virgule()
        return Node("declaration", kw, nom=nom.lexeme, type=typ, init=init, pos_nom=(nom.line, nom.col))

    def type_(self):
        t = self.peek()
        if t.type == "MOT_CLE" and t.lexeme in TYPES:
            self.advance()
            return TYPES[t.lexeme]
        raise ParseError(f"type ({', '.join(TYPES)}) attendu, trouvé {self.decrire(t)}", t.line, t.col)

    def affectation(self):
        # affectation -> ID "=" expression ";"
        nom = self.advance()
        self.expect_sym("=")
        valeur = self.expression()
        self.point_virgule()
        return Node("affectation", nom, nom=nom.lexeme, valeur=valeur)

    def lecture(self):
        # lecture -> "lire" "(" ID ")" ";"
        kw = self.advance()
        self.expect_sym("(")
        nom = self.expect_id()
        self.expect_sym(")")
        self.point_virgule()
        return Node("lecture", kw, nom=nom.lexeme, pos_nom=(nom.line, nom.col))

    def ecriture(self):
        # ecriture -> "ecrire" "(" expression { "," expression } ")" ";"
        kw = self.advance()
        self.expect_sym("(")
        valeurs = [self.expression()]
        while self.is_sym(","):
            self.advance()
            valeurs.append(self.expression())
        self.expect_sym(")")
        self.point_virgule()
        return Node("ecriture", kw, valeurs=valeurs)

    def condition(self):
        # condition -> "si" "(" expression ")" bloc [ "sinon" ( condition | bloc ) ]
        kw = self.advance()
        self.expect_sym("(")
        cond = self.expression()
        self.expect_sym(")")
        alors = self.bloc()
        sinon = None
        if self.is_kw("SINON"):
            self.advance()
            sinon = self.condition() if self.is_kw("SI") else self.bloc()
        return Node("condition", kw, condition=cond, alors=alors, sinon=sinon)

    def boucle(self):
        # boucle -> "tantque" "(" expression ")" bloc
        kw = self.advance()
        self.expect_sym("(")
        cond = self.expression()
        self.expect_sym(")")
        corps = self.bloc()
        return Node("boucle", kw, condition=cond, corps=corps)

    # ---------------------------------------------------------------- expressions
    # Une méthode par niveau de priorité (du plus faible au plus fort).
    def expression(self):
        return self.ou()

    def ou(self):
        gauche = self.et()
        while self.is_kw("OU"):
            op = self.advance()
            gauche = Node("binaire", op, op="ou", gauche=gauche, droite=self.et())
        return gauche

    def et(self):
        gauche = self.egalite()
        while self.is_kw("ET"):
            op = self.advance()
            gauche = Node("binaire", op, op="et", gauche=gauche, droite=self.egalite())
        return gauche

    def niveau(self, suivant, operateurs):
        gauche = suivant()
        while self.peek().type == "OPERATEUR" and self.peek().lexeme in operateurs:
            op = self.advance()
            gauche = Node("binaire", op, op=op.lexeme, gauche=gauche, droite=suivant())
        return gauche

    def egalite(self):
        return self.niveau(self.comparaison, ("==", "!="))

    def comparaison(self):
        return self.niveau(self.addition, ("<", "<=", ">", ">="))

    def addition(self):
        return self.niveau(self.terme, ("+", "-"))

    def terme(self):
        return self.niveau(self.unaire, ("*", "/", "%"))

    def unaire(self):
        if self.is_sym("-") or self.is_kw("NON"):
            op = self.advance()
            symbole = "non" if op.lexeme == MOTS["NON"] else "-"
            return Node("unaire", op, op=symbole, operande=self.unaire())
        return self.primaire()

    def primaire(self):
        t = self.peek()
        if t.type == "ENTIER":
            self.advance()
            return Node("litteral", t, type="entier", valeur=int(t.lexeme))
        if t.type == "REEL":
            self.advance()
            return Node("litteral", t, type="reel", valeur=float(t.lexeme))
        if t.type == "CHAINE":
            self.advance()
            return Node("litteral", t, type="chaine", valeur=t.lexeme[1:-1])
        if self.is_kw("VRAI") or self.is_kw("FAUX"):
            self.advance()
            return Node("litteral", t, type="booleen", valeur=(t.lexeme == MOTS["VRAI"]))
        if t.type == "ID":
            self.advance()
            return Node("variable", t, nom=t.lexeme)
        if self.is_sym("("):
            self.advance()
            e = self.expression()
            self.expect_sym(")")
            return e
        raise ParseError(f"expression attendue, trouvé {self.decrire(t)}", t.line, t.col)


def analyser_syntaxe(tokens):
    """Retourne (ast, liste de diagnostics syntaxiques)."""
    p = Parser(tokens)
    ast = p.parse()
    diags = [Diagnostic("syntaxique", e.message, e.line, e.col) for e in p.erreurs]
    diags.sort(key=lambda d: (d.line, d.col))
    return ast, diags
