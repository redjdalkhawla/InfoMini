"""Analyse sémantique : déclarations, portées, compatibilité des types.

On parcourt l'AST avec une table des symboles (une portée par bloc).
Un type inconnu (None) signifie « une erreur a déjà été signalée » :
on évite ainsi les erreurs en cascade.
"""
from .config import MOTS
from .diagnostics import Diagnostic

ENTIER, REEL, BOOLEEN, CHAINE = "entier", "reel", "booleen", "chaine"
NUMERIQUES = (ENTIER, REEL)
COMPARAISONS = ("<", "<=", ">", ">=", "==", "!=")
LOGIQUES = ("et", "ou")


class Symbole:
    def __init__(self, type_, ligne, initialise):
        self.type = type_
        self.ligne = ligne
        self.initialise = initialise
        self.averti = False


class AnalyseurSemantique:
    def __init__(self):
        self.portees = [{}]          # pile de portées : {nom: Symbole}
        self.diagnostics = []
        self.table = []              # table des symboles (pour l'affichage)

    # ------------------------------------------------------------ utilitaires
    def erreur(self, message, ligne, col):
        self.diagnostics.append(Diagnostic("sémantique", message, ligne, col))

    def avertissement(self, message, ligne, col):
        self.diagnostics.append(Diagnostic("sémantique", message, ligne, col, "avertissement"))

    def chercher(self, nom):
        for portee in reversed(self.portees):
            if nom in portee:
                return portee[nom]
        return None

    def compatible(self, cible, source, ligne, col, contexte):
        if cible is None or source is None:
            return
        if cible == source or (cible == REEL and source == ENTIER):   # entier -> reel autorisé
            return
        self.erreur(f"types incompatibles : impossible d'affecter une valeur de type {source} "
                    f"à {contexte} de type {cible}", ligne, col)

    # ------------------------------------------------------------ instructions
    def analyser(self, programme):
        for instr in programme.instructions:
            self.visiter(instr)
        self.diagnostics.sort(key=lambda d: (d.line, d.col))
        return self.diagnostics, self.table

    def visiter(self, n):
        getattr(self, "visite_" + n.kind)(n)

    def visite_bloc(self, n):
        self.portees.append({})
        for instr in n.instructions:
            self.visiter(instr)
        self.portees.pop()

    def visite_declaration(self, n):
        ligne, col = n.pos_nom
        type_init = self.type_expression(n.init) if n.init is not None else None
        if n.init is not None:
            self.compatible(n.type, type_init, n.init.line, n.init.col, f"la variable '{n.nom}'")
        portee = self.portees[-1]
        if n.nom in portee:
            self.erreur(f"variable '{n.nom}' déjà déclarée dans cette portée (ligne {portee[n.nom].ligne})",
                        ligne, col)
            return
        portee[n.nom] = Symbole(n.type, ligne, n.init is not None)
        self.table.append({"nom": n.nom, "type": n.type, "ligne": ligne,
                           "portee": len(self.portees) - 1})

    def visite_affectation(self, n):
        type_val = self.type_expression(n.valeur)          # d'abord la valeur (x = x + 1)
        sym = self.chercher(n.nom)
        if sym is None:
            self.erreur(f"variable '{n.nom}' non déclarée", n.line, n.col)
            return
        self.compatible(sym.type, type_val, n.valeur.line, n.valeur.col, f"la variable '{n.nom}'")
        sym.initialise = True

    def visite_lecture(self, n):
        ligne, col = n.pos_nom
        sym = self.chercher(n.nom)
        if sym is None:
            self.erreur(f"variable '{n.nom}' non déclarée", ligne, col)
            return
        sym.initialise = True

    def visite_ecriture(self, n):
        for v in n.valeurs:
            self.type_expression(v)

    def verifier_condition(self, n, mot):
        t = self.type_expression(n.condition)
        if t is not None and t != BOOLEEN:
            self.erreur(f"la condition de '{mot}' doit être de type booleen (trouvé : {t})", n.line, n.col)

    def visite_condition(self, n):
        self.verifier_condition(n, MOTS["SI"])
        self.visiter(n.alors)
        if n.sinon is not None:
            self.visiter(n.sinon)

    def visite_boucle(self, n):
        self.verifier_condition(n, MOTS["TANTQUE"])
        self.visiter(n.corps)

    # ------------------------------------------------------------ expressions
    def type_expression(self, n):
        return getattr(self, "type_" + n.kind)(n)

    def type_litteral(self, n):
        return n.type

    def type_variable(self, n):
        sym = self.chercher(n.nom)
        if sym is None:
            self.erreur(f"variable '{n.nom}' non déclarée", n.line, n.col)
            return None
        if not sym.initialise and not sym.averti:
            sym.averti = True
            self.avertissement(f"la variable '{n.nom}' est utilisée avant d'avoir reçu une valeur",
                               n.line, n.col)
        return sym.type

    def type_unaire(self, n):
        t = self.type_expression(n.operande)
        if n.op == "-":
            if t is None or t in NUMERIQUES:
                return t
            self.erreur(f"opération invalide : '-' ne s'applique pas à un {t}", n.line, n.col)
            return None
        # opérateur logique 'non'
        if t is not None and t != BOOLEEN:
            self.erreur(f"opération invalide : '{MOTS['NON']}' exige un booleen (trouvé : {t})", n.line, n.col)
        return BOOLEEN

    def type_binaire(self, n):
        g = self.type_expression(n.gauche)
        d = self.type_expression(n.droite)
        op = n.op
        resultat_connu = BOOLEEN if (op in COMPARAISONS or op in LOGIQUES) else None
        if g is None or d is None:
            return resultat_connu

        def invalide(detail=""):
            self.erreur(f"opération invalide : '{op}' ne s'applique pas à {g} et {d}{detail}", n.line, n.col)
            return resultat_connu

        num = g in NUMERIQUES and d in NUMERIQUES
        mixte = REEL if REEL in (g, d) else ENTIER

        if op == "+":
            if num:
                return mixte
            if g == CHAINE and d == CHAINE:       # concaténation
                return CHAINE
            return invalide()
        if op in ("-", "*", "/", "%"):
            if op == "%" and not (g == ENTIER and d == ENTIER):
                return invalide(" ('%' exige deux entiers)")
            if not num:
                return invalide()
            if op in ("/", "%") and n.droite.kind == "litteral" and n.droite.type in NUMERIQUES \
                    and n.droite.valeur == 0:
                self.erreur("division par zéro", n.droite.line, n.droite.col)
            return mixte
        if op in ("<", "<=", ">", ">="):
            return BOOLEEN if num else invalide()
        if op in ("==", "!="):
            return BOOLEEN if (g == d or num) else invalide()
        if op in LOGIQUES:
            return BOOLEEN if (g == BOOLEEN and d == BOOLEEN) else invalide()
        return None


def analyser_semantique(ast):
    """Retourne (diagnostics, table des symboles)."""
    return AnalyseurSemantique().analyser(ast)
