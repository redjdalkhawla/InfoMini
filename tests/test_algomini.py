"""Tests automatiques : programmes valides et invalides pour chaque phase.

Lancer :  python -m unittest discover -v
"""
import unittest

from infomini.compiler import compiler


def messages(res, phase=None, severity="erreur"):
    return [d.message for d in res.diagnostics
            if d.severity == severity and (phase is None or d.phase == phase)]


class Base(unittest.TestCase):
    def assertValide(self, source):
        res = compiler(source)
        self.assertTrue(res.ok, f"erreurs inattendues : {[str(d) for d in res.erreurs]}")
        self.assertEqual(list(res.statuts.values()), ["ok", "ok", "ok"])
        return res

    def assertErreur(self, source, phase, morceau, ligne=None):
        res = compiler(source)
        trouvees = [d for d in res.erreurs if d.phase == phase and morceau in d.message]
        self.assertTrue(trouvees, f"'{morceau}' absent des erreurs {phase} : {[str(d) for d in res.erreurs]}")
        if ligne is not None:
            self.assertIn(ligne, [d.line for d in trouvees])
        return res


class TestProgrammesValides(Base):
    def test_declarations_et_affectations(self):
        self.assertValide('var a : entier = 3;\nvar b : reel;\nvar s : chaine = "x";\n'
                          'var ok : booleen = vrai;\nb = a;\na = 7;\ns = "bonjour";\nok = faux;')

    def test_expressions_arithmetiques(self):
        res = self.assertValide('var a : entier = 2 + 3 * 4;\nvar r : reel = (a + 1) / 2.5 - 1;\n'
                                'var m : entier = 17 % 5;\nvar n : entier = -a;')
        self.assertEqual(len(res.symboles), 4)

    def test_priorite_des_operateurs(self):
        res = self.assertValide("var x : entier = 1 + 2 * 3;")
        init = res.ast.instructions[0].init
        self.assertEqual(init.op, "+")            # '+' à la racine, '*' en dessous
        self.assertEqual(init.droite.op, "*")

    def test_entree_sortie(self):
        self.assertValide('var n : entier;\nread(n);\nwrite("n = ", n, " fin");')

    def test_conditions(self):
        self.assertValide('var x : entier = 4;\nsi (x > 3 et non (x == 10)) { write("a"); } '
                          'sinon si (x < 0 ou x == 0) { write("b"); } sinon { write("c"); }')

    def test_boucle(self):
        self.assertValide('var i : entier = 0;\ntantque (i < 5) { i = i + 1; }')

    def test_commentaires_et_chaines(self):
        res = self.assertValide('// ligne\n/* bloc\nsur deux lignes */\nwrite("a // pas un commentaire");')
        types = [t.type for t in res.tokens]
        self.assertEqual(types.count("COMMENTAIRE"), 2)
        self.assertEqual(types.count("CHAINE"), 1)

    def test_portees_imbriquees(self):
        # même nom dans deux blocs différents : autorisé
        self.assertValide('si (vrai) { var t : entier = 1; write(t); } sinon { var t : chaine = "a"; write(t); }')

    def test_exemples_fournis(self):
        import glob
        for chemin in sorted(glob.glob("examples/0[15]_*.mini")):
            with open(chemin, encoding="utf-8") as f:
                self.assertValide(f.read())


class TestErreursLexicales(Base):
    def test_caractere_inconnu(self):
        res = self.assertErreur("var x : entier = 5 @;", "lexicale", "caractère inconnu '@'", ligne=1)
        self.assertEqual(res.statuts["syntaxique"], "ignorée")     # on s'arrête après la phase lexicale

    def test_position_exacte(self):
        res = compiler("var a : entier;\n   var b : entier = 3 # 4;")
        d = res.erreurs[0]
        self.assertEqual((d.line, d.col), (2, 23))

    def test_chaine_non_fermee(self):
        self.assertErreur('write("abc);', "lexicale", "non fermée", ligne=1)

    def test_commentaire_non_ferme(self):
        self.assertErreur("var x : entier;\n/* oups", "lexicale", "non fermé", ligne=2)

    def test_plusieurs_erreurs(self):
        res = compiler("x = 1 @ 2 # 3 $;")
        self.assertEqual(len(messages(res, "lexicale")), 3)

    def test_reel_mal_forme(self):
        self.assertErreur("var x : reel = 3.;", "lexicale", "caractère inconnu '.'")


class TestErreursSyntaxiques(Base):
    def test_point_virgule_manquant(self):
        res = self.assertErreur("var x : entier = 5\nvar y : entier = 6;", "syntaxique", "';' attendu", ligne=1)
        self.assertEqual(len(res.erreurs), 1)         # récupération : la ligne 2 est bien analysée

    def test_double_egal(self):
        self.assertErreur("var x : entier;\nx = = 5;", "syntaxique", "expression attendue", ligne=2)

    def test_parenthese_manquante(self):
        self.assertErreur("var x : entier = (1 + 2;", "syntaxique", "')' attendu")

    def test_condition_sans_parenthese(self):
        self.assertErreur("var x : entier;\nsi x > 2 { x = 1; }", "syntaxique", "'(' attendu", ligne=2)

    def test_bloc_non_ferme(self):
        self.assertErreur("var i : entier;\ntantque (i < 3) {\n i = i + 1;\n", "syntaxique", "'}' manquant")

    def test_accolade_en_trop(self):
        self.assertErreur("var x : entier;\n}", "syntaxique", "instruction attendue", ligne=2)

    def test_type_manquant(self):
        self.assertErreur("var x : ;", "syntaxique", "type")

    def test_declaration_sans_nom(self):
        self.assertErreur("var : entier;", "syntaxique", "identificateur attendu")

    def test_operateur_en_fin(self):
        self.assertErreur("var x : entier = 3 + ;", "syntaxique", "expression attendue")

    def test_deux_nombres_de_suite(self):
        self.assertErreur("var x : entier = 3 4;", "syntaxique", "';' attendu")

    def test_plusieurs_erreurs_signalees(self):
        with open("examples/03_erreur_syntaxique.mini", encoding="utf-8") as f:
            res = compiler(f.read())
        self.assertEqual(len(res.erreurs), 5)
        self.assertEqual(res.statuts["sémantique"], "ignorée")


class TestErreursSemantiques(Base):
    def test_variable_non_declaree(self):
        self.assertErreur("y = 3;", "sémantique", "variable 'y' non déclarée", ligne=1)
        self.assertErreur("var x : entier = z + 1;", "sémantique", "variable 'z' non déclarée")

    def test_double_declaration(self):
        self.assertErreur("var x : entier;\nvar x : reel;", "sémantique", "déjà déclarée", ligne=2)

    def test_type_incompatible_affectation(self):
        self.assertErreur('var x : entier;\nx = "abc";', "sémantique", "types incompatibles", ligne=2)

    def test_type_incompatible_initialisation(self):
        self.assertErreur("var b : booleen = 5;", "sémantique", "types incompatibles")

    def test_reel_vers_entier_interdit(self):
        self.assertErreur("var x : entier = 2.5;", "sémantique", "types incompatibles")

    def test_entier_vers_reel_autorise(self):
        self.assertValide("var r : reel = 2;")

    def test_condition_non_booleenne(self):
        self.assertErreur("var x : entier = 1;\nsi (x) { x = 2; }", "sémantique", "doit être de type booleen")
        self.assertErreur("var x : entier = 1;\ntantque (x + 1) { x = 2; }", "sémantique", "doit être de type booleen")

    def test_operation_invalide(self):
        self.assertErreur('var s : chaine = "a" + 1;', "sémantique", "opération invalide")
        self.assertErreur("var b : booleen = vrai + faux;", "sémantique", "opération invalide")
        self.assertErreur("var r : reel = 2.5;\nvar m : reel = r % 2;", "sémantique", "exige deux entiers")

    def test_division_par_zero(self):
        self.assertErreur("var x : entier = 10 / 0;", "sémantique", "division par zéro")

    def test_non_sur_entier(self):
        self.assertErreur("var b : booleen = non 5;", "sémantique", "exige un booleen")

    def test_comparaison_types_differents(self):
        self.assertErreur('var b : booleen = 1 == "a";', "sémantique", "opération invalide")

    def test_lire_variable_non_declaree(self):
        self.assertErreur("read(k);", "sémantique", "variable 'k' non déclarée")

    def test_portee_bloc(self):
        # t n'existe plus après le bloc
        self.assertErreur("si (vrai) { var t : entier = 1; }\nt = 2;", "sémantique", "variable 't' non déclarée", ligne=2)

    def test_avertissement_variable_non_initialisee(self):
        res = compiler("var x : entier;\nvar y : entier = x + 1;")
        self.assertTrue(res.ok)                                   # avertissement seulement
        self.assertEqual(len(messages(res, severity="avertissement")), 1)

    def test_pas_de_cascade(self):
        # une variable inconnue ne doit produire qu'UNE erreur, pas une cascade de types
        res = compiler("var x : entier = inconnue * 2 + 1;")
        self.assertEqual(len(res.erreurs), 1)

    def test_exemple_fourni(self):
        with open("examples/04_erreur_semantique.mini", encoding="utf-8") as f:
            res = compiler(f.read())
        self.assertEqual(len(res.erreurs), 9)


if __name__ == "__main__":
    unittest.main()