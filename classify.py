import unicodedata

TITRES = {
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


def normaliser(texte):
    texte = unicodedata.normalize("NFKD", texte.replace("’", "'"))
    return texte.encode("ascii", "ignore").decode().lower()


def classer(texte):
    lignes = texte.strip().splitlines()
    titre = normaliser(lignes[0]) if lignes else ""
    trouves = [t for t, mot in TITRES.items() if mot in titre]
    return trouves[0] if len(trouves) == 1 else None
