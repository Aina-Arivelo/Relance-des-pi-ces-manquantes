import json
import smtplib
import subprocess
import sys
from datetime import date
from email.message import EmailMessage
from pathlib import Path

import streamlit as st

DRAFTS_DIR = Path("brouillons")
APPROVED_DIR = Path("valides")
VALIDATIONS_FILE = Path("validations.json")
SENDER = "cabinet@exemple.test"
SMTP_HOST, SMTP_PORT = "localhost", 1025  # serveur de test, rien ne part réellement


def load_json(filename, default=None):
    """Lit un fichier JSON ; renvoie la valeur par défaut s'il n'existe pas"""
    path = Path(filename)
    if not path.exists() and default is not None:
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def run_script(*args):
    """ Lance un autre script du projet et s'arrête s'il échoue"""
    subprocess.run([sys.executable, *args], check=True)


def save_decision(validations, item_id, case_number, document):
    """ Mémorise le choix de l'assistante (case_number vaut None si la pièce est écartée)"""
    validations.append({"id": item_id, "dossier": case_number, "piece": document})
    VALIDATIONS_FILE.write_text(json.dumps(validations), encoding="utf-8")


def show_review_queue(config, validations):
    """affiche les pièces « À vérifier » non encore traitées"""
    st.header("À vérifier")
    done = {item["id"] for item in validations}
    case_numbers = [case["dossier"] for case in config["dossiers"]]
    documents = sorted({doc for case in config["dossiers"] for doc in case["pieces_demandees"]})

    for index, (email_file, reason) in enumerate(load_json("a_verifier.json", default=[])):
        item_id = f"{email_file}_{index}"
        if item_id in done:
            continue
        st.write(f"**{email_file}** : {reason}")
        case_number = st.selectbox("Dossier", case_numbers, key="case_" + item_id)
        document = st.selectbox("Pièce", documents, key="doc_" + item_id)

        if st.button("Rattacher", key="attach_" + item_id):
            save_decision(validations, item_id, case_number, document)
            st.rerun()
        if st.button("Écarter", key="discard_" + item_id):
            save_decision(validations, item_id, None, document)
            st.rerun()


def show_cases(config, received, validations):
    """ État de chaque dossier : pièces reçues et manquantes"""
    st.header("Dossiers")
    for case in config["dossiers"]:
        number = case["dossier"]
        have = set(received.get(number, []))
        have |= {item["piece"] for item in validations if item["dossier"] == number}

        st.subheader(f"{number} - {case['client']}")
        for doc in case["pieces_demandees"]:
            icon = "✅" if doc in have else "❌"
            st.write(f"{icon} {doc.replace('_', ' ')}")


def send_email(draft):
    """transforme un brouillon en email et l'envoie au serveur de test."""
    header, body = draft.split("\n\n", 1)
    recipient_line, subject_line = header.splitlines()[:2]

    message = EmailMessage()
    message["From"] = SENDER
    message["To"] = recipient_line.removeprefix("À : ")
    message["Subject"] = subject_line.removeprefix("Objet : ")
    message.set_content(body)

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.send_message(message)



def show_drafts(config, today):
    """Affiche les brouillons, envoie celui que l'assistante valide et le marque comme traité."""
    st.header("Brouillons de relance")
    cases = {case["dossier"]: case for case in config["dossiers"]}

    for path in sorted(DRAFTS_DIR.glob("*.txt")):
        # Nom du fichier : <dossier>_relance<rang>.txt
        number = path.stem.split("_")[0]
        requested = date.fromisoformat(cases[number]["date_demande"])
        days = (today - requested).days
        st.info(f"J+{days} : {days} jours depuis la demande du {requested:%d/%m/%Y}")

        draft = st.text_area(path.name, path.read_text(encoding="utf-8"), height=220, key=path.name)
        if st.button("Valider et envoyer", key="send_" + path.name):
            try:
                send_email(draft)
            except OSError:
                st.error("Envoi impossible : lancez d'abord le serveur mail de test.")
                continue

            APPROVED_DIR.mkdir(exist_ok=True)
            (APPROVED_DIR / path.name).write_text(draft, encoding="utf-8")
            st.rerun()


def main():
    config = load_json("dossiers.json")
    today = st.date_input("Date du jour", date.fromisoformat(config["date_du_jour_simulee"]))

    run_script("order.py")
    run_script("suivi.py", today.isoformat())

    validations = load_json(VALIDATIONS_FILE, default=[])
    show_review_queue(config, validations)
    show_cases(config, load_json("etat.json", default={}), validations)
    show_drafts(config, today)

if __name__ == "__main__":
    main()