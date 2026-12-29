import json
import sys
from datetime import date
from pathlib import Path

DRAFTS_DIR = Path("brouillons")
APPROVED_DIR = Path("valides")


def load_json(filename, default=None):
    """Lit un fichier JSON ; renvoie la valeur par défaut s'il n'existe pas"""
    path = Path(filename)
    if not path.exists() and default is not None:
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def get_today(config):
    """La date passée en argument est prioritaire sur la date simulée"""
    value = sys.argv[1] if len(sys.argv) > 1 else config["date_du_jour_simulee"]
    return date.fromisoformat(value)


def apply_validations(received, validations):
    """Ajoute les pièces rattachées à la main par l'assistante"""
    for item in validations:
        if item["dossier"]:
            received.setdefault(item["dossier"], []).append(item["piece"])


def clear_drafts():
    """Supprime les anciens brouillons, qui peuvent être périmés"""
    DRAFTS_DIR.mkdir(exist_ok=True)
    for old_draft in DRAFTS_DIR.glob("*.txt"):
        old_draft.unlink()


def get_missing_documents(case, received):
    """Trouver les pièces demandées qui ne sont pas encore reçues."""
    have = received.get(case["dossier"], [])
    return [doc for doc in case["pieces_demandees"] if doc not in have]


def get_reminder_level(days, rules):
    """Déterminer le niveau de relance."""
    if days >= rules["relance_2_jours"]:
        return 2
    if days >= rules["relance_1_jours"]:
        return 1
    return 0


def build_draft(case, missing, level, firm_name):
    """Construire le contenu du brouillon de relance."""

    doc_list = "\n".join("- " + doc.replace("_", " ") for doc in missing)
    return (
        f"À : {case['email']}\n"
        f"Objet : Relance {level} - dossier {case['dossier']}\n\n"
        f"Bonjour,\n\nSauf erreur de notre part, il nous manque :\n{doc_list}\n\n"
        f"Merci de nous les transmettre.\nCordialement,\n\n{firm_name}\n"
    )


def main():
    config = load_json("dossiers.json")
    received = load_json("etat.json")
    apply_validations(received, load_json("validations.json", default=[]))
    today = get_today(config)
    clear_drafts()

    for case in config["dossiers"]:
        missing = get_missing_documents(case, received)
        days = (today - date.fromisoformat(case["date_demande"])).days
        level = get_reminder_level(days, config["regles_relance"])
        if not missing or level == 0:
            continue

        filename = f"{case['dossier']}_relance{level}.txt"
        if (APPROVED_DIR / filename).exists():
            continue

        draft = build_draft(case, missing, level, config["cabinet"])
        (DRAFTS_DIR / filename).write_text(draft, encoding="utf-8")
        print(case["dossier"], f"D+{days}: reminder {level} drafted")


if __name__ == "__main__":
    main()