import io
import json
import unicodedata
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr
from pathlib import Path
import pdfplumber


TITLES = {
    "carte_identite": "carte nationale d'identite",
    "acte_mariage": "acte de mariage",
    "avis_imposition": "avis d'impot",
    "bulletin_salaire": "bulletin de paie",
    "justificatif_domicile": "justificatif de domicile",
    "contrat_travail": "contrat de travail",
    "lettre_licenciement": "lettre de licenciement",
    "kbis": "extrait kbis",
    "bail": "contrat de bail",
    "decompte_loyers": "decompte",
    "mise_en_demeure": "mise en demeure",
    "acte_deces": "acte de deces",
    "livret_famille": "livret de famille",
    "rib": "releve d'identite bancaire",
}


def normalize(text: str) -> str:
    """Nettoie le texte : accents, apostrophes, majuscules."""
    text = unicodedata.normalize("NFKD", text.replace("’", "'"))
    return text.encode("ascii", "ignore").decode().lower()


def classify(text: str) -> str | None:
    """Essaie de reconnaître le type de document à partir de son titre."""
    lines = text.strip().splitlines()
    title = normalize(lines[0]) if lines else ""
    matches = [key for key, word in TITLES.items() if word in title]
    return matches[0] if len(matches) == 1 else None


def load_config(path: str = "dossiers.json") -> dict:
    """Charge la configuration des dossiers."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def extract_text_from_pdf(payload: bytes) -> str:
    """Extrait le texte d'un PDF à partir de ses bytes."""
    with pdfplumber.open(io.BytesIO(payload)) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def process_email(path: Path, dossiers: list) -> tuple[dict, list]:
    """
    Analyse un email .eml.
    Retourne :
    - un dict {dossier: set(pièces reçues)}
    - une liste de pièces à vérifier
    """
    received = {}
    to_verify = []

    msg = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
    sender = parseaddr(msg["From"])[1].lower()
    dossier = next((d for d in dossiers if d["email"] == sender), None)

    for attachment in msg.iter_attachments():
        filename = (attachment.get_filename() or "").lower()

        if not filename.endswith(".pdf"):
            to_verify.append((path.name, "pièce non PDF"))
            continue

        text = extract_text_from_pdf(attachment.get_payload(decode=True))
        doc_type = classify(text)

        if dossier and doc_type in dossier["pieces_demandees"]:
            received.setdefault(dossier["dossier"], set()).add(doc_type)
        else:
            to_verify.append((path.name, doc_type or "type inconnu"))

    return received, to_verify


def process_mailbox(mailbox_dir: str = "boite_mail_test") -> tuple[dict, list]:
    """
    Parcourt tous les emails d'un dossier et agrège les résultats.
    """
    config = load_config()
    dossiers = config["dossiers"]

    all_received = {d["dossier"]: set() for d in dossiers}
    all_to_verify = []

    for path in sorted(Path(mailbox_dir).glob("*.eml")):
        received, to_verify = process_email(path, dossiers)

        for dossier, pieces in received.items():
            all_received[dossier].update(pieces)
        all_to_verify.extend(to_verify)

    return all_received, all_to_verify


def save_results(received: dict, to_verify: list) -> None:
    """Sauvegarde l'état et les pièces à vérifier en JSON."""
    etat = {numero: sorted(pieces) for numero, pieces in received.items()}

    Path("etat.json").write_text(
        json.dumps(etat, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )
    Path("a_verifier.json").write_text(
        json.dumps(to_verify, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )


def main():
    received, to_verify = process_mailbox()
    save_results(received, to_verify)


if __name__ == "__main__":
    main()