"""Étape 1 - Préparation des documents.

PDF -> texte nettoyé -> chunks avec métadonnées -> data/chunks.json

Usage :  python ingest.py
Mettre les 3 catalogues dans le dossier `pdfs/` (ou changer PDF_DIR).
"""
import json
import re
from pathlib import Path

import pymupdf  # PyMuPDF
from langchain_text_splitters import RecursiveCharacterTextSplitter

PDF_DIR = Path("pdfs")
OUT = Path("data/chunks.json")


# début du nom de fichier -> (opérateur, nom lisible, mode d'extraction, page double ?)
#   mode "tables" : texte + tableaux détectés (documents classiques)
#   mode "rows"   : reconstruit les lignes par position (affiches / grilles en colonnes)
#   page double   : chaque page PDF contient 2 pages imprimées côte à côte -> on les sépare
SOURCES = {
    "22-00095-Brochure_tarifaire_B2C": ("inwi", "Brochure tarifaire inwi B2C", "tables", False),
    "Catalogue_des_offres_entreprises": ("Maroc Telecom", "Catalogue Entreprises Maroc Telecom 2026", "tables", True),
    "CATALOGUE_B2BEM": ("Orange", "Grille Orange Pro", "rows", False),
}

# pages sans offres (couverture, sommaire) : elles pollueraient la recherche
SKIP_PAGES = {"inwi": {1, 2, 3, 4}, "Maroc Telecom": {1, 2}, "Orange": set()}

# Corrections manuelles : infos visibles sur le PDF mais absentes du texte extractible
# (ici, les prix de la grille Orange Pro sont dessinés en image).
def _m(page, typ, text):
    return {"operateur": "Orange", "document": "Grille Orange Pro", "page": page, "type_service": typ, "text": text}


MANUAL_CHUNKS = [
    _m(1, "Mobile",
       "Forfaits Orange Pro (appels illimités vers les numéros Orange et appels et SMS illimités entre les collaborateurs) : "
       "Forfait Orange Pro 6h : 6H et 6Go + 100 SMS, 59 Dh TTC/mois. "
       "Forfait Orange Pro 15h : 15H et 15Go + 500 SMS, 99 Dh TTC/mois. "
       "Forfait Orange Pro 22h : 22H et 22Go + 500 SMS, 149 Dh TTC/mois. "
       "Forfait Orange Pro 31h : 31H et 31Go + 1000 SMS, 199 Dh TTC/mois."),
    _m(1, "Mobile",
       "Forfaits illimités Pro Orange (destinations hors numéros spéciaux et surtaxés) : "
       "Illimité Pro National : appels et SMS nationaux illimités, 25Go, 199 Dh TTC/mois. "
       "Illimité Pro National+ : appels et SMS nationaux illimités, internet illimité, 299 Dh TTC/mois. "
       "Illimité Pro Silver : appels et SMS nationaux et internationaux Z1 illimités + 1H en roaming, 65Go, 399 Dh TTC/mois. "
       "Illimité Pro Gold : appels et SMS nationaux et internationaux Z1 illimités + 1H en roaming, internet illimité + 1Go en roaming, 499 Dh TTC/mois. "
       "Illimité Pro Premium : appels et SMS nationaux et internationaux Z1 illimités + 2H en roaming, internet illimité + 2Go en roaming, 649 Dh TTC/mois."),
    _m(1, "Mobile",
       "Forfaits Pro Connect Orange (réseaux sociaux illimités à l'épuisement du forfait internet initial) : "
       "Forfait Pro Connect 11 : 1H national, 11Go, 59 Dh TTC/mois. "
       "Forfait Pro Connect 25 : 2H national, 25Go, 99 Dh TTC/mois. "
       "Forfait Pro Connect 40 : 4H national, 40Go, 149 Dh TTC/mois. "
       "Forfait Pro Connect 50 : 10H national, 50Go, 199 Dh TTC/mois."),
    _m(1, "Mobile",
       "Pass Orange Pro via recharge : Pass National (*1) : 1H à 10 Dh TTC valable 7 jours, 3H à 25 Dh TTC valable 30 jours. "
       "Pass Internet (*3) : 1Go à 10 Dh TTC valable 7 jours ; 2Go à 25 Dh TTC, 5Go à 50 Dh TTC, 10Go à 100 Dh TTC valables 30 jours. "
       "Pass International (*4) : 1H à 25 Dh TTC valable 30 jours. Recharge Flex (*5) : tous les services (internet, voix, international et SMS) à partir de 5 Dhs TTC. "
       "Pass Roaming valable 30 jours : 1H à 100 Dh TTC ; 1Go à 100 Dh TTC ; 2Go à 200 Dh TTC ; tout en un 1H + 1Go + 100 SMS à 150 Dh TTC ; tout en un 3H + 3Go + 300 SMS à 300 Dh TTC."),
    _m(2, "Internet mobile 4G/5G",
       "Business Box 4G+ Orange, 249 Dh TTC/mois : Wi-Fi illimité 4G (70Go avec débit illimité jusqu'à 12Mbps puis de 18h à 8h débit Down à 2Mbps, de 8h à 18h débit illimité jusqu'à 12Mbps), "
       "2H30 d'appels vers mobiles nationaux + fixes et mobiles internationaux Z1, appels illimités vers les fixes nationaux et les numéros de l'entreprise. "
       "Option IP Fixe 30 Dh TTC/mois, option Himaya (antivirus) 29 Dh TTC/mois, frais de mise en service 249 Dh TTC. "
       "Matériel : 0 Dh TTC avec engagement 24 mois (ou 199 Dh TTC), 699 Dh TTC sans engagement (ou 199 Dh TTC)."),
    _m(2, "Internet mobile 4G/5G",
       "Business Box 4G Premium Orange, 349 Dh TTC/mois : Wi-Fi illimité 4G, débit illimité jusqu'à 30Mbps, 10H d'appels vers mobiles et fixes nationaux et internationaux Z1, "
       "appels illimités vers les fixes nationaux et les numéros de l'entreprise. Option IP Fixe gratuite à la demande, option Himaya 29 Dh TTC/mois, frais de mise en service 249 Dh TTC. "
       "Matériel : 0 Dh TTC avec engagement 24 mois (ou 199 Dh TTC), 699 Dh TTC sans engagement (ou 199 Dh TTC). "
       "Pass National 2 Heures à 25 Dh TTC valable 7 jours ; Pass International 30 min à 20 Dh (Amérique ou Europe), 30 min à 50 Dh (Moyen-Orient), 30 min à 100 Dh (Afrique)."),
    _m(2, "Fibre et ADSL",
       "Business Box Fixe Orange, 249 Dh TTC/mois : internet illimité jusqu'à 12 Mbps, 1 ligne fixe (05), 2H30 vers mobiles nationaux, appels illimités vers les fixes nationaux et les numéros de l'entreprise, "
       "plug and play sans installation. Option IP Fixe 30 Dh TTC/mois, option Himaya 29 Dh TTC/mois, frais de mise en service 249 Dh TTC. Matériel : 0 Dh TTC avec engagement 24 mois, 699 Dh TTC sans engagement."),
    _m(2, "Fibre et ADSL",
       "Business Box Fixe+ Orange, 349 Dh TTC/mois : internet illimité jusqu'à 30 Mbps, 1 ligne fixe (05), 10H d'appels vers mobiles et fixes nationaux et internationaux Z1, "
       "appels illimités vers les fixes nationaux et les numéros de l'entreprise. Option IP Fixe gratuite à la demande, option Himaya 29 Dh TTC/mois, frais de mise en service 0 Dh TTC, "
       "installation assurée par les experts Orange, engagement 24 mois, frais d'installation offerts."),
    _m(2, "Fibre et ADSL",
       "Business Box Fibre Orange (appels gratuits et illimités vers tous les fixes nationaux et vers les numéros Orange de l'entreprise) : "
       "20 méga : internet jusqu'à 20 Mbps + 2H d'appels vers mobiles nationaux et fixes et mobiles internationaux (zone 1), 249 Dh TTC/mois, installation 150 Dh TTC, routeur 99 Dh TTC. "
       "50 méga : jusqu'à 50 Mbps + 3H, 349 Dh TTC/mois, installation 150 Dh TTC, routeur 0 Dh TTC. "
       "100 méga : jusqu'à 100 Mbps + 4H, 449 Dh TTC/mois, installation 150 Dh TTC, routeur 0 Dh TTC. "
       "200 méga : jusqu'à 200 Mbps + 6H, 649 Dh TTC/mois, installation 150 Dh TTC, routeur 0 Dh TTC."),
    _m(3, "Services entreprises",
       "Wi-Fi Pro Orange : Connect à partir de 159 Dh TTC/mois (1 à 4 bornes, 1 réseau Wi-Fi, installation sur site, RUN, fourniture d'équipement réseau, travaux de câblage, réseaux Wi-Fi supplémentaires en option). "
       "Connect Plus à partir de 249 Dh TTC/mois (en plus : portail captif personnalisé, interface de management et reporting Wi-Fi, 1 mode d'authentification)."),
    _m(3, "Services entreprises",
       "Machine-to-machine Orange : Forfait national : internet illimité en national (débit jusqu'à 256Kbps), SMS intra-flotte illimités en national + 50 SMS nationaux. "
       "Forfait national & roaming : en plus 20 Mo et 20 SMS en roaming (zones 1 à 5). "
       "Smart Fax Orange : 99 Dh TTC/mois, un vrai numéro fax commençant par 05, sans engagement, envoi de fax illimité vers tous les fax nationaux, réception illimitée. "
       "Offre valable uniquement pour les clients disposant d'une Business Box Fixe ou Business Box Fibre."),
    _m(4, "Services entreprises",
       "Pack Himaya Orange à 199 Dh TTC/mois, essai gratuit d'un mois, pour sécuriser le lien internet (technologie Fortinet) : antivirus contre les menaces connues, contrôle applicatif, filtrage web. "
       "Reporting mensuel : top applications utilisées et bloquées, top 500 URLs, top malware et attaques."),
    _m(4, "Services entreprises",
       "Google Workspace Orange : Business Starter 59 Dh HT/mois (30 Go par utilisateur, Meet jusqu'à 100 participants, endpoint management intermédiaire, pas de Vault). "
       "Business Standard 115 Dh HT/mois (2 To par utilisateur en mode partagé, Meet jusqu'à 150 participants, pas de Vault). "
       "Business Plus 175 Dh HT/mois (5 To par utilisateur en mode partagé, Meet jusqu'à 250 participants, Vault archivage, endpoint management avancé). "
       "Tous : Gmail messagerie pro (1 adresse mail pro), 1 nom de domaine national/international offert à l'activation de la 1ère licence (nom de domaine supplémentaire 20 Dhs HT/mois), Drive, Sites, Docs/Sheets/Slides, Forms, Calendar & Keep."),
]

# mots-clés pour deviner le type de service d'un chunk (ordre = priorité)
SERVICE_RULES = [
    ("Services entreprises", r"google workspace|microsoft 365|datacenter|hébergement|ddos|vpn|visioconférence|himaya|liaison louée|smart car"),
    ("Fibre et ADSL", r"fibre|adsl|ftth|box fixe|ligne fixe|business box fibre|i-dar|wifi à la maison|wi-fi à la maison"),
    ("Internet mobile 4G/5G", r"box 4g|box 5g|internet 4g|data only|modem 4g|my wifi 4g|vacay|internet mobile|vsat"),
    ("Mobile", r"forfait|tic tac|recharge|illimité pro|optimis|roaming|sms|appels|pass "),
]

splitter = RecursiveCharacterTextSplitter(
    chunk_size=900, chunk_overlap=120, separators=["\n\n", "\n", ". ", " ", ""]
)


def clean(text: str) -> str:
    text = text.replace("\u00a0", " ").replace("\u200b", "")
    text = re.sub(r"-\n(?=[a-zà-ÿ])", "", text)          # mots coupés en fin de ligne
    text = re.sub(r"[ \t]+", " ", text)
    lines = [ln.strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if ln and not re.fullmatch(r"\d{1,3}", ln)]  # numéros de page seuls
    return "\n".join(lines)


def table_to_text(table) -> str:
    """Tableau PyMuPDF -> lignes 'cellule | cellule | cellule'."""
    rows = []
    for row in table.extract():
        cells = [re.sub(r"\s+", " ", (c or "")).strip() for c in row]
        if any(cells):
            rows.append(" | ".join(cells))
    return "\n".join(rows)


def rows_text(page, clip=None, tol=5, col_gap=100, cell_gap=22) -> str:
    """Reconstruit les lignes d'une grille : les mots alignés horizontalement restent ensemble.
    ' | ' sépare deux cellules proches, ' || ' sépare deux grandes colonnes."""
    words = sorted(page.get_text("words", clip=clip), key=lambda w: ((w[1] + w[3]) / 2, w[0]))
    lines, cur, cy = [], [], None
    for w in words:
        yc = (w[1] + w[3]) / 2
        if cy is None or abs(yc - cy) <= tol:
            cur.append(w)
            cy = yc if cy is None else (cy * (len(cur) - 1) + yc) / len(cur)
        else:
            lines.append(cur)
            cur, cy = [w], yc
    if cur:
        lines.append(cur)
    out = []
    for ln in lines:
        ln.sort(key=lambda w: w[0])
        s = ln[0][4]
        for a, b in zip(ln, ln[1:]):
            gap = b[0] - a[2]
            s += (" || " if gap > col_gap else " | " if gap > cell_gap else " ") + b[4]
        out.append(s)
    return clean("\n".join(out))


def page_text(page, clip=None) -> str:
    """Texte hors tableaux + tableaux reformatés (évite de mélanger les colonnes)."""
    try:
        tables = page.find_tables(clip=clip).tables
    except Exception:
        tables = []
    boxes = [pymupdf.Rect(t.bbox) for t in tables]
    parts = []
    for x0, y0, x1, y1, txt, *_ in page.get_text("blocks", clip=clip, sort=True):
        if not txt.strip():
            continue
        r = pymupdf.Rect(x0, y0, x1, y1)
        if any(r.intersects(b) and (r & b).get_area() > 0.5 * r.get_area() for b in boxes):
            continue  # ce bloc fait partie d'un tableau
        parts.append(txt)
    text = "\n".join(parts)
    tables_txt = [table_to_text(t) for t in tables if len(t.extract()) > 1]
    return clean(text + ("\n\n" + "\n\n".join(tables_txt) if tables_txt else ""))


def guess_service(text: str) -> str:
    """Catégorie la plus représentée (nombre de mots-clés trouvés), 'Autre' si aucun."""
    low = text.lower()
    scores = {service: len(re.findall(rx, low)) for service, rx in SERVICE_RULES}
    best = max(scores, key=scores.get)
    return best if scores[best] else "Autre"


def build_chunks():
    chunks = []
    for pdf in sorted(PDF_DIR.glob("*.pdf")):
        key = next((k for k in SOURCES if pdf.name.startswith(k)), None)
        if not key:
            print(f"Ignoré (pas un catalogue) : {pdf.name}")
            continue
        operateur, doc_name, mode, spread = SOURCES[key]
        with pymupdf.open(pdf) as doc:
            for num, page in enumerate(doc, start=1):
                if num in SKIP_PAGES.get(operateur, ()):
                    continue
                r = page.rect
                zones = [pymupdf.Rect(0, 0, r.width / 2, r.height), pymupdf.Rect(r.width / 2, 0, r.width, r.height)] \
                    if spread else [None]
                for z, clip in enumerate(zones):
                    shown = num   # numéro de page du PDF (celui affiché par le lecteur PDF)
                    text = rows_text(page, clip) if mode == "rows" else page_text(page, clip)
                    if len(text) < 40:
                        continue
                    for part in splitter.split_text(text):
                        chunks.append({
                            "id": f"{operateur}-p{shown}-{len(chunks)}",
                            "text": part,
                            "metadata": {
                                "operateur": operateur,
                                "document": doc_name,
                                "page": shown,
                                "type_service": guess_service(part),
                            },
                        })
    for m in MANUAL_CHUNKS:
        meta = {k: v for k, v in m.items() if k != "text"}
        chunks.append({"id": f"{m['operateur']}-manuel-{len(chunks)}", "text": m["text"], "metadata": meta})
    return chunks


if __name__ == "__main__":
    chunks = build_chunks()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(chunks, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(chunks)} chunks enregistrés dans {OUT}")
    for op in ("inwi", "Maroc Telecom", "Orange"):
        n = sum(c["metadata"]["operateur"] == op for c in chunks)
        print(f"  {op:14s} {n} chunks")
    types = {}
    for c in chunks:
        t = c["metadata"]["type_service"]
        types[t] = types.get(t, 0) + 1
    print("  par type :", types)
