import io
import json
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr
from pathlib import Path

import pdfplumber

from classify import classer

config = json.loads(Path("dossiers.json").read_text(encoding="utf-8"))
dossiers = config["dossiers"]
recues = {d["dossier"]: set() for d in dossiers}
a_verifier = []

for chemin in sorted(Path("boite_mail_test").glob("*.eml")):
    msg = BytesParser(policy=policy.default).parsebytes(chemin.read_bytes())
    expediteur = parseaddr(msg["From"])[1].lower()
    dossier = next((d for d in dossiers if d["email"] == expediteur), None)
    for piece in msg.iter_attachments():
        if not (piece.get_filename() or "").lower().endswith(".pdf"):
            a_verifier.append((chemin.name, "pièce non PDF"))
            continue
        with pdfplumber.open(io.BytesIO(piece.get_payload(decode=True))) as pdf:
            texte = "\n".join(p.extract_text() or "" for p in pdf.pages)
        type_piece = classer(texte)
        if dossier and type_piece in dossier["pieces_demandees"]:
            recues[dossier["dossier"]].add(type_piece)
        else:
            a_verifier.append((chemin.name, type_piece or "type inconnu"))

for d in dossiers:
    r = recues[d["dossier"]]
    print( d["dossier"], "| reçues :", sorted(r), "| manquantes :", [p for p in d["pieces_demandees"] if p not in r],
    )
print("À vérifier :", a_verifier)


etat = {numero: sorted(pieces) for numero, pieces in recues.items()}
Path("etat.json").write_text(json.dumps(etat, indent=2), encoding="utf-8")
Path("a_verifier.json").write_text(json.dumps(a_verifier), encoding="utf-8")
