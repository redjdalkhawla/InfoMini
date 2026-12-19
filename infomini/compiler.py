"""Enchaîne les trois phases : lexicale -> syntaxique -> sémantique.

Chaque phase collecte TOUTES ses erreurs ; si une phase échoue, les suivantes
ne sont pas exécutées (comme dans un vrai compilateur).
"""
from dataclasses import dataclass, field

from .lexer import Lexer
from .parser import afficher_ast, analyser_syntaxe
from .semantic import analyser_semantique

PHASES = ("lexicale", "syntaxique", "sémantique")


@dataclass
class Resultat:
    tokens: list = field(default_factory=list)
    ast: object = None
    diagnostics: list = field(default_factory=list)
    symboles: list = field(default_factory=list)
    statuts: dict = field(default_factory=lambda: {p: "ignorée" for p in PHASES})

    @property
    def erreurs(self):
        return [d for d in self.diagnostics if d.severity == "erreur"]

    @property
    def ok(self):
        return not self.erreurs

    def tokens_visibles(self):
        return [t for t in self.tokens if t.type != "EOF"]

    def tableau_tokens(self):
        lignes = [f"{'LIGNE':<6}{'COL':<5}{'TYPE':<13}LEXÈME", "-" * 44]
        for t in self.tokens_visibles():
            lignes.append(f"{t.line:<6}{t.col:<5}{t.type:<13}{t.lexeme}")
        return "\n".join(lignes)

    def rapport(self):
        symbole = {"ok": "✔", "erreur": "✘", "ignorée": "–"}
        details = {
            "lexicale": f"{len(self.tokens_visibles())} tokens",
            "syntaxique": "structure correcte",
            "sémantique": "aucune erreur",
        }
        lignes = ["PHASES"]
        for phase in PHASES:
            statut = self.statuts[phase]
            n_err = len([d for d in self.erreurs if d.phase == phase])
            if statut == "ok":
                texte = details[phase]
            elif statut == "erreur":
                texte = f"{n_err} erreur(s)"
            else:
                texte = "non exécutée"
            lignes.append(f"  {symbole[statut]} Analyse {phase:<11}: {texte}")

        if self.ast is not None and self.statuts["syntaxique"] == "ok":
            lignes += ["", "ARBRE SYNTAXIQUE (AST)", afficher_ast(self.ast)]
        if self.symboles:
            lignes += ["", "TABLE DES SYMBOLES", f"  {'NOM':<14}{'TYPE':<10}{'LIGNE':<7}PORTÉE"]
            lignes += [f"  {s['nom']:<14}{s['type']:<10}{s['ligne']:<7}{s['portee']}" for s in self.symboles]
        avert = [d for d in self.diagnostics if d.severity == "avertissement"]
        if avert and not self.erreurs:
            lignes += ["", f"{len(avert)} avertissement(s) : voir le panneau d'erreurs."]
        return "\n".join(lignes)

    def to_dict(self):
        return {
            "ok": self.ok,
            "statuts": self.statuts,
            "tokens": [{"type": t.type, "lexeme": t.lexeme, "line": t.line, "col": t.col}
                       for t in self.tokens_visibles()],
            "diagnostics": [{"phase": d.phase, "message": d.message, "line": d.line,
                             "col": d.col, "severity": d.severity} for d in self.diagnostics],
            "symboles": self.symboles,
            "rapport": self.rapport(),
        }


def compiler(source):
    tokens, erreurs_lex = Lexer(source).tokenize()
    res = Resultat(tokens=tokens, diagnostics=list(erreurs_lex))
    res.statuts["lexicale"] = "erreur" if erreurs_lex else "ok"
    if erreurs_lex:
        return res

    ast, erreurs_syn = analyser_syntaxe(tokens)
    res.ast = ast
    res.diagnostics += erreurs_syn
    res.statuts["syntaxique"] = "erreur" if erreurs_syn else "ok"
    if erreurs_syn:
        return res

    diags_sem, table = analyser_semantique(ast)
    res.diagnostics += diags_sem
    res.symboles = table
    res.statuts["sémantique"] = "erreur" if any(d.severity == "erreur" for d in diags_sem) else "ok"
    return res
