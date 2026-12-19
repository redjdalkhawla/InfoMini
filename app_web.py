"""Interface WEB (Flask) : éditeur + bouton Analyser + tokens + résultats + panneau d'erreurs.

Lancer :  python app_web.py     puis ouvrir  http://127.0.0.1:5000
(C'est cette version qui est utilisée dans Docker.)
"""
import json
import os
from pathlib import Path

from flask import Flask, jsonify, request

from infomini.compiler import compiler
from infomini.config import NOM_LANGAGE

app = Flask(__name__)
DOSSIER_EXEMPLES = Path(__file__).parent / "examples"


def charger_exemples():
    if not DOSSIER_EXEMPLES.exists():
        return {}
    return {p.stem: p.read_text(encoding="utf-8") for p in sorted(DOSSIER_EXEMPLES.glob("*.mini"))}


PAGE = r"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__NOM__ — Analyseur</title>
<style>
  :root { --bg:#f4f6f9; --card:#ffffff; --ink:#1d2430; --muted:#697386; --line:#dde2ea;
          --accent:#2457d6; --err:#c62828; --warn:#b26a00; --ok:#1b7f3b; --codebg:#fbfcfe; }
  @media (prefers-color-scheme: dark) {
    :root { --bg:#12151a; --card:#1b1f27; --ink:#e7eaf0; --muted:#98a2b3; --line:#2b313c;
            --accent:#7aa2ff; --err:#ff7b72; --warn:#f0b23f; --ok:#4cc07a; --codebg:#161a21; }
  }
  * { box-sizing: border-box; }
  body { margin:0; font:15px/1.45 system-ui, "Segoe UI", sans-serif; background:var(--bg); color:var(--ink); }
  header { display:flex; flex-wrap:wrap; gap:10px; align-items:center; padding:12px 18px;
           background:var(--card); border-bottom:1px solid var(--line); }
  header h1 { font-size:18px; margin:0 12px 0 0; }
  button, select { font:inherit; padding:7px 14px; border-radius:7px; border:1px solid var(--line);
                   background:var(--card); color:var(--ink); cursor:pointer; }
  button.primary { background:var(--accent); border-color:var(--accent); color:#fff; font-weight:600; }
  main { display:grid; grid-template-columns: minmax(0,1fr) minmax(0,1fr); gap:14px; padding:14px 18px; }
  @media (max-width: 900px) { main { grid-template-columns: minmax(0,1fr); } }
  section { background:var(--card); border:1px solid var(--line); border-radius:10px; overflow:hidden; }
  section h2 { font-size:13px; text-transform:uppercase; letter-spacing:.05em; color:var(--muted);
               margin:0; padding:9px 14px; border-bottom:1px solid var(--line); }
  textarea { width:100%; height:430px; border:0; padding:12px 14px; resize:vertical; outline:none;
             font:14px/1.5 ui-monospace, Consolas, "Courier New", monospace;
             background:var(--codebg); color:var(--ink); tab-size:4; }
  .tabs { display:flex; border-bottom:1px solid var(--line); }
  .tabs button { border:0; border-radius:0; background:transparent; color:var(--muted);
                 border-bottom:2px solid transparent; padding:9px 14px; }
  .tabs button.actif { color:var(--accent); border-bottom-color:var(--accent); font-weight:600; }
  .panneau { height:392px; overflow:auto; }
  table { width:100%; border-collapse:collapse; font:13px ui-monospace, Consolas, monospace; }
  th, td { text-align:left; padding:5px 12px; border-bottom:1px solid var(--line); }
  th { position:sticky; top:0; background:var(--card); color:var(--muted); }
  pre { margin:0; padding:12px 14px; font:13px/1.45 ui-monospace, Consolas, monospace; white-space:pre; }
  tr.erreur td:first-child { color:var(--err); font-weight:600; }
  tr.avertissement td:first-child { color:var(--warn); font-weight:600; }
  tr.cliquable { cursor:pointer; }  tr.cliquable:hover { background:rgba(120,140,180,.12); }
  #statut { margin-left:auto; font-weight:600; }
  .ok { color:var(--ok); } .ko { color:var(--err); }
  .vide { padding:16px; color:var(--muted); }
</style>
</head>
<body>
<header>
  <h1>__NOM__</h1>
  <button class="primary" id="btn-analyser">▶ Analyser</button>
  <select id="exemples"><option value="">— Exemples —</option></select>
  <button id="btn-effacer">Effacer</button>
  <span id="statut"></span>
</header>
<main>
  <section>
    <h2>Éditeur de code</h2>
    <textarea id="code" spellcheck="false" placeholder="Écrivez votre programme __NOM__ ici…"></textarea>
  </section>
  <section>
    <div class="tabs">
      <button class="actif" data-onglet="tokens">Tokens</button>
      <button data-onglet="resultats">Syntaxe &amp; Sémantique</button>
      <button data-onglet="erreurs" id="onglet-erreurs">Erreurs</button>
    </div>
    <div class="panneau" id="p-tokens"><div class="vide">Cliquez sur « Analyser ».</div></div>
    <div class="panneau" id="p-resultats" hidden><pre id="rapport"></pre></div>
    <div class="panneau" id="p-erreurs" hidden><div class="vide">Aucune analyse pour le moment.</div></div>
  </section>
</main>
<script>
const EXEMPLES = __EXEMPLES__;
const $ = (id) => document.getElementById(id);

for (const nom of Object.keys(EXEMPLES)) {
  const o = document.createElement("option"); o.value = nom; o.textContent = nom; $("exemples").appendChild(o);
}
$("exemples").addEventListener("change", (e) => { if (e.target.value) $("code").value = EXEMPLES[e.target.value]; });
$("btn-effacer").addEventListener("click", () => { $("code").value = ""; $("exemples").value = ""; });
$("btn-analyser").addEventListener("click", analyser);
$("code").addEventListener("keydown", (e) => { if (e.ctrlKey && e.key === "Enter") analyser(); });

document.querySelectorAll(".tabs button").forEach((b) => b.addEventListener("click", () => ouvrirOnglet(b.dataset.onglet)));
function ouvrirOnglet(nom) {
  document.querySelectorAll(".tabs button").forEach((b) => b.classList.toggle("actif", b.dataset.onglet === nom));
  for (const n of ["tokens", "resultats", "erreurs"]) $("p-" + n).hidden = (n !== nom);
}

function cellule(tr, texte) { const td = document.createElement("td"); td.textContent = texte; tr.appendChild(td); }
function tableau(entetes) {
  const t = document.createElement("table"), tete = document.createElement("tr");
  for (const e of entetes) { const th = document.createElement("th"); th.textContent = e; tete.appendChild(th); }
  t.appendChild(tete); return t;
}
function allerALigne(ligne, col) {
  const zone = $("code"), lignes = zone.value.split("\n");
  let debut = 0; for (let i = 0; i < ligne - 1 && i < lignes.length; i++) debut += lignes[i].length + 1;
  const fin = debut + (lignes[ligne - 1] || "").length;
  zone.focus(); zone.setSelectionRange(debut + Math.max(col - 1, 0), fin);
}

async function analyser() {
  let d;
  try {
    const r = await fetch("/analyze", { method: "POST", headers: { "Content-Type": "application/json" },
                                        body: JSON.stringify({ source: $("code").value }) });
    d = await r.json();
  } catch (e) { $("statut").textContent = "Serveur injoignable"; $("statut").className = "ko"; return; }

  // Tokens
  const t = tableau(["Ligne", "Col", "Type", "Lexème"]);
  for (const k of d.tokens) { const tr = document.createElement("tr");
    cellule(tr, k.line); cellule(tr, k.col); cellule(tr, k.type); cellule(tr, k.lexeme); t.appendChild(tr); }
  $("p-tokens").replaceChildren(d.tokens.length ? t : Object.assign(document.createElement("div"), { className: "vide", textContent: "Aucun token." }));

  // Résultats
  $("rapport").textContent = d.rapport;

  // Erreurs
  const nbErr = d.diagnostics.filter((x) => x.severity === "erreur").length;
  $("onglet-erreurs").textContent = "Erreurs (" + d.diagnostics.length + ")";
  if (d.diagnostics.length) {
    const te = tableau(["Gravité", "Phase", "Ligne", "Col", "Message"]);
    for (const x of d.diagnostics) { const tr = document.createElement("tr"); tr.className = x.severity + " cliquable";
      cellule(tr, x.severity); cellule(tr, x.phase); cellule(tr, x.line); cellule(tr, x.col); cellule(tr, x.message);
      tr.addEventListener("click", () => allerALigne(x.line, x.col)); te.appendChild(tr); }
    $("p-erreurs").replaceChildren(te);
  } else {
    $("p-erreurs").replaceChildren(Object.assign(document.createElement("div"), { className: "vide", textContent: "Aucune erreur ni avertissement." }));
  }

  $("statut").textContent = nbErr ? "✘ " + nbErr + " erreur(s)" : "✔ Programme correct";
  $("statut").className = nbErr ? "ko" : "ok";
  ouvrirOnglet(nbErr ? "erreurs" : "resultats");
}
</script>
</body>
</html>
"""


@app.get("/")
def index():
    exemples = json.dumps(charger_exemples()).replace("</", "<\\/")
    return PAGE.replace("__NOM__", NOM_LANGAGE).replace("__EXEMPLES__", exemples)


@app.post("/analyze")
def analyze():
    donnees = request.get_json(silent=True) or {}
    source = donnees.get("source", "")
    if not isinstance(source, str):
        return jsonify({"erreur": "le champ 'source' doit être un texte"}), 400
    return jsonify(compiler(source).to_dict())


if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "5000")))
