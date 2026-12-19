"""Interface graphique TKINTER : éditeur, bouton Analyser, tokens, résultats, panneau d'erreurs.

Lancer :  python gui_tk.py
(Sous Linux, si Tkinter manque :  sudo apt install python3-tk)
"""
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from infomini.compiler import compiler
from infomini.config import NOM_LANGAGE

DOSSIER_EXEMPLES = Path(__file__).parent / "examples"

COULEURS_TOKENS = {
    "MOT_CLE": "#0b5cad", "ID": "#1d2430", "ENTIER": "#a15c00", "REEL": "#a15c00",
    "CHAINE": "#1b7f3b", "OPERATEUR": "#8a2be2", "SEPARATEUR": "#6b7686", "COMMENTAIRE": "#8a8f98",
}


class Application(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{NOM_LANGAGE} — Analyseur lexical, syntaxique et sémantique")
        self.geometry("1150x780")
        self.minsize(900, 600)
        self.exemples = self.charger_exemples()
        self.construire_barre()
        self.construire_statut()      # avant le corps : il reste toujours visible en bas
        self.construire_corps()
        self.bind("<F5>", lambda e: self.analyser())
        self.bind("<Control-Return>", lambda e: self.analyser())
        if self.exemples:                                   # affiche un premier exemple
            premier = next(iter(self.exemples))
            self.combo.set(premier)
            self.editeur.insert("1.0", self.exemples[premier])

    # ------------------------------------------------------------ construction
    @staticmethod
    def charger_exemples():
        if not DOSSIER_EXEMPLES.exists():
            return {}
        return {p.stem: p.read_text(encoding="utf-8") for p in sorted(DOSSIER_EXEMPLES.glob("*.mini"))}

    def construire_barre(self):
        barre = ttk.Frame(self, padding=6)
        barre.pack(fill="x")
        ttk.Button(barre, text="▶ Analyser (F5)", command=self.analyser).pack(side="left")
        ttk.Button(barre, text="Ouvrir…", command=self.ouvrir).pack(side="left", padx=4)
        ttk.Button(barre, text="Enregistrer…", command=self.enregistrer).pack(side="left")
        ttk.Button(barre, text="Effacer", command=self.effacer).pack(side="left", padx=4)
        ttk.Label(barre, text="Exemples :").pack(side="left", padx=(16, 4))
        self.combo = ttk.Combobox(barre, values=list(self.exemples), state="readonly", width=34)
        self.combo.pack(side="left")
        self.combo.bind("<<ComboboxSelected>>", self.choisir_exemple)

    def construire_corps(self):
        panneau = ttk.PanedWindow(self, orient="vertical")
        panneau.pack(fill="both", expand=True, padx=6)

        cadre = ttk.LabelFrame(panneau, text="Éditeur de code")
        self.editeur = ScrolledText(cadre, wrap="none", font=("Courier New", 12), undo=True, height=14)
        self.editeur.pack(fill="both", expand=True)
        self.editeur.tag_configure("avertissement", background="#fff1c9")
        self.editeur.tag_configure("erreur", background="#ffd9d6")      # créé en dernier = priorité haute
        self.editeur.bind("<KeyRelease>", self.maj_curseur)
        self.editeur.bind("<ButtonRelease-1>", self.maj_curseur)
        panneau.add(cadre, weight=3)

        self.onglets = ttk.Notebook(panneau)

        page_tokens = ttk.Frame(self.onglets)
        self.arbre_tokens = self.creer_tableau(
            page_tokens, [("ligne", "Ligne", 60), ("col", "Col", 60), ("type", "Type", 130), ("lexeme", "Lexème", 500)])
        for nom, couleur in COULEURS_TOKENS.items():
            self.arbre_tokens.tag_configure(nom, foreground=couleur)
        self.onglets.add(page_tokens, text="Tokens")

        page_res = ttk.Frame(self.onglets)
        self.texte_resultats = ScrolledText(page_res, wrap="none", font=("Courier New", 11), state="disabled")
        self.texte_resultats.pack(fill="both", expand=True)
        self.onglets.add(page_res, text="Syntaxe & Sémantique")

        page_err = ttk.Frame(self.onglets)
        self.arbre_erreurs = self.creer_tableau(
            page_err, [("gravite", "Gravité", 100), ("phase", "Phase", 100), ("ligne", "Ligne", 60),
                       ("col", "Col", 60), ("message", "Message", 700)])
        self.arbre_erreurs.tag_configure("erreur", foreground="#c62828")
        self.arbre_erreurs.tag_configure("avertissement", foreground="#b26a00")
        self.arbre_erreurs.bind("<Double-1>", self.aller_a_erreur)
        self.onglets.add(page_err, text="Erreurs")
        panneau.add(self.onglets, weight=2)

    def construire_statut(self):
        barre = ttk.Frame(self, padding=(8, 3))
        barre.pack(side="bottom", fill="x")
        self.var_statut = tk.StringVar(value="Prêt. Écrivez un programme puis cliquez sur Analyser.")
        self.var_curseur = tk.StringVar(value="Ln 1, Col 1")
        ttk.Label(barre, textvariable=self.var_statut).pack(side="left")
        ttk.Label(barre, textvariable=self.var_curseur).pack(side="right")

    @staticmethod
    def creer_tableau(parent, colonnes):
        arbre = ttk.Treeview(parent, columns=[c[0] for c in colonnes], show="headings")
        for cle, titre, largeur in colonnes:
            arbre.heading(cle, text=titre)
            arbre.column(cle, width=largeur, anchor="w", stretch=(cle in ("lexeme", "message")))
        defil = ttk.Scrollbar(parent, orient="vertical", command=arbre.yview)
        arbre.configure(yscrollcommand=defil.set)
        defil.pack(side="right", fill="y")
        arbre.pack(fill="both", expand=True)
        return arbre

    # ------------------------------------------------------------ actions
    def analyser(self):
        source = self.editeur.get("1.0", "end-1c")
        self.afficher(compiler(source))

    def afficher(self, res):
        for arbre in (self.arbre_tokens, self.arbre_erreurs):
            arbre.delete(*arbre.get_children())
        for tag in ("erreur", "avertissement"):
            self.editeur.tag_remove(tag, "1.0", "end")

        for t in res.tokens_visibles():
            self.arbre_tokens.insert("", "end", values=(t.line, t.col, t.type, t.lexeme), tags=(t.type,))

        for d in res.diagnostics:
            self.arbre_erreurs.insert("", "end", values=(d.severity, d.phase, d.line, d.col, d.message),
                                      tags=(d.severity,))
            self.editeur.tag_add(d.severity, f"{d.line}.0", f"{d.line}.end")

        self.texte_resultats.configure(state="normal")
        self.texte_resultats.delete("1.0", "end")
        self.texte_resultats.insert("1.0", res.rapport())
        self.texte_resultats.configure(state="disabled")

        n_err, n_tot = len(res.erreurs), len(res.diagnostics)
        self.onglets.tab(2, text=f"Erreurs ({n_tot})")
        if n_err:
            self.var_statut.set(f"✘ {n_err} erreur(s) — double-cliquez une ligne du panneau Erreurs pour y aller.")
            self.onglets.select(2)
        else:
            self.var_statut.set("✔ Programme correct" + (f" ({n_tot} avertissement(s))" if n_tot else ""))
            self.onglets.select(1)

    def aller_a_erreur(self, _event):
        sel = self.arbre_erreurs.selection()
        if not sel:
            return
        _, _, ligne, col, _ = self.arbre_erreurs.item(sel[0], "values")
        position = f"{int(ligne)}.{max(int(col) - 1, 0)}"
        self.editeur.mark_set("insert", position)
        self.editeur.see(position)
        self.editeur.focus_set()
        self.maj_curseur()

    def maj_curseur(self, _event=None):
        ligne, col = self.editeur.index("insert").split(".")
        self.var_curseur.set(f"Ln {ligne}, Col {int(col) + 1}")

    def choisir_exemple(self, _event=None):
        self.editeur.delete("1.0", "end")
        self.editeur.insert("1.0", self.exemples[self.combo.get()])

    def effacer(self):
        self.editeur.delete("1.0", "end")
        self.combo.set("")

    def ouvrir(self):
        chemin = filedialog.askopenfilename(filetypes=[("Programmes InfoMini", "*.mini"), ("Tous les fichiers", "*.*")])
        if chemin:
            self.editeur.delete("1.0", "end")
            self.editeur.insert("1.0", Path(chemin).read_text(encoding="utf-8"))

    def enregistrer(self):
        chemin = filedialog.asksaveasfilename(defaultextension=".mini", filetypes=[("Programmes InfoMini", "*.mini")])
        if chemin:
            Path(chemin).write_text(self.editeur.get("1.0", "end-1c"), encoding="utf-8")
            messagebox.showinfo("Enregistré", f"Fichier enregistré :\n{chemin}")


if __name__ == "__main__":
    Application().mainloop()
