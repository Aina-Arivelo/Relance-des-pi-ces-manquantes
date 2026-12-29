import json, subprocess, sys
from datetime import date
from pathlib import Path
import streamlit as st

def lire(nom, defaut):
    p = Path(nom)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else defaut

config = lire("dossiers.json", None)
jour = st.date_input("Date du jour", date.fromisoformat(config["date_du_jour_simulee"]))
subprocess.run([sys.executable, "suivi.py", jour.isoformat()], check=True)

etat = lire("etat.json", {})
validations = lire("validations.json", [])
traites = {x["id"] for x in validations}
types = sorted({p for d in config["dossiers"] for p in d["pieces_demandees"]})

st.header("À vérifier")
for i, (email, raison) in enumerate(lire("a_verifier.json", [])):
    cle = f"{email}_{i}"
    if cle in traites:
        continue
    st.write(f"**{email}** : {raison}")
    dossier = st.selectbox("Dossier", [d["dossier"] for d in config["dossiers"]], key="d" + cle)
    piece = st.selectbox("Pièce", types, key="p" + cle)
    rattacher = st.button("Rattacher", key="r" + cle)
    ecarter = st.button("Écarter", key="e" + cle)
    if rattacher or ecarter:
        validations.append({"id": cle, "dossier": dossier if rattacher else None, "piece": piece})
        Path("validations.json").write_text(json.dumps(validations), encoding="utf-8")
        st.rerun()

st.header("Dossiers")
for d in config["dossiers"]:
    n = d["dossier"]
    recues = set(etat[n]) | {x["piece"] for x in validations if x["dossier"] == n}
    st.subheader(f"{n} - {d['client']}")
    for p in d["pieces_demandees"]:
        st.write(("✅ " if p in recues else "❌ ") + p.replace("_", " "))

st.header("Brouillons de relance")
for f in sorted(Path("brouillons").glob("*.txt")):
    texte = st.text_area(f.name, f.read_text(encoding="utf-8"), height=220, key=f.name)
    if st.button("Valider", key="v" + f.name):
        Path("valides").mkdir(exist_ok=True)
        Path("valides", f.name).write_text(texte, encoding="utf-8")
        st.rerun()