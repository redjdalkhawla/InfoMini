"""Structure commune pour signaler les erreurs et avertissements."""
from dataclasses import dataclass


@dataclass
class Diagnostic:
    phase: str          # "lexicale" | "syntaxique" | "sémantique"
    message: str
    line: int
    col: int
    severity: str = "erreur"   # "erreur" | "avertissement"

    def __str__(self):
        return (f"[{self.severity} {self.phase}] "
                f"ligne {self.line}, colonne {self.col} : {self.message}")
