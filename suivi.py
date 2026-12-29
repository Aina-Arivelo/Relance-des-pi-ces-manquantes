import json, sys
from datetime import date
from pathlib import Path

config = json.loads(Path("dossiers.json").read_text(encoding="utf-8"))
etat = json.loads(Path("etat.json").read_text(encoding="utf-8"))
aujourdhui = date.fromisoformat(
    sys.argv[1] if len(sys.argv) > 1 else config["date_du_jour_simulee"])
regles = config["regles_relance"]
sortie = Path("brouillons")
sortie.mkdir(exist_ok=True)

v = Path("validations.json")
for x in json.loads(v.read_text(encoding="utf-8")) if v.exists() else []:
    if x["dossier"]:
        etat[x["dossier"]].append(x["piece"])
for ancien in sortie.glob("*.txt"):
    ancien.unlink()

for d in config["dossiers"]:
    numero = d["dossier"]
    manquantes = [p for p in d["pieces_demandees"] if p not in etat[numero]]
    jours = (aujourdhui - date.fromisoformat(d["date_demande"])).days
    if not manquantes or jours < regles["relance_1_jours"]:
        continue
    rang = 2 if jours >= regles["relance_2_jours"] else 1
    if Path("valides", f"{numero}_relance{rang}.txt").exists():
        continue
    liste = "\n".join("- " + p.replace("_", " ") for p in manquantes)
    texte = (f"À : {d['email']}\n"
             f"Objet : Relance {rang} - dossier {numero}\n\n"
             f"Bonjour,\n\nSauf erreur de notre part, il nous manque :\n{liste}\n\n"
             f"Merci de nous les transmettre.\nCordialement \n\n{config['cabinet']}\n")
    (sortie / f"{numero}_relance{rang}.txt").write_text(texte, encoding="utf-8")
    print(numero, f"J+{jours} : brouillon relance {rang}")
