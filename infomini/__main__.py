"""Utilisation en ligne de commande :  python -m infomini examples/01_valide_complet.mini"""
import sys

from .compiler import compiler


def main():
    if len(sys.argv) < 2:
        print("Usage : python -m infomini fichier.mini")
        return 2
    with open(sys.argv[1], encoding="utf-8") as f:
        source = f.read()
    res = compiler(source)
    print(res.tableau_tokens())
    print()
    print(res.rapport())
    if res.diagnostics:
        print("\nDIAGNOSTICS")
        for d in res.diagnostics:
            print(" ", d)
    return 0 if res.ok else 1


if __name__ == "__main__":
    sys.exit(main())
