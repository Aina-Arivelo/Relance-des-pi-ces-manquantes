# Relance des pièces manquantes

Outil pour un cabinet d'avocats : il lit les emails des clients, reconnaît les pièces jointes PDF d'après leur contenu, suit les pièces reçues et manquantes par dossier, et prépare des relances qu'un humain valide avant envoi.

## Installation (Linux ou WSL)

Prérequis : Python 3.9 ou plus récent, avec `venv`. Sur Debian ou Ubuntu :

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip
```

Récupérez le projet, puis ouvrez un terminal dans son dossier :

```bash
cd Relance-des-pi-ces-manquantes
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirement.txt
```

Le dossier doit contenir :

```
app.py             interface Streamlit
order.py         lecture des emails et classement des pièces
suivi.py           calcul des relances et brouillons
dossiers.json      dossiers, règles de relance, date simulée
boite_mail_test/   emails .eml
requirement.txt    dépendances
```

## Lancement

Il faut deux terminaux, ouverts dans le dossier du projet, avec l'environnement activé (`source .venv/bin/activate`).

Terminal 1, le serveur mail de test (il affiche les messages sans les distribuer) :

```bash
python -m aiosmtpd -n -l localhost:1025
```

Terminal 2, l'interface :

```bash
streamlit run app.py
```

Ouvrez l'adresse affichée (en général http://localhost:8501).

## Utilisation

1. **À vérifier** : rattachez à un dossier, ou écartez, les pièces que l'outil n'a pas classées seul.
2. **Dossiers** : consultez les pièces reçues (✅) et manquantes (❌).
3. **Brouillons** : relisez, corrigez si besoin, puis cliquez sur « Valider et envoyer (test) ».

La date du jour vient du champ `date_du_jour_simulee` de `dossiers.json` et reste modifiable dans l'interface.

Les scripts peuvent aussi être lancés sans interface :

```bash
python order.py
python suivi.py              # date de dossiers.json
python suivi.py 2026-12-21   # autre date
```

### Repartir de zéro

Cette commande efface les décisions de l'assistante, les relances validées et les fichiers générés :

```bash
rm -rf etat.json a_verifier.json validations.json brouillons valides
```

## Choix techniques

| Choix | Pourquoi | Alternative écartée |
|---|---|---|
| Python | Bibliothèques adaptées aux emails et aux PDF | JavaScript |
| `pdfplumber` | Extraction simple du texte des PDF | OCR, qui ne traite ici aucun besoin observé |
| Fichiers JSON | Suffisants pour une démonstration | Base de données |
| Streamlit | Interface rapide à écrire | Django, FastAPI |
| Validation avant envoi | Aucun message ne part sans un clic | Envoi automatique |

## Limites connues

- Le nom figurant sur la pièce n'est pas comparé à celui du client.
- Les PDF scannés sans texte ne sont pas reconnus (pas d'OCR).
- Seule la première ligne du document sert au classement.
- La validité des pièces (expiration, ancienneté) n'est pas contrôlée.
- Le corps des emails n'est pas analysé.
- Les décisions « À vérifier » sont identifiées par le nom de l'email et la position dans la liste : un changement de la boîte mail peut les décaler.
- Si la première relance n'a pas été envoyée avant J+15, seule la seconde est proposée.
- Pas de comptes utilisateurs ni d'historique daté des actions.

## Avec plus de temps

1. Mise à jour automatique si le client envoie les pièces manquantes.
2. Ajouter des tests automatiques à partir d'un tableau des résultats attendus.
3. Ajouter un OCR pour les scans.
4. Remplacer les fichiers JSON par une base de données SQL, avec un identifiant stable par pièce et un historique.
5. Contrôler les dates de validité.
6. Ajouter l'authentification et la protection des données, indispensables avant tout usage réel.
7. Ajouter une section d'importation de Mail sur l'interface.