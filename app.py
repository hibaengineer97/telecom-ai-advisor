"""Telecom AI Advisor - application Streamlit (3 pages) branchée sur le RAG (rag.py).

Lancer :  streamlit run app.py
Prérequis : python ingest.py  puis  python rag.py  (voir README.md)
"""
import html
import re

import streamlit as st

st.set_page_config(page_title="Telecom AI Advisor", page_icon="📡", layout="wide",
                   initial_sidebar_state="collapsed")

# ================================================================== données
OPS = {"inwi": "#7B2D8E", "Maroc Telecom": "#D7192D", "Orange": "#FF7900"}
TYPES = ["Mobile", "Fibre et ADSL", "Internet mobile 4G/5G", "Services entreprises"]
TYPE_UNIT = {"Mobile": "Go", "Fibre et ADSL": "Mbps", "Internet mobile 4G/5G": "Go", "Services entreprises": None}
PAGES = ["Présentation", "Opérateurs", "Offres", "Assistant", "Paramètres", "Connexion"]
SORTS = ["Meilleur rapport qualité/prix", "Prix croissant", "Prix décroissant"]

D_INWI = "Brochure inwi B2C"
D_MT = "Catalogue Entreprises Maroc Telecom"
D_OR = "Grille Orange Pro"

FOLLOWUPS = ["Laquelle est la moins chère ?", "Compare-les dans un tableau", "Laquelle me conseilles-tu ?", "Quelle est la source de ces prix ?"]
SUGGESTIONS = [
    "Quelles sont les offres mobiles proposées par les trois opérateurs ?",
    "Quelles sont les offres data pour entreprises proposées par les trois opérateurs ?",
    "Quelle offre recommandez-vous pour une entreprise ayant besoin d’une connexion Internet professionnelle ?",
]

PROFILES = {
    "inwi": {
        "aud": "Grand public", "doc": D_INWI,
        "tag": "Forfaits, Tic Tac, fibre et 4G",
        "intro": "La brochure fournie présente des offres mobiles sans abonnement (Tic Tac, facturé à la seconde) "
                 "et avec abonnement, ainsi que le Wi-Fi à la maison : fibre optique, ADSL, i-dar duo, vacay-wifi et internet 4G.",
        "points": ["Forfaits mobiles de 49 à 499 DH, avec plafonnement à 0 DH possible",
                   "Tic Tac : un tarif national unique, quel que soit l’opérateur appelé",
                   "Fibre de 249 à 649 DH/mois, avec 8 jours satisfait ou remboursé",
                   "Partage du volume internet 4G avec 5 lignes mobiles inwi"],
    },
    "Maroc Telecom": {
        "aud": "Entreprises", "doc": D_MT,
        "tag": "Mobile, fibre jusqu’à 1 Gbps, réseaux et cloud",
        "intro": "Le catalogue Entreprises couvre le mobile (Optimis, Illimités, Illimités 5G), le fixe, Internet "
                 "(fibre, ADSL Pro, 4G+/5G, satellite), les réseaux d’entreprise (VPN IP, Ethernet) et le cloud.",
        "points": ["Forfaits mobiles dès 49 DH TTC/mois (engagement 24 mois)",
                   "Fibre optique de 100 Mbps à 1 Gbps",
                   "Box 5G jusqu’à 200 Mb/s",
                   "Cloud : Google Workspace, Microsoft 365, hébergement datacenter, sécurité DDoS"],
    },
    "Orange": {
        "aud": "Entreprises", "doc": D_OR,
        "tag": "Forfaits Pro, Business Box et sécurité",
        "intro": "La grille Orange Pro propose des forfaits mobiles (Orange Pro, Illimités Pro, Pro Connect), "
                 "des Business Box (4G, Fixe, Fibre), le Wi-Fi Pro, le fax et le pack de sécurité Himaya.",
        "points": ["Forfaits mobiles de 59 à 649 DH TTC/mois",
                   "Business Box Fibre de 20 à 200 méga, dès 249 DH/mois",
                   "Appels illimités vers les numéros Orange et entre collaborateurs",
                   "Pack Himaya et Google Workspace pour la sécurité et la collaboration"],
    },
}


def _o(op, typ, name, price, qty, detail, doc, page, unit="DH/mois"):
    return dict(op=op, type=typ, name=name, price=price, qty=qty, qu=TYPE_UNIT[typ],
                detail=detail, doc=doc, page=page, unit=unit)


# Offres relevées dans les catalogues (la maquette sera remplacée par le RAG)
OFFERS = [
    # ---- Mobile
    _o("inwi", "Mobile", "Forfait 11 Go + 1h", 49, 11, "1h d’appels, 11 Go, WhatsApp illimité après épuisement du solde internet.", D_INWI, 32),
    _o("inwi", "Mobile", "Forfait 25 Go + 1h", 99, 25, "1h d’appels, 25 Go, WhatsApp illimité après épuisement du solde internet.", D_INWI, 32),
    _o("inwi", "Mobile", "Forfait 44 Go + 4h", 199, 44, "4h d’appels, 44 Go, WhatsApp illimité après épuisement du solde internet.", D_INWI, 33),
    _o("Maroc Telecom", "Mobile", "Forfait FIE 300 min + 6 Go", 49, 6, "300 minutes et 6 Go. Tarif avec engagement de 24 mois.", D_MT, 12),
    _o("Maroc Telecom", "Mobile", "Forfait FIE 660 min + 11 Go", 69, 11, "660 minutes et 11 Go. Tarif avec engagement de 24 mois.", D_MT, 12),
    _o("Maroc Telecom", "Mobile", "Optimis plafonné 900 min + 15 Go", 89, 15, "900 minutes et 15 Go, avec option de plafonnement. Engagement de 24 mois.", D_MT, 8),
    _o("Maroc Telecom", "Mobile", "Illimité National 5G", 220, 50, "Appels nationaux illimités, 50 Go, 1000 SMS, roaming 1 Go + 60 min. Engagement de 24 mois.", D_MT, 14),
    _o("Orange", "Mobile", "Forfait Pro Connect 11", 59, 11, "1h en national, 11 Go, réseaux sociaux illimités après épuisement du forfait internet.", D_OR, 1),
    _o("Orange", "Mobile", "Forfait Pro Connect 25", 99, 25, "2h en national, 25 Go, réseaux sociaux illimités après épuisement du forfait internet.", D_OR, 1),
    _o("Orange", "Mobile", "Forfait Pro Connect 40", 149, 40, "4h en national, 40 Go, réseaux sociaux illimités après épuisement du forfait internet.", D_OR, 1),
    _o("Orange", "Mobile", "Forfait Pro Connect 50", 199, 50, "10h en national, 50 Go, réseaux sociaux illimités après épuisement du forfait internet.", D_OR, 1),
    # ---- Fibre et ADSL
    _o("inwi", "Fibre et ADSL", "Fibre 50 Mbps", 249, 20, "50 Mbps pendant 3 mois puis 20 Mbps. Fixes nationaux illimités, 2h vers les mobiles. Engagement de 12 mois.", D_INWI, 49),
    _o("inwi", "Fibre et ADSL", "Fibre 100 Mbps", 349, 20, "100 Mbps pendant 3 mois puis 20 Mbps. Fixes nationaux illimités, 3h vers les mobiles.", D_INWI, 49),
    _o("inwi", "Fibre et ADSL", "Fibre 200 Mbps", 449, 20, "200 Mbps pendant 3 mois puis 20 Mbps. 4h vers les mobiles nationaux et l’international Zone 1.", D_INWI, 49),
    _o("inwi", "Fibre et ADSL", "Fibre 200 Mbps permanents", 649, 200, "200 Mbps sans baisse de débit. 6h vers les mobiles nationaux et l’international Zone 1.", D_INWI, 49),
    _o("Maroc Telecom", "Fibre et ADSL", "Fibre Optique 100 Mbps", 400, 100, "Ligne fixe gratuite, fixes nationaux illimités, 10h vers le mobile dont 2h vers l’international Zone 1.", D_MT, 22),
    _o("Maroc Telecom", "Fibre et ADSL", "Fibre Optique 200 Mbps", 500, 200, "Ligne fixe gratuite, fixes nationaux illimités, 20h vers le mobile dont 4h vers l’international Zone 1.", D_MT, 22),
    _o("Maroc Telecom", "Fibre et ADSL", "Fibre Optique 1 Gbps", 1000, 1000, "Ligne fixe gratuite, fixes nationaux illimités, 50h vers le mobile dont 10h vers l’international Zone 1.", D_MT, 22),
    _o("Maroc Telecom", "Fibre et ADSL", "ADSL Pro 20 Mb/s", 399, 20, "Internet ADSL illimité jusqu’à 20 Mb/s, nom de domaine et messagerie. Engagement de 6 mois.", D_MT, 22),
    _o("Orange", "Fibre et ADSL", "Business Box Fibre 20 méga", 249, 20, "2h d’appels mobiles nationaux et fixes/mobiles Zone 1. Installation 150 DH, routeur 99 DH.", D_OR, 2),
    _o("Orange", "Fibre et ADSL", "Business Box Fibre 50 méga", 349, 50, "3h d’appels mobiles nationaux et fixes/mobiles Zone 1. Installation 150 DH.", D_OR, 2),
    _o("Orange", "Fibre et ADSL", "Business Box Fibre 100 méga", 449, 100, "4h d’appels mobiles nationaux et fixes/mobiles Zone 1. Installation 150 DH.", D_OR, 2),
    _o("Orange", "Fibre et ADSL", "Business Box Fibre 200 méga", 649, 200, "6h d’appels mobiles nationaux et fixes/mobiles Zone 1. Installation 150 DH.", D_OR, 2),
    # ---- Internet mobile 4G/5G
    _o("inwi", "Internet mobile 4G/5G", "Internet 4G 15 Go", 99, 15, "Forfait internet 4G avec ou sans engagement, partage avec 5 lignes mobiles inwi.", D_INWI, 57),
    _o("inwi", "Internet mobile 4G/5G", "Internet 4G 30 Go", 199, 30, "Forfait internet 4G avec ou sans engagement, partage avec 5 lignes mobiles inwi.", D_INWI, 57),
    _o("inwi", "Internet mobile 4G/5G", "Internet 4G 60 Go", 399, 60, "Forfait internet 4G avec ou sans engagement, partage avec 5 lignes mobiles inwi.", D_INWI, 57),
    _o("Maroc Telecom", "Internet mobile 4G/5G", "Data Only 30 Go + 60 min", 72, 30, "Internet 4G+/5G, 60 minutes vers le national et l’international. Engagement de 24 mois.", D_MT, 23),
    _o("Maroc Telecom", "Internet mobile 4G/5G", "Data Only 60 Go + 60 min", 139, 60, "Internet 4G+/5G, 60 minutes vers le national et l’international. Engagement de 24 mois.", D_MT, 23),
    _o("Maroc Telecom", "Internet mobile 4G/5G", "Data Only 135 Go + 60 min", 307, 135, "Internet 4G+/5G, 60 minutes vers le national et l’international. Engagement de 24 mois.", D_MT, 23),
    _o("Orange", "Internet mobile 4G/5G", "Business Box 4G+", 249, 70, "Wi-Fi illimité 4G (70 Go à débit jusqu’à 12 Mbps), 2h30 d’appels, fixes nationaux illimités.", D_OR, 2),
    _o("Orange", "Internet mobile 4G/5G", "Business Box 4G Premium", 349, None, "Wi-Fi illimité 4G jusqu’à 30 Mbps, 10h d’appels vers mobiles et fixes nationaux et international Z1.", D_OR, 2),
    # ---- Services entreprises
    _o("Maroc Telecom", "Services entreprises", "Google Workspace Business Starter", 85, None, "Messagerie professionnelle, stockage cloud et documents en ligne. Sans engagement.", D_MT, 28, "DH HT/utilisateur/mois"),
    _o("Maroc Telecom", "Services entreprises", "Google Workspace Business Standard", 165, None, "Suite Google avec fonctions avancées. Sans engagement.", D_MT, 28, "DH HT/utilisateur/mois"),
    _o("Maroc Telecom", "Services entreprises", "Microsoft 365 Business Essentiel", 60, None, "Messagerie professionnelle et outils de collaboration. Engagement de 12 mois.", D_MT, 29, "DH HT/utilisateur/mois"),
    _o("Maroc Telecom", "Services entreprises", "Microsoft 365 Business Premium", 120, None, "Suite Microsoft 365 complète pour l’entreprise. Engagement de 12 mois.", D_MT, 29, "DH HT/utilisateur/mois"),
    _o("Orange", "Services entreprises", "Google Workspace Business Starter", 59, None, "30 Go par utilisateur, visioconférence jusqu’à 100 participants, nom de domaine offert.", D_OR, 4, "DH HT/utilisateur/mois"),
    _o("Orange", "Services entreprises", "Google Workspace Business Standard", 115, None, "2 To partagés par utilisateur, visioconférence jusqu’à 150 participants.", D_OR, 4, "DH HT/utilisateur/mois"),
    _o("Orange", "Services entreprises", "Google Workspace Business Plus", 175, None, "5 To partagés par utilisateur, 250 participants, archivage Vault.", D_OR, 4, "DH HT/utilisateur/mois"),
]


LANGS = {"Automatique (langue de la question)": None, "Français": "français", "Arabe": "arabe",
         "Darija": "darija marocaine", "Anglais": "anglais"}

# ================================================================== logique
def score(o):
    """Quantité obtenue pour 10 DH (None si l’offre n’a pas de quantité mesurable)."""
    return o["qty"] / o["price"] * 10 if o["qty"] else None


def ranked(offers):
    return sorted(offers, key=lambda o: (score(o) is None, -(score(o) or 0), o["price"]))


def filtered(ops, types, budget):
    return [o for o in OFFERS
            if (not ops or o["op"] in ops) and (not types or o["type"] in types)
            and (not budget or o["price"] <= budget)]


def fmt(x):
    return f"{x:.1f}".replace(".", ",")


def get_answer(question, ops, types, budget, history=None):
    """Étape 3 : recherche ChromaDB -> prompt -> LLM -> réponse avec sources (voir rag.py)."""
    try:
        import inspect
        import rag
        options = dict(k=st.session_state.get("set_k"), reply_lang=LANGS.get(st.session_state.get("set_lang")),
                       history=[(h["q"], h.get("text")) for h in (history or []) if h.get("sources")])
        accepted = inspect.signature(rag.answer).parameters           # tolère une ancienne version de rag.py
        return rag.answer(question, ops, types, budget, **{k: v for k, v in options.items() if k in accepted})
    except Exception as e:  # clé API manquante, base absente, Ollama éteint...
        msg = str(e) if e.__class__.__name__ == "RAGError" else f"{e.__class__.__name__} : {e}"
        return {"text": f"**L'assistant n'a pas pu répondre.** {msg}", "offers": [], "sources": [], "tags": []}


# ================================================================== état
DEFAULTS = {"off_type": None, "show_f": False, "dark": False, "op_sel": "Maroc Telecom", "set_lang": "Automatique (langue de la question)", "set_k": 12, "set_extraits": True, "user": None, "page": PAGES[0], "f_ops": [], "f_types": [], "f_budget": 0, "q": "", "history": [], "sort": SORTS[0]}
for _k, _v in DEFAULTS.items():
    st.session_state.setdefault(_k, _v)
    st.session_state[_k] = st.session_state[_k]  # garde les valeurs d’une page à l’autre


def go(page, ops=None):
    st.session_state["page"] = page
    if ops is not None:
        st.session_state["f_ops"] = ops
        if page == "Opérateurs" and ops:
            st.session_state["op_sel"] = ops[0]


def reset_filters():
    st.session_state["f_ops"], st.session_state["f_types"], st.session_state["f_budget"] = [], [], 0


def ask_example(q):
    st.session_state["pending"] = q


def submit_question():
    """Appelé quand on clique sur Envoyer ou qu'on appuie sur Entrée : mémorise la question puis vide le champ."""
    st.session_state["pending"] = st.session_state["q"]
    st.session_state["q"] = ""


# ================================================================== thème clair / sombre
LIGHT = dict(ink="#0E1B2C", paper="#F5F7FA", line="#DCE2E9", muted="#5B6877", card="#FFFFFF", text2="#2A3746",
             chip="#E9EDF2", bar="#EBEEF2", on_ink="#FFFFFF", ink_hover="#1c3049", blob="#E7ECF3")
DARK = dict(ink="#E8EDF3", paper="#0C131B", line="#2A3745", muted="#93A1B1", card="#151F2A", text2="#C5D0DC",
            chip="#233140", bar="#26333F", on_ink="#0C131B", ink_hover="#FFFFFF", blob="#16222E")

NATIVE = """
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] { background:var(--paper) !important; }
label, label *, [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] *, [data-testid="stSlider"] *,
[data-baseweb="tab"] p, [data-testid="stToggle"] *, [data-testid="stCaptionContainer"] *,
.stMarkdown, .stMarkdown p, .stMarkdown li, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, [data-testid="stWidgetLabel"] p,
[data-testid="stCaptionContainer"], [data-testid="stText"], .stMarkdown strong { color:var(--ink) !important; }
[data-baseweb="select"], [data-baseweb="select"] > div, [data-baseweb="select"] > div > div, [data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="textarea"],
textarea, input { background:var(--card) !important; color:var(--ink) !important; border-color:var(--line) !important; }
textarea::placeholder, input::placeholder { color:var(--muted) !important; opacity:1 !important; }
[data-baseweb="select"] svg, [data-testid="stNumberInput"] svg { fill:var(--ink) !important; }
[data-baseweb="popover"] > div, [data-baseweb="menu"], [role="listbox"] { background:var(--card) !important; color:var(--ink) !important; }
[role="option"], [role="option"] * { color:var(--ink) !important; }
[role="option"]:hover, [aria-selected="true"][role="option"] { background:var(--chip) !important; }
[data-baseweb="select"] div, [data-testid="stMultiSelect"] div, [data-testid="stSelectbox"] div { background-color:var(--card) !important; }
[data-testid="stMultiSelect"] [data-baseweb="tag"], [data-baseweb="select"] [data-baseweb="tag"] { background-color:var(--chip) !important; }
[data-testid="stMultiSelect"] div[class*="st-"] { border-color:var(--line) !important; }
[data-testid="InputInstructions"], [data-testid="InputInstructions"] * { color:var(--muted) !important; background:transparent !important; }
[data-baseweb="tag"] span, [data-baseweb="tag"] svg { color:var(--ink) !important; fill:var(--ink) !important; }
[data-testid="stExpander"] details { background:var(--card) !important; border-color:var(--line) !important; }
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary * { color:var(--ink) !important; }
[data-testid="stForm"] { border-color:var(--line) !important; background:var(--card) !important; }
[data-testid="stNumberInput"] button { background:var(--chip) !important; color:var(--ink) !important; }
.stMarkdown table { border-color:var(--line) !important; }
.stMarkdown th { background:var(--chip) !important; color:var(--ink) !important; border-color:var(--line) !important; }
.stMarkdown td { color:var(--ink) !important; border-color:var(--line) !important; }
.stMarkdown hr { border-color:var(--line) !important; }
[data-testid="stAlert"] * { color:#0E1B2C !important; }
[data-testid="stVerticalBlockBorderWrapper"] { border-color:var(--line) !important; background:var(--card); border-radius:10px; }
[data-testid="stTabs"] [data-baseweb="tab-list"] { border-bottom:1px solid var(--line); }
.stButton>button[kind="primary"] { background:var(--ink) !important; color:var(--on-ink) !important; border-color:var(--ink) !important; }
.stButton>button[kind="primary"] p { color:var(--on-ink) !important; }
[data-testid="stRadio"] label:has(input:checked), [data-testid="stRadio"] label:has(input:checked) * { color:var(--on-ink) !important; }
label[data-testid="stRadioOption"]:not(:has(input:checked)) div:has(> div:empty) { background-color:var(--card) !important; border-color:#8D9AAA !important; }
[data-testid="stCheckbox"] label:has(input:not(:checked)) > div:not(:has(p)) { background-color:#8D9AAA !important; }
[data-testid="stTab"] p { color:var(--ink) !important; }
[data-testid="stTab"][aria-selected="true"] p { color:#C8102E !important; }
.srow b { display:block; font-size:1rem; }
.srow span { color:var(--muted) !important; font-size:.9rem; line-height:1.4; }
[data-testid="stToggle"] p { color:var(--ink) !important; }
"""


def theme_css():
    t = DARK if st.session_state.get("dark") else LIGHT
    root = ":root{" + "".join(f"--{k.replace('_', '-')}:{v};" for k, v in t.items()) + "}"
    dark_extra = (".offer .o-price, .offer .o-op { color:color-mix(in srgb, var(--c) 58%, #fff) !important; }"
                  '.stApp [class*="st-key-opb_"] button:not([kind="primary"]), .stApp [class*="st-key-ofb_"] button:not([kind="primary"]) { color:color-mix(in srgb, var(--bc) 60%, #fff) !important; }'
                  if st.session_state.get("dark") else "")
    return root + NATIVE + dark_extra


# ================================================================== style
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,600;12..96,800&family=Hanken+Grotesk:wght@400;500;600&display=swap');
:root { --ink:#0E1B2C; --paper:#F5F7FA; --line:#DCE2E9; --muted:#5B6877; }
html, body, [class*="css"], .stApp, .stMarkdown, button, input, textarea { font-family:'Hanken Grotesk',sans-serif; color:var(--ink); }
h1,h2,h3,.brand span,.o-price,.opname,.ptitle { font-family:'Bricolage Grotesque',sans-serif !important; letter-spacing:-0.02em; }
.stApp { background:var(--paper); }
header[data-testid="stHeader"], #MainMenu, footer, [data-testid="stSidebar"], [data-testid="collapsedControl"], [data-testid="stToolbar"] { display:none !important; }
.block-container { max-width:1120px; padding-top:1.2rem; padding-bottom:5rem; }

.nav { display:flex; justify-content:space-between; align-items:center; padding:8px 0 14px; }
.brand { display:flex; align-items:center; gap:10px; }
.brand span { font-weight:800; font-size:1.15rem; }
.pill { font-size:.82rem; padding:5px 12px; border:1px solid var(--line); border-radius:999px; color:var(--muted); background:var(--card); }
[data-testid="stRadio"] [role="radiogroup"] { gap:8px; flex-wrap:wrap; }
[data-testid="stRadio"] label { background:var(--card); border:1px solid var(--line); border-radius:999px; padding:8px 22px; margin:0; cursor:pointer; }
[data-testid="stRadio"] label > div:first-child { display:none; }
[data-testid="stRadio"] label p { font-weight:600; font-size:.95rem; }
[data-testid="stRadio"] label:has(input:checked) { background:var(--ink); border-color:var(--ink); }
[data-testid="stRadio"] label:has(input:checked) p { color:var(--on-ink); }

.hero { display:flex; align-items:center; justify-content:space-between; gap:40px; padding:34px 0 22px; }
.hero h1 { font-size:3rem; line-height:1.05; font-weight:800; margin:0 0 14px; max-width:620px; }
.hero p { font-size:1.1rem; line-height:1.55; color:var(--muted); max-width:520px; margin:0; }
.hero > svg { flex:0 0 auto; width:340px; max-width:36vw; height:auto; }
@media (max-width:820px){ .hero{flex-direction:column;align-items:flex-start} .hero h1{font-size:2.2rem} .hero > svg{max-width:100%;width:100%} }

.ptitle { font-size:2rem; font-weight:800; margin:18px 0 4px; }
.psub { color:var(--muted); margin:0 0 14px; max-width:46rem; line-height:1.5; }
.h-sec { font-size:1.05rem; font-weight:600; margin:22px 0 10px; }
.count { font-size:.82rem; font-weight:500; color:var(--muted); background:var(--chip); border-radius:999px; padding:2px 10px; margin-left:6px; }
.stMultiSelect label p, .stNumberInput label p, .stSelectbox label p, .stTextArea label p { font-size:.85rem; font-weight:600; color:var(--muted); }

.opband { display:flex; align-items:baseline; gap:14px; flex-wrap:wrap; margin:34px 0 4px; padding:14px 18px; background:var(--card); border:1px solid var(--line); border-left:8px solid var(--c); border-radius:6px; }
.opname { font-size:1.7rem; font-weight:800; color:var(--c); }
.optag { color:var(--muted); font-size:1rem; flex:1; }
.about { display:grid; grid-template-columns:1.1fr 1fr; gap:26px; background:var(--card); border:1px solid var(--line); border-radius:6px; padding:6px 22px 16px; margin-top:8px; }
.about p { line-height:1.6; color:var(--text2); margin:0; }
.about ul { margin:22px 0 0; padding-left:18px; line-height:1.7; color:var(--text2); }
@media (max-width:820px){ .about{grid-template-columns:1fr} .about ul{margin-top:0} }

.stButton>button { text-align:left; background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px 18px; height:auto; white-space:normal; color:var(--ink); font-weight:500; line-height:1.4; }
.stButton>button>div { justify-content:flex-start; text-align:left; }
.stButton>button:hover { border-color:var(--ink); color:var(--ink); background:var(--card); }
.stButton>button:focus-visible { outline:2px solid var(--ink); outline-offset:2px; }
.stFormSubmitButton>button { background:var(--ink); color:var(--on-ink); border-color:var(--ink); justify-content:center; }
.stFormSubmitButton>button p { color:var(--on-ink); }
.stFormSubmitButton>button:hover { background:var(--ink-hover); color:var(--on-ink); border-color:var(--ink-hover); }

.grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(250px,1fr)); gap:14px; margin:8px 0 6px; }
.offer { position:relative; background:var(--card); border:1px solid var(--line); border-top:4px solid var(--c); border-radius:6px; padding:16px 18px 14px; display:flex; flex-direction:column; }
.badge { position:absolute; top:-13px; right:12px; background:var(--ink); color:var(--on-ink); font-size:.78rem; font-weight:600; padding:3px 11px; border-radius:999px; }
.o-top { display:flex; justify-content:space-between; align-items:center; gap:8px; }
.o-op { font-weight:600; font-size:.9rem; color:var(--c); }
.tag { font-size:.76rem; color:var(--muted); border:1px solid var(--line); border-radius:999px; padding:2px 9px; background:var(--card); margin-right:6px; display:inline-block; }
.o-name { font-weight:600; font-size:1.05rem; margin:6px 0 8px; }
.o-price { font-size:2.1rem; font-weight:800; line-height:1; }
.o-price small { font-family:'Hanken Grotesk',sans-serif; font-size:.85rem; font-weight:500; color:var(--muted); letter-spacing:0; }
.o-m { display:flex; flex-direction:column; margin-top:10px; font-size:.95rem; }
.o-m span { font-size:.82rem; color:var(--muted); }
.o-bar { height:5px; background:var(--bar); border-radius:3px; margin:12px 0 4px; overflow:hidden; }
.o-bar i { display:block; height:100%; background:var(--c); }
.o-bud { font-size:.8rem; color:var(--muted); margin-bottom:6px; }
.offer p { font-size:.92rem; line-height:1.5; color:var(--text2); margin:12px 0; flex:1; }
.o-src { font-size:.82rem; color:var(--muted); border-top:1px solid var(--line); padding-top:8px; margin-top:6px; }

.chip { display:inline-flex; align-items:center; gap:8px; padding:4px 12px 4px 10px; border:1px solid var(--line); background:var(--card); border-radius:999px; margin:6px 8px 0 0; font-size:.86rem; }
.chip i { width:9px; height:9px; border-radius:50%; display:inline-block; }
.qb { background:var(--ink); color:var(--on-ink); border-radius:14px 14px 2px 14px; padding:12px 18px; margin:26px 0 6px auto; width:fit-content; max-width:80%; line-height:1.5; }
[data-testid="stChatMessage"] { background:transparent; padding:8px 0; }
.empty { background:var(--card); border:1px dashed var(--line); border-radius:8px; padding:26px; text-align:center; color:var(--muted); margin:14px 0; }
.foot { color:var(--muted); font-size:.85rem; margin-top:34px; padding-top:14px; border-top:1px solid var(--line); line-height:1.6; }

.opband { align-items:center; }
.opicon { width:46px; height:46px; flex:0 0 auto; align-self:center; }
.steps { display:grid; grid-template-columns:repeat(3,1fr); gap:14px; margin:6px 0 4px; }
.step { background:var(--card); border:1px solid var(--line); border-radius:10px; padding:16px 18px; display:flex; gap:14px; align-items:center; }
.step svg { width:52px; height:52px; flex:0 0 auto; }
.step b { display:block; font-family:'Bricolage Grotesque',sans-serif; font-size:1.02rem; margin-bottom:2px; }
.step span { color:var(--muted); font-size:.9rem; line-height:1.4; }
@media (max-width:820px){ .steps{grid-template-columns:1fr} }

.pres { display:grid; grid-template-columns:1.15fr .85fr; gap:28px; align-items:center; background:var(--card);
  border:1px solid var(--line); border-top:6px solid var(--c); border-radius:16px; padding:30px 32px; margin:22px 0 10px; }
.pres.flip .pres-art { order:-1; }
.pres-tag { display:inline-block; font-size:.78rem; font-weight:700; letter-spacing:.06em; text-transform:uppercase;
  color:var(--c); border:1.5px solid var(--c); border-radius:999px; padding:3px 12px; }
.pres h2 { font-family:'Bricolage Grotesque',sans-serif; font-size:2.6rem; line-height:1.05; margin:12px 0 8px; color:var(--c) !important; }
.pres-lead { color:var(--text2); font-size:1.02rem; line-height:1.55; margin:0 0 18px; }
.pres-stats { display:grid; grid-template-columns:repeat(3,1fr); gap:10px; margin-bottom:16px; }
.pres-stats div { background:var(--paper); border:1px solid var(--line); border-radius:10px; padding:12px 12px 10px; }
.pres-stats b { display:block; font-family:'Bricolage Grotesque',sans-serif; font-size:1.45rem; color:var(--c); line-height:1.1; }
.pres-stats span { display:block; color:var(--muted); font-size:.8rem; line-height:1.3; margin-top:4px; }
.pres ul { margin:0 0 12px 18px; padding:0; color:var(--text2); line-height:1.6; }
.pres-ideal { background:var(--paper); border-left:4px solid var(--c); border-radius:6px; padding:10px 14px; color:var(--text2); font-size:.95rem; }
.pres-art svg { width:100%; height:auto; display:block; }
.pres-art { background:var(--blob); border-radius:14px; padding:10px; }
@media (max-width:900px){ .pres{grid-template-columns:1fr} .pres.flip .pres-art{order:0} .pres-stats{grid-template-columns:1fr} }

.chat-title { font-family:'Bricolage Grotesque',sans-serif; font-size:1.5rem; font-weight:800; }
.empty-hero { text-align:center; padding:34px 0 18px; }
.empty-hero svg { width:74px; height:74px; margin-bottom:6px; }
.empty-hero h1 { font-family:'Bricolage Grotesque',sans-serif; font-size:2.3rem; margin:6px 0 8px; }
.empty-hero p { color:var(--muted); max-width:560px; margin:0 auto; line-height:1.55; }
[class*="st-key-sg"] button { min-height:120px; align-items:flex-start; text-align:left; border-radius:14px !important;
  padding:16px 18px !important; line-height:1.45; font-weight:500; }
[class*="st-key-sg"] button:hover { border-color:var(--ink) !important; }
[data-testid="stChatMessage"] { background:transparent !important; padding:6px 0 !important; }
[data-testid="stChatMessageAvatarAssistant"], [data-testid="stChatMessageAvatarUser"] { background:var(--chip) !important; }
[data-testid="stBottom"], [data-testid="stBottom"] > div { background:var(--paper) !important; }
[data-testid="stChatInput"] { background:var(--card) !important; border:1.5px solid var(--line) !important; border-radius:18px !important;
  box-shadow:0 4px 18px rgba(0,0,0,.06); }
[data-testid="stChatInput"] > div, [data-testid="stChatInput"] div[data-baseweb] { background:transparent !important; border:none !important; }
[data-testid="stChatInput"] textarea { color:var(--ink) !important; background:transparent !important; font-size:1rem; }
[data-testid="stChatInput"]:focus-within { border-color:var(--ink) !important; }
[data-testid="stChatInputSubmitButton"] { background:var(--ink) !important; color:var(--on-ink) !important; border-radius:12px !important; }
[data-testid="stChatInputSubmitButton"] svg { fill:var(--on-ink) !important; color:var(--on-ink) !important; }
[data-testid="stPopover"] > button, button[data-testid="stPopoverButton"] { background:var(--card) !important; color:var(--ink) !important;
  border:1px solid var(--line) !important; border-radius:10px !important; }
[data-testid="stPopover"] > button *, button[data-testid="stPopoverButton"] * { color:var(--ink) !important; }
.stButton > button:disabled { opacity:.55 !important; }
.stButton > button:disabled, .stButton > button:disabled * { color:var(--muted) !important; background:var(--card) !important; }
[class*="st-key-sg"] button { height:auto !important; }
[class*="st-key-sg"] button p, [class*="st-key-sg"] button div { white-space:normal !important; overflow:visible !important; text-overflow:clip !important; text-align:left !important; }
[data-testid="stBottomBlockContainer"] { max-width:960px !important; margin:0 auto !important; padding-left:0 !important; padding-right:0 !important; }
.chat-hint { text-align:center; color:var(--muted); font-size:.8rem; margin:4px 0 0; }
.qb { margin:22px 0 10px auto !important; }

.stApp [class*="st-key-opb_"] button { height:78px; border-radius:16px !important; border:2.5px solid var(--bc) !important;
  background:var(--card) !important; color:var(--bc) !important; justify-content:center; }
.stApp [class*="st-key-opb_"] button p, .stApp [class*="st-key-opb_"] button * { color:inherit !important; font-size:1.2rem !important;
  font-weight:800 !important; font-family:'Bricolage Grotesque',sans-serif !important; text-align:center !important; }
.stApp [class*="st-key-opb_"] button[kind="primary"] { background:var(--bc) !important; color:#fff !important; box-shadow:0 8px 22px color-mix(in srgb, var(--bc) 35%, transparent); }
.stApp [class*="st-key-opb_"] button[kind="primary"], .stApp [class*="st-key-opb_"] button[kind="primary"] * { color:#fff !important; }
.stApp [class*="st-key-opb_"] button div { justify-content:center !important; width:100%; }
.stApp [class*="st-key-opb_"] button:hover { transform:translateY(-1px); }
.st-key-opb_mt { --bc:#D7192D; } .st-key-opb_orange { --bc:#FF7900; } .st-key-opb_inwi { --bc:#7B2D8E; }
.ophero { display:grid; grid-template-columns:1.15fr .85fr; gap:26px; align-items:center; margin:18px 0 8px; padding:30px 34px;
  border-radius:20px; background:linear-gradient(135deg, var(--c), color-mix(in srgb, var(--c) 68%, #000)); }
.stMarkdown .ophero, .stMarkdown .ophero div, .stMarkdown .ophero span { color:#fff !important; }
.ophero .ophead { display:flex; align-items:center; gap:14px; }
.ophero .ophead svg { width:62px; height:62px; flex:0 0 auto; background:#fff; border-radius:50%; padding:0; }
.ophero .opbig { font-family:'Bricolage Grotesque',sans-serif; font-size:3rem; font-weight:800; line-height:1; letter-spacing:-.02em; }
.ophero .optagx { display:inline-block; border:1.5px solid rgba(255,255,255,.85); border-radius:999px; padding:2px 12px; font-size:.78rem; font-weight:700;
  letter-spacing:.06em; text-transform:uppercase; margin-bottom:6px; }
.ophero .oplead { margin:16px 0 18px; line-height:1.55; font-size:1.02rem; opacity:.96; }
.ophero .opstats { display:grid; grid-template-columns:repeat(3,1fr); gap:10px; }
.ophero .opstats div { background:rgba(255,255,255,.16); border:1px solid rgba(255,255,255,.3); border-radius:12px; padding:12px; }
.ophero .opstats b { display:block; font-family:'Bricolage Grotesque',sans-serif; font-size:1.4rem; line-height:1.1; }
.ophero .opstats span { display:block; font-size:.78rem; opacity:.92; margin-top:4px; line-height:1.3; }
.ophero .ophero-art { background:var(--card); border-radius:16px; padding:10px; }
.ophero .ophero-art svg { width:100%; height:auto; display:block; background:none; border-radius:0; }
@media (max-width:900px){ .ophero{grid-template-columns:1fr} .ophero .opstats{grid-template-columns:1fr} }

.o-price { color:var(--c); }
.stApp [class*="st-key-ofb_"] button { height:64px; border-radius:14px !important; border:2.5px solid var(--bc) !important;
  background:var(--card) !important; color:var(--bc) !important; }
.stApp [class*="st-key-ofb_"] button, .stApp [class*="st-key-ofb_"] button * { font-family:'Bricolage Grotesque',sans-serif !important;
  font-weight:800 !important; font-size:1.1rem !important; justify-content:center !important; text-align:center !important; }
.stApp [class*="st-key-ofb_"] button * { color:inherit !important; }
.stApp [class*="st-key-ofb_"] button[kind="primary"], .stApp [class*="st-key-ofb_"] button[kind="primary"] * { color:#fff !important; }
.stApp [class*="st-key-ofb_"] button[kind="primary"] { background:var(--bc) !important; box-shadow:0 8px 22px color-mix(in srgb, var(--bc) 32%, transparent); }
.st-key-ofb_all { --bc:#0E1B2C; } .st-key-ofb_mt { --bc:#D7192D; } .st-key-ofb_orange { --bc:#FF7900; } .st-key-ofb_inwi { --bc:#7B2D8E; }
.opstrip { display:flex; align-items:center; gap:14px; margin:14px 0 6px; padding:14px 20px; border-radius:14px; color:#fff;
  background:linear-gradient(135deg, var(--c), color-mix(in srgb, var(--c) 68%, #000)); }
.stMarkdown .opstrip, .stMarkdown .opstrip div, .stMarkdown .opstrip span, .stMarkdown .opstrip b { color:#fff !important; }
.opstrip svg { width:46px; height:46px; flex:0 0 auto; background:#fff; border-radius:50%; }
.opstrip b { font-family:'Bricolage Grotesque',sans-serif; font-size:1.7rem; line-height:1; display:block; }
.opstrip span.t { font-size:.8rem; letter-spacing:.06em; text-transform:uppercase; opacity:.92; }
.opstrip .n { margin-left:auto; font-weight:700; background:rgba(255,255,255,.2); border-radius:999px; padding:4px 14px; }
.ophero.flip .ophero-art { order:-1; }
.pres-more { display:grid; grid-template-columns:1.1fr 1fr; gap:26px; background:var(--tint); border:1px solid var(--line);
  border-left:6px solid var(--c); border-radius:14px; padding:18px 24px; margin:0 0 10px; }
.pres-more ul { margin:0 0 0 18px; padding:0; line-height:1.75; color:var(--text2); }
.pres-more .ideal { color:var(--text2); line-height:1.55; align-self:center; border-left:4px solid var(--c); padding-left:14px; }
@media (max-width:900px){ .pres-more{grid-template-columns:1fr} .ophero.flip .ophero-art{order:0} }
.stApp .st-key-pres_mt button { background:#D7192D !important; border-color:#D7192D !important; }
.stApp .st-key-pres_orange button { background:#FF7900 !important; border-color:#FF7900 !important; }
.stApp .st-key-pres_inwi button { background:#7B2D8E !important; border-color:#7B2D8E !important; }
.stApp [class*="st-key-pres_"] button, .stApp [class*="st-key-pres_"] button * { color:#fff !important; font-weight:700 !important; }
.stApp [class*="st-key-pres_"] button { padding:10px 22px !important; border-radius:12px !important; margin:0 0 26px; }

[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] * { background:transparent !important; }
.fhead { font-family:'Bricolage Grotesque',sans-serif; font-weight:800; font-size:1.05rem; margin:0 0 2px; }
.fsub { color:var(--muted); font-size:.85rem; margin:0 0 6px; }
[data-testid="stButtonGroup"] button { border:1.5px solid var(--line) !important; background:var(--card) !important; color:var(--ink) !important;
  border-radius:999px !important; padding:6px 16px !important; font-weight:600 !important; min-height:38px; transition:all .15s; }
[data-testid="stButtonGroup"] button * { color:inherit !important; font-weight:600 !important; font-size:.92rem !important; }
[data-testid="stButtonGroup"] button:hover { border-color:var(--accent, var(--ink)) !important; }
[data-testid="stButtonGroup"] button[aria-pressed="true"], [data-testid="stButtonGroup"] button[aria-checked="true"] { background:var(--accent, var(--ink)) !important; border-color:var(--accent, var(--ink)) !important; color:var(--on-accent, var(--on-ink)) !important; }
[data-testid="stButtonGroup"] button[aria-pressed="true"] *, [data-testid="stButtonGroup"] button[aria-checked="true"] * { color:var(--on-accent, var(--on-ink)) !important; }
[data-testid="stSlider"] div[data-rac][style*="position: absolute"] { background:var(--accent, var(--ink)) !important; box-shadow:none !important; }
[data-testid="stSlider"] [data-testid="stSliderThumbValue"], [data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"] { color:var(--muted) !important; }
.stApp .st-key-f_reset button { border-radius:999px !important; font-size:.85rem; padding:4px 14px !important; }

.stApp [class*="st-key-fu_"] button { border-radius:999px !important; font-size:.9rem; padding:8px 14px !important; }
.stApp [class*="st-key-fu_"] button:hover { border-color:var(--accent, var(--ink)) !important; }
.askbar { font-family:'Bricolage Grotesque',sans-serif; font-weight:800; font-size:1.05rem; margin:0 0 2px; }
.themebox { display:flex; justify-content:flex-end; }
[data-testid="stRadio"] label p { color:var(--ink); }
[data-testid="stRadio"] label:has(input:checked) p { color:var(--on-ink); }
</style>
""",
    unsafe_allow_html=True,
)

st.markdown(f"<style>{theme_css()}</style>", unsafe_allow_html=True)


# ================================================================== composants
def card(o, budget=0, badge=None):
    c, sc = OPS[o["op"]], score(o)
    b = f'<div class="badge">{badge}</div>' if badge else ""
    m = f'<div class="o-m"><b>{o["qty"]:g} {o["qu"]}</b><span>{fmt(sc)} {o["qu"]} pour 10 DH</span></div>' if sc else ""
    bar = ""
    if budget:
        pct = min(100, round(o["price"] / budget * 100))
        bar = f'<div class="o-bar"><i style="width:{pct}%"></i></div><div class="o-bud">{pct} % de votre budget</div>'
    return (f'<div class="offer" style="--c:{c}">{b}'
            f'<div class="o-top"><span class="o-op">{o["op"]}</span><span class="tag">{o["type"]}</span></div>'
            f'<div class="o-name">{o["name"]}</div>'
            f'<div class="o-price">{o["price"]}<small> {o["unit"]}</small></div>{m}{bar}'
            f'<p>{o["detail"]}</p></div>')


def grid(items):
    """items : liste de (offre, budget, badge)."""
    return '<div class="grid">' + "".join(card(o, b, bd) for o, b, bd in items) + "</div>"


def chips(offers):
    seen, out = set(), ""
    for o in offers:
        k = (o["op"], o["doc"], o["page"])
        if k not in seen:
            seen.add(k)
            out += f'<span class="chip"><i style="background:{OPS[o["op"]]}"></i>{o["op"]} : {o["doc"]}, p.{o["page"]}</span>'
    return out


def title(h, sub):
    st.markdown(f'<h2 class="ptitle">{h}</h2><p class="psub">{sub}</p>', unsafe_allow_html=True)


# ================================================================== illustrations (SVG intégrés)
HERO_SVG = (
    '<svg viewBox="0 0 400 270" fill="none" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="200" cy="138" r="118" fill="var(--blob)"/>'
    '<path d="M84 214 Q200 252 316 214" stroke="var(--line)" stroke-width="4"/>'
    # antennes / ondes à gauche
    '<path d="M138 106 a44 44 0 0 0 0 64" stroke="#7B2D8E" stroke-width="5"/>'
    '<path d="M118 90 a68 68 0 0 0 0 96" stroke="#D7192D" stroke-width="5"/>'
    '<path d="M98 74 a92 92 0 0 0 0 128" stroke="#FF7900" stroke-width="5"/>'
    # ondes à droite
    '<path d="M262 106 a44 44 0 0 1 0 64" stroke="#7B2D8E" stroke-width="5"/>'
    '<path d="M282 90 a68 68 0 0 1 0 96" stroke="#D7192D" stroke-width="5"/>'
    '<path d="M302 74 a92 92 0 0 1 0 128" stroke="#FF7900" stroke-width="5"/>'
    # téléphone
    '<rect x="158" y="52" width="84" height="170" rx="16" fill="var(--card)" stroke="var(--ink)" stroke-width="4"/>'
    '<rect x="168" y="72" width="64" height="124" rx="7" fill="var(--paper)"/>'
    '<rect x="188" y="58" width="24" height="5" rx="2.5" fill="var(--ink)" stroke="none"/>'
    '<rect x="174" y="82" width="52" height="18" rx="5" fill="#7B2D8E" stroke="none"/>'
    '<rect x="174" y="106" width="52" height="18" rx="5" fill="#D7192D" stroke="none"/>'
    '<rect x="174" y="130" width="52" height="18" rx="5" fill="#FF7900" stroke="none"/>'
    '<rect x="174" y="154" width="34" height="8" rx="4" fill="var(--line)" stroke="none"/>'
    '<rect x="174" y="168" width="44" height="8" rx="4" fill="var(--line)" stroke="none"/>'
    '<circle cx="200" cy="210" r="4" fill="var(--line)" stroke="none"/>'
    # bulles
    '<g stroke="none" font-family="Bricolage Grotesque,sans-serif" font-weight="800" text-anchor="middle">'
    '<rect x="276" y="34" width="64" height="34" rx="17" fill="#7B2D8E"/><text x="308" y="57" font-size="18" fill="#fff">5G</text>'
    '<rect x="52" y="52" width="66" height="34" rx="17" fill="#D7192D"/><text x="85" y="75" font-size="17" fill="#fff">50 Go</text>'
    '<rect x="288" y="206" width="70" height="34" rx="17" fill="#FF7900"/><text x="323" y="229" font-size="17" fill="#fff">99 DH</text>'
    '<circle cx="66" cy="214" r="22" fill="var(--card)" stroke="var(--ink)" stroke-width="3.5"/>'
    '<text x="66" y="221" font-size="19" fill="var(--ink)">DH</text></g>'
    '</svg>')


def op_icon(op):
    c = OPS[op]
    glyph = {
        "inwi": '<rect x="19" y="12" width="18" height="32" rx="4"/><path d="M24 18h8"/><circle cx="28" cy="38" r="1.6" fill="#fff"/>',
        "Maroc Telecom": '<path d="M28 23 20 46M28 23l8 23M23 38h10M25 31h6"/><circle cx="28" cy="19" r="2.4" fill="#fff"/>'
                         '<path d="M21 14a10 10 0 0 0 0 10M35 14a10 10 0 0 1 0 10"/>',
        "Orange": '<rect x="12" y="32" width="32" height="12" rx="3"/><circle cx="19" cy="38" r="1.6" fill="#fff"/>'
                  '<circle cx="25" cy="38" r="1.6" fill="#fff"/><path d="M28 32v-5M21 21a10 10 0 0 1 14 0M24.5 24.5a5 5 0 0 1 7 0"/>',
    }[op]
    return (f'<svg class="opicon" viewBox="0 0 56 56" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true"><circle cx="28" cy="28" r="28" fill="{c}" stroke="none"/>{glyph}</svg>')


def steps_html():
    ic = lambda body: ('<svg viewBox="0 0 56 56" fill="none" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
                       '<circle cx="28" cy="28" r="27" fill="var(--blob)" stroke="none"/>' + body + '</svg>')
    cards = [
        (ic('<circle cx="25" cy="25" r="10" stroke="var(--ink)"/><path d="M33 33l9 9" stroke="#D7192D"/>'),
         "Décrivez votre besoin", "Posez votre question avec vos mots, l’assistant cherche dans les trois catalogues."),
        (ic('<rect x="12" y="18" width="32" height="22" rx="5" stroke="var(--ink)"/><path d="M12 26h32" stroke="#FF7900"/>'
            '<circle cx="36" cy="33" r="2.4" fill="#7B2D8E" stroke="none"/>'),
         "Comparez et filtrez", "Opérateur, type d’offre et budget maximal : gardez seulement ce qui vous convient."),
        (ic('<path d="M19 12h14l6 6v26H19z" stroke="var(--ink)"/><path d="M33 12v7h6M24 28h11M24 34h11" stroke="#7B2D8E"/>'),
         "Vérifiez la source", "Chaque prix indique le catalogue et la page d’où il vient."),
    ]
    return '<div class="steps">' + "".join(f'<div class="step">{i}<div><b>{t}</b><span>{d}</span></div></div>'
                                          for i, t, d in cards) + "</div>"


# ================================================================== présentation des opérateurs
INK = "var(--ink)"


def _arcs(cx, cy, c, r=(14, 26, 38), w=4):
    return "".join(f'<path d="M{cx - x} {cy + x * .55} a{x} {x} 0 0 1 {2 * x} 0" stroke="{c}" stroke-width="{w}" fill="none"/>' for x in r)


def op_art(op):
    c = OPS[op]
    head = '<svg viewBox="0 0 400 280" fill="none" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    if op == "inwi":      # téléphone + recharge, maison connectée
        body = (
            f'<circle cx="200" cy="140" r="122" fill="{c}" opacity=".10"/>'
            f'<path d="M232 154 300 98l68 56" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="246" y="152" width="108" height="92" rx="6" fill="var(--card)" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="288" y="192" width="26" height="52" rx="4" fill="{c}"/>'
            f'<rect x="258" y="170" width="22" height="20" rx="3" fill="var(--line)"/><rect x="322" y="170" width="22" height="20" rx="3" fill="var(--line)"/>'
            + _arcs(300, 62, c, (12, 24, 36)) +
            f'<path d="M150 180C190 200 210 190 246 200" stroke="{c}" stroke-width="4" stroke-dasharray="2 9"/>'
            f'<rect x="52" y="46" width="104" height="188" rx="18" fill="var(--card)" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="64" y="70" width="80" height="140" rx="8" fill="var(--paper)"/>'
            f'<rect x="72" y="82" width="64" height="20" rx="6" fill="{c}"/><rect x="72" y="110" width="64" height="12" rx="5" fill="var(--line)"/>'
            f'<rect x="72" y="130" width="46" height="12" rx="5" fill="var(--line)"/><rect x="88" y="52" width="24" height="5" rx="2.5" fill="{INK}"/>'
            f'<g transform="rotate(-9 150 200)"><rect x="104" y="168" width="104" height="64" rx="10" fill="{c}"/>'
            f'<text x="156" y="197" font-family="Bricolage Grotesque,sans-serif" font-weight="800" font-size="22" text-anchor="middle" fill="#fff">Recharge</text>'
            f'<text x="156" y="220" font-family="Bricolage Grotesque,sans-serif" font-weight="800" font-size="20" text-anchor="middle" fill="#fff">5 DH</text></g>')
    elif op == "Maroc Telecom":   # immeubles d'entreprise, antenne, cloud
        win = "".join(f'<rect x="{x}" y="{y}" width="9" height="9" rx="2" fill="var(--line)"/>' for x in (212, 232) for y in range(126, 230, 24))
        win += "".join(f'<rect x="{x}" y="{y}" width="9" height="9" rx="2" fill="var(--line)"/>' for x in (278, 298) for y in range(98, 230, 24))
        win += "".join(f'<rect x="{x}" y="{y}" width="9" height="9" rx="2" fill="var(--line)"/>' for x in (338, 356) for y in range(148, 230, 24))
        body = (
            f'<circle cx="200" cy="140" r="122" fill="{c}" opacity=".10"/>'
            f'<path d="M30 244H380" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="200" y="112" width="58" height="132" rx="4" fill="var(--card)" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="268" y="84" width="56" height="160" rx="4" fill="var(--card)" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="332" y="134" width="46" height="110" rx="4" fill="var(--card)" stroke="{INK}" stroke-width="5"/>' + win +
            f'<path d="M96 244 118 112 140 244M104 206h28M109 170h18" stroke="{INK}" stroke-width="5"/>'
            f'<circle cx="118" cy="100" r="7" fill="{c}"/>'
            f'<path d="M96 80a30 30 0 0 1 0-0M99 70a26 26 0 0 0 0 36M86 60a40 40 0 0 0 0 56M137 70a26 26 0 0 1 0 36M150 60a40 40 0 0 1 0 56" stroke="{c}" stroke-width="5"/>'
            f'<path d="M258 60a18 18 0 0 1 4-35 26 26 0 0 1 48 6 16 16 0 0 1 2 29z" fill="var(--card)" stroke="{c}" stroke-width="5"/>'
            f'<rect x="284" y="46" width="30" height="5" rx="2.5" fill="{c}"/><rect x="284" y="58" width="22" height="5" rx="2.5" fill="{c}" opacity=".6"/>'
            f'<rect x="150" y="30" width="74" height="34" rx="17" fill="{c}"/>'
            f'<text x="187" y="53" font-family="Bricolage Grotesque,sans-serif" font-weight="800" font-size="17" text-anchor="middle" fill="#fff">1 Gbps</text>')
    else:                  # Orange : box Wi-Fi, bouclier, mallette pro
        body = (
            f'<circle cx="200" cy="140" r="122" fill="{c}" opacity=".12"/>'
            f'<path d="M150 170 134 90M250 170 266 90" stroke="{INK}" stroke-width="6"/>'
            f'<circle cx="134" cy="86" r="6" fill="{c}"/><circle cx="266" cy="86" r="6" fill="{c}"/>'
            + _arcs(200, 100, c, (16, 30, 44), 5) +
            f'<rect x="96" y="170" width="208" height="62" rx="14" fill="var(--card)" stroke="{INK}" stroke-width="6"/>'
            f'<circle cx="132" cy="201" r="6" fill="{c}"/><circle cx="154" cy="201" r="6" fill="{INK}"/><circle cx="176" cy="201" r="6" fill="var(--line)"/>'
            f'<rect x="206" y="196" width="76" height="10" rx="5" fill="var(--line)"/>'
            f'<path d="M332 62 368 74v32c0 24-16 38-36 48-20-10-36-24-36-48V74z" fill="{c}" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M314 106l13 13 24-28" stroke="#fff" stroke-width="7"/>'
            f'<rect x="30" y="196" width="84" height="56" rx="10" fill="{c}" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M58 196v-10a8 8 0 0 1 8-8h14a8 8 0 0 1 8 8v10M30 220h84" stroke="{INK}" stroke-width="5"/>'
            f'<rect x="64" y="214" width="16" height="12" rx="3" fill="#fff"/>')
    return head + body + "</svg>"


PRES = {
    "inwi": dict(
        tag="Grand public",
        lead="Mobile, Internet à la maison et recharges : la brochure inwi s’adresse aux particuliers, avec des offres sans abonnement comme avec abonnement.",
        stats=[("49 DH", "forfait mobile dès, par mois"), ("249 DH", "fibre optique dès, par mois"), ("5 DH", "recharge minimale")],
        ideal="Idéal pour un particulier qui veut un forfait ou une recharge, ou Internet à la maison."),
    "Maroc Telecom": dict(
        tag="Entreprises",
        lead="Le catalogue Entreprises 2026 couvre le mobile, le fixe, Internet, les réseaux d’entreprise et le cloud, des petites structures aux grands comptes.",
        stats=[("49 DH", "forfait mobile dès, TTC/mois (24 mois)"), ("1 Gbps", "débit maximal de la fibre"), ("200 Mb/s", "débit maximal de la Box 5G")],
        ideal="Idéal pour une entreprise qui a besoin d’une flotte mobile, d’une connexion fibre ou de services réseau et cloud."),
    "Orange": dict(
        tag="Professionnels",
        lead="La grille Orange Pro rassemble forfaits mobiles, Business Box, Wi-Fi Pro et sécurité pour les professionnels.",
        stats=[("59 DH", "forfait Orange Pro dès, TTC/mois"), ("200 méga", "fibre Business Box, jusqu’à"), ("29 DH", "option Himaya, TTC/mois")],
        ideal="Idéal pour un professionnel qui veut regrouper mobile, box Internet et sécurité."),
}


def op_hero_html(op, flip=False):
    c, q = OPS[op], PRES[op]
    stats = "".join(f"<div><b>{v}</b><span>{l}</span></div>" for v, l in q["stats"])
    return (f'<div class="ophero{" flip" if flip else ""}" style="--c:{c}"><div><div class="ophead">{logo(op) if logo_file(op) else op_icon(op)}<div>'
            f'<span class="optagx">{q["tag"]}</span><div class="opbig">{op}</div></div></div>'
            f'<div class="oplead">{q["lead"]}</div><div class="opstats">{stats}</div></div>'
            f'<div class="ophero-art">{op_art(op)}</div></div>')


def pres_more_html(op):
    c, p, q = OPS[op], PROFILES[op], PRES[op]
    tint = OP_TINT[op][2] if st.session_state.get("dark") else OP_TINT[op][0]
    pts = "".join(f"<li>{x}</li>" for x in p["points"])
    return (f'<div class="pres-more" style="--c:{c};--tint:{tint}"><ul>{pts}</ul><div class="ideal">{q["ideal"]}</div></div>')


def pres_html(op, flip):
    p, q = PROFILES[op], PRES[op]
    stats = "".join(f"<div><b>{v}</b><span>{l}</span></div>" for v, l in q["stats"])
    pts = "".join(f"<li>{x}</li>" for x in p["points"])
    return (f'<section class="pres{" flip" if flip else ""}" style="--c:{OPS[op]}"><div>'
            f'<span class="pres-tag">{q["tag"]}</span><h2>{op}</h2><p class="pres-lead">{q["lead"]}</p>'
            f'<div class="pres-stats">{stats}</div><ul>{pts}</ul><div class="pres-ideal">{q["ideal"]}</div></div>'
            f'<div class="pres-art">{op_art(op)}</div></section>')


def page_presentation():
    st.markdown(
        '<div class="hero"><div><h1>Trois opérateurs, un seul assistant.</h1>'
        "<p>Découvrez inwi, Maroc Telecom et Orange, puis laissez l’assistant comparer leurs offres "
        "à partir des catalogues fournis.</p></div>" + HERO_SVG + "</div>", unsafe_allow_html=True)
    for i, (key, op) in enumerate(OP_ORDER):
        st.markdown(op_hero_html(op, flip=i % 2 == 1) + pres_more_html(op), unsafe_allow_html=True)
        st.button(f"Voir les offres de {op}", key=f"pres_{key}", on_click=go, args=("Opérateurs", [op]))
    st.markdown('<div class="h-sec">Comment ça marche</div>' + steps_html(), unsafe_allow_html=True)


# ================================================================== pages
OP_ORDER = [("mt", "Maroc Telecom"), ("orange", "Orange"), ("inwi", "inwi")]
OP_TINT = {   # (fond clair, reflet clair, fond sombre, reflet sombre)
    "inwi": ("#F7F1FA", "#EBDDF1", "#150E1D", "#241632"),
    "Maroc Telecom": ("#FDF1F2", "#F8DCDF", "#1D0E11", "#321519"),
    "Orange": ("#FFF5EA", "#FFE4C7", "#1D1409", "#33200C"),
}


def op_theme_css(op):
    """Thème complet de l'opérateur : couleur de fond, menu, titres, prix, bouton."""
    c = OPS[op]
    bg_l, bl_l, bg_d, bl_d = OP_TINT[op]
    dark = st.session_state.get("dark")
    bg, blob = (bg_d, bl_d) if dark else (bg_l, bl_l)
    tc = {"inwi": "#C98BDD", "Maroc Telecom": "#FF6B7A", "Orange": "#FFA24D"}[op] if dark else c   # couleur du texte, plus claire en mode sombre
    return (f":root{{--paper:{bg};--blob:{blob};--accent:{c};--on-accent:#fff;}}"
            f'[data-testid="stRadio"] label:has(input:checked){{background:{c} !important;border-color:{c} !important;}}'
            f'[data-testid="stRadio"] label:has(input:checked), [data-testid="stRadio"] label:has(input:checked) *{{color:#fff !important;}}'
            f".h-sec{{color:{tc} !important;}} .o-price{{color:{tc} !important;}} .offer .o-name{{color:var(--ink);}}"
            f".about{{border-left:6px solid {c};}} .offer{{box-shadow:0 6px 18px color-mix(in srgb, {c} 14%, transparent);}}"
            f".st-key-see_op button{{background:{c} !important;border-color:{c} !important;color:#fff !important;font-weight:700;}}"
            f".st-key-see_op button *{{color:#fff !important;}}")


def page_operators():
    title("Opérateurs", "Choisissez un opérateur : sa page s’affiche aux couleurs de sa marque.")
    sel = st.session_state["op_sel"]
    for col, (key, op) in zip(st.columns(3), OP_ORDER):
        col.button(op, key=f"opb_{key}", use_container_width=True, type="primary" if sel == op else "secondary",
                   on_click=lambda op=op: st.session_state.update(op_sel=op))
    op = sel
    st.markdown(f"<style>{op_theme_css(op)}</style>", unsafe_allow_html=True)
    p = PROFILES[op]
    st.markdown(op_hero_html(op), unsafe_allow_html=True)

    best = [ranked(pool)[0] for t in TYPES
            if (pool := [o for o in OFFERS if o["op"] == op and o["type"] == t])]
    st.markdown('<div class="h-sec">Meilleures offres</div>', unsafe_allow_html=True)
    st.markdown(grid([(o, 0, None) for o in best]), unsafe_allow_html=True)
    if len(best) < len(TYPES):
        st.caption("Aucune offre de services entreprises pour cet opérateur dans les documents fournis.")
    pts = "".join(f"<li>{x}</li>" for x in p["points"])
    st.markdown(f'<div class="about"><div><div class="h-sec">À propos de {op}</div><p>{p["intro"]}</p></div>'
                f"<ul>{pts}</ul></div>", unsafe_allow_html=True)
    st.button(f"Voir toutes les offres de {op}", key="see_op", on_click=go, args=("Offres", [op]))


def auto_question():
    """Question construite à partir des filtres actuels (opérateur, type d'offre, budget)."""
    ss = st.session_state
    parts = ["Quelle est la meilleure offre"]
    if ss["f_types"]:
        parts.append("de type " + " ou ".join(ss["f_types"]))
    if ss["f_ops"]:
        parts.append("chez " + " ou ".join(ss["f_ops"]))
    if ss["f_budget"]:
        parts.append(f"pour un budget de {ss['f_budget']} DH par mois maximum")
    return " ".join(parts) + " ? Explique ton choix."


def ask_from_offers():
    """Envoie la question (ou une question automatique) à l'assistant avec les filtres de la page Offres."""
    q = st.session_state.get("mini_q", "").strip() or auto_question()
    st.session_state.update(pending=q, page="Assistant", mini_q="")


def page_offers():
    title("Toutes les offres", "Choisissez un opérateur pour voir ses offres à ses couleurs, ou gardez « Tous » pour comparer.")
    cur = st.session_state["f_ops"]
    sel = cur[0] if len(cur) == 1 else None
    choices = [("all", "Tous", []), *[(k, op, [op]) for k, op in OP_ORDER]]
    for col, (key, label, ops_) in zip(st.columns(4), choices):
        active = (not cur) if key == "all" else (sel == label)
        col.button(label, key=f"ofb_{key}", use_container_width=True, type="primary" if active else "secondary",
                   on_click=lambda o=ops_: st.session_state.update(f_ops=list(o)))
    if sel:
        st.markdown(f"<style>{op_theme_css(sel)}</style>", unsafe_allow_html=True)
    with st.container(border=True):
        top, rst = st.columns([5, 1.6], vertical_alignment="center")
        top.markdown('<div class="fhead">Filtrer et trier</div><div class="fsub">Cliquez sur les pastilles pour affiner l’affichage.</div>',
                     unsafe_allow_html=True)
        active = bool(st.session_state["f_types"] or st.session_state["f_budget"])
        rst.button("Réinitialiser", key="f_reset", use_container_width=True, disabled=not active,
                   on_click=lambda: st.session_state.update(f_types=[], f_budget=0))
        st.pills("Type d’offre", TYPES, selection_mode="multi", key="f_types")
        b_col, s_col = st.columns([1, 1.3])
        bud = st.session_state["f_budget"]
        _acc = OPS[sel] if sel else ("#E8EDF3" if st.session_state.get("dark") else "#0E1B2C")
        _pct = round(min(bud, 1500) / 1500 * 100)
        st.markdown(f'<style>[data-testid="stSlider"] div[style*="linear-gradient"] {{ background:linear-gradient(to right,{_acc} 0%,{_acc} {_pct}%,'
                    f'var(--line) {_pct}%,var(--line) 100%) !important; }}</style>', unsafe_allow_html=True)
        st.session_state["bud_slider"] = min(bud, 1500)     # les deux commandes affichent toujours le même budget
        st.session_state["bud_num"] = bud
        sl_col, nb_col = b_col.columns([2.3, 1.1])
        sl_col.slider(f"Budget maximal : {'sans limite' if not bud else f'{bud} DH/mois'}", 0, 1500, step=50, key="bud_slider",
                      on_change=lambda: st.session_state.update(f_budget=st.session_state["bud_slider"]), help="0 = sans limite")
        nb_col.number_input("Ou tapez (DH)", min_value=0, max_value=100000, step=10, key="bud_num",
                            on_change=lambda: st.session_state.update(f_budget=int(st.session_state["bud_num"])))
        s_col.segmented_control("Trier par", SORTS, key="sort")
    with st.container(border=True):
        a1, a2 = st.columns([4, 1.7], vertical_alignment="bottom")
        a1.markdown('<div class="askbar">Un doute ? Demandez à l’assistant</div>', unsafe_allow_html=True)
        a1.text_input("Votre question", key="mini_q", label_visibility="collapsed", on_change=ask_from_offers,
                      placeholder="Ex. : laquelle choisir pour 3 personnes ? (vide = il recommande selon vos filtres)")
        a2.button("Demander à l’assistant", key="mini_go", use_container_width=True, on_click=ask_from_offers)
    ops, types, budget = (st.session_state[k] for k in ("f_ops", "f_types", "f_budget"))
    sort = st.session_state.get("sort") or SORTS[0]
    offers = filtered(ops, types, budget)
    if sel:
        st.markdown(f'<div class="opstrip" style="--c:{OPS[sel]}">{op_icon(sel)}<div><span class="t">{PRES[sel]["tag"]}</span>'
                    f'<b>{sel}</b></div><span class="n">{len(offers)} offre{"s" if len(offers) > 1 else ""}</span></div>',
                    unsafe_allow_html=True)
    st.caption(f"{len(offers)} offres affichées sur {len(OFFERS)}. inwi : brochure grand public. "
               "Maroc Telecom et Orange : catalogues entreprises.")
    if not offers:
        st.markdown('<div class="empty">Aucune offre ne correspond à ces filtres.</div>', unsafe_allow_html=True)
        st.button("Réinitialiser les filtres", on_click=reset_filters)
        return
    for t in TYPES:
        group = [o for o in offers if o["type"] == t]
        if not group:
            continue
        if sort == SORTS[0]:
            group = ranked(group)
        else:
            group = sorted(group, key=lambda o: o["price"], reverse=(sort == SORTS[2]))
        items = [(o, budget, None) for o in group]
        if sort == SORTS[0] and len(group) > 1:
            items[0] = (group[0], budget, "Meilleur rapport qualité/prix" if score(group[0]) else "Prix le plus bas")
        st.markdown(f'<div class="h-sec">{t}<span class="count">{len(group)}</span></div>', unsafe_allow_html=True)
        st.markdown(grid(items), unsafe_allow_html=True)


def render_user(q):
    st.markdown(f'<div class="qb">{html.escape(q)}</div>', unsafe_allow_html=True)


DOTS = {"inwi": "🟣", "Maroc Telecom": "🔴", "Orange": "🟠"}


def split_answer(text):
    """Découpe la réponse en blocs (opérateur ou None, texte) à partir des titres « ### opérateur »."""
    blocks = [[None, []]]
    for line in text.splitlines():
        m = re.match(r"\s*#{2,4}\s*\**\s*(inwi|maroc telecom|orange)\b[\s*:]*$", line, re.I)
        if m:
            blocks.append([next(o for o in OPS if o.lower() == m[1].lower()), []])
        elif re.match(r"\s*#{2,4}\s", line):
            blocks.append([None, [line]])
        else:
            if line.lstrip().startswith("|"):  # pastille de couleur dans les tableaux comparatifs
                line = re.sub(r"\|\s*\**(inwi|Maroc Telecom|Orange)\**\s*(?=\|)", lambda x: f"| {DOTS[x[1]]} {x[1]} ", line)
            blocks[-1][1].append(line)
    return [(op, "\n".join(lines).strip()) for op, lines in blocks if op or "\n".join(lines).strip()]


def render_answer(h, uid="new"):
    if h.get("tags"):
        st.markdown("".join(f'<span class="tag">{html.escape(t)}</span>' for t in h["tags"]), unsafe_allow_html=True)
    for j, (op, body) in enumerate(split_answer(h["text"])):
        with st.container(key=f"ans_{SLUG[op]}_{uid}_{j}" if op else f"cmp_{uid}_{j}"):
            if op:
                st.markdown(f'<div class="anshead" style="--c:{OPS[op]}">{op}</div>', unsafe_allow_html=True)
            st.markdown(body)
    if h.get("offers"):
        st.markdown(grid([(o, h["budget"], None) for o in h["offers"]]), unsafe_allow_html=True)
        st.markdown(chips(h["offers"]), unsafe_allow_html=True)
    if h.get("show_sources") and h.get("sources"):
        st.markdown('<div class="h-sec">Sources utilisées</div>' + chips(h["sources"]), unsafe_allow_html=True)
        with st.expander("Voir les extraits des catalogues", expanded=False) if st.session_state.get("set_extraits", True) else st.container():
            for src in h["sources"]:
                st.markdown(f"**[{src['n']}] {src['op']} : {src['doc']}, page {src['page']}**")
                st.text(src["text"])


EMPTY_ICON = (
    '<svg viewBox="0 0 80 80" fill="none" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="40" cy="40" r="38" fill="var(--blob)"/>'
    '<path d="M18 30a10 10 0 0 1 10-10h24a10 10 0 0 1 10 10v14a10 10 0 0 1-10 10H38l-12 10v-10h-2a10 10 0 0 1-6-9z" '
    'fill="var(--card)" stroke="var(--ink)" stroke-width="3.5"/>'
    '<rect x="26" y="29" width="10" height="5" rx="2.5" fill="#7B2D8E"/><rect x="39" y="29" width="14" height="5" rx="2.5" fill="#D7192D"/>'
    '<rect x="26" y="39" width="22" height="5" rx="2.5" fill="#FF7900"/></svg>')


OP_WORDS = {"inwi": r"\binwi\b|[إا]نوي", "Maroc Telecom": r"maroc[ -]?t[eé]l[eé]com|\biam\b|اتصالات المغرب",
            "Orange": r"\borange\b|[أا]ورانج|[أا]ورنج"}
DOTS_HTML = '<span class="typing" aria-label="L’assistant rédige sa réponse"><i></i><i></i><i></i></span>'


def robot_file(op=None):
    return ASSETS / f"robot_{SLUG[op] if op else 'default'}.webp"


def asked_operator(question, history):
    """L'opérateur visé par la question (None s'il y en a zéro ou plusieurs)."""
    questions = [question] + ([h["q"] for h in reversed(history)] if question in FOLLOWUPS else [])
    for q in questions:
        found = [op for op, words in OP_WORDS.items() if re.search(words, q, re.I)]
        if found:
            return found[0] if len(found) == 1 else None
    chosen = st.session_state.get("f_ops") or []
    return chosen[0] if question and len(chosen) == 1 else None


def mascot(question="", history=(), thinking=False):
    """Robot animé. Au repos il alterne rouge, orange, violet ; en conversation sa couleur reste fixe."""
    idle = not question and not history
    last = question or (history[-1]["q"] if history else "")
    op = None if idle else asked_operator(last, list(history) if question else list(history)[:-1])
    color = OPS[op] if op else "#2F7DE1"
    if idle:  # trois images superposées qui se relaient au rythme du flottement (3 s chacune)
        robots = "".join(f'<img class="cyc c{i}" src="{data_uri(str(robot_file(o)))}" alt="">'
                         for i, o in enumerate(("Maroc Telecom", "Orange", "inwi")))
    else:
        robots = f'<img src="{data_uri(str(robot_file(op)))}" alt="Robot assistant">'
    points = "".join(f'<span class="pt" style="left:{x}%;top:{y}%;background:{OPS[o]}">{o}</span>'
                     for o, x, y in (("Maroc Telecom", 50, 10), ("Orange", 84.6, 70), ("inwi", 15.4, 70)))
    bubble = (f'<b>Je prépare votre réponse</b>{DOTS_HTML}' if thinking else
              '<b>Bonjour ! Je suis votre assistant.</b>Décrivez votre besoin : je vous conseille l’offre adaptée.')
    st.markdown(f'<style>.hello,.hello::after{{border-color:{color}!important}} .typing i{{background:{color}}}</style>'
                f'<div class="hello">{bubble}</div><div class="orbit"><div class="ring"></div>{robots}{points}</div>',
                unsafe_allow_html=True)


def page_assistant():
    hist = st.session_state["history"]
    left, right = st.columns([1, 1.7], gap="large")
    robot_slot = left.container(key="mascot").empty()  # rempli une fois la question connue
    with right:
        a, b = st.columns(2, vertical_alignment="center")
        show = a.toggle("Affiner ma recherche", key="chat_filters")
        b.button("Nouvelle conversation", key="clear", icon=":material/add_comment:", use_container_width=True,
                 disabled=not hist, on_click=lambda: st.session_state.update(history=[]))
        if show:
            with st.container(border=True):
                st.multiselect("Opérateur", list(OPS), key="f_ops", placeholder="Tous")
                st.multiselect("Type d’offre", TYPES, key="f_types", placeholder="Tous")
                st.number_input("Budget en DH (0 = libre)", min_value=0, step=50, key="f_budget")
        convo = st.container()
        # propositions complètes, juste au-dessus de la barre de saisie
        proposals = SUGGESTIONS if not hist else FOLLOWUPS if hist[-1].get("sources") else []
        if not st.session_state.get("pending"):
            for i, text in enumerate(proposals):
                st.button(text, key=f"sug_{len(hist)}_{i}", on_click=ask_example, args=(text,))
        typed = st.chat_input("Écrivez votre message ou choisissez une proposition ci-dessus")
        question = (typed or st.session_state.pop("pending", None) or "").strip()
    with robot_slot.container():
        mascot(question, hist, thinking=bool(question))
    with convo:
        for n, h in enumerate(hist):
            render_user(h["q"])
            with st.chat_message("assistant", avatar=str(robot_file(asked_operator(h["q"], hist[:n])))):
                render_answer(h, n)
        if question:
            render_user(question)
            budget = st.session_state["f_budget"]
            with st.chat_message("assistant", avatar=str(robot_file(asked_operator(question, hist)))):
                st.markdown(f'{DOTS_HTML} <small>L’assistant rédige sa réponse</small>', unsafe_allow_html=True)
                r = get_answer(question, st.session_state["f_ops"], st.session_state["f_types"], budget,
                               history=hist[-3:])
            hist.append({"q": question, "budget": budget, **r})
            st.rerun()


def setting_row(name, desc):
    """Une ligne de réglage, comme sur un site : nom + explication à gauche, commande à droite."""
    with st.container(border=True):
        left, right = st.columns([3, 2], vertical_alignment="center")
        left.markdown(f'<div class="srow"><b>{name}</b><span>{desc}</span></div>', unsafe_allow_html=True)
        return right


def _reset_all():
    st.session_state.update(dark=False, set_k=12, set_extraits=True, set_lang=list(LANGS)[0],
                            f_ops=[], f_types=[], f_budget=0, history=[])


def page_settings():
    title("Paramètres", "Personnalisez l’application selon vos habitudes.")
    t_look, t_ai, t_acc, t_data = st.tabs(["Apparence", "Assistant", "Compte", "Données"])

    with t_look:
        r = setting_row("Thème", "Clair ou sombre : choisissez ce qui repose le mieux vos yeux.")
        c1, c2 = r.columns(2)
        dark = st.session_state.get("dark")
        c1.button("Clair", key="th_l", use_container_width=True, type="secondary" if dark else "primary",
                  on_click=lambda: st.session_state.update(dark=False))
        c2.button("Sombre", key="th_d", use_container_width=True, type="primary" if dark else "secondary",
                  on_click=lambda: st.session_state.update(dark=True))
        setting_row("Interrupteur rapide", "L’interrupteur « Mode sombre » en haut de chaque page fait la même chose.")

    with t_ai:
        setting_row("Langue des réponses", "Automatique : l’assistant répond dans la langue de votre question.").selectbox(
            "Langue des réponses", list(LANGS), key="set_lang", label_visibility="collapsed")
        setting_row("Précision de la recherche", "Nombre d’extraits lus par opérateur. Plus il est grand, plus la réponse est complète, "
                    "mais un peu plus lente.").slider("Extraits", 4, 20, key="set_k", label_visibility="collapsed")
        setting_row("Extraits sous les réponses", "Affiche le bouton « Voir les extraits des catalogues » sous chaque réponse."
                    ).toggle("Afficher les extraits", key="set_extraits")

    with t_acc:
        user = st.session_state.get("user")
        if user:
            setting_row("Connecté", f"{html.escape(user['name'])} · {html.escape(user['email'])}").button(
                "Se déconnecter", key="set_logout", use_container_width=True, on_click=lambda: st.session_state.update(user=None))
        else:
            setting_row("Vous n’êtes pas connecté", "Connectez-vous pour afficher votre nom dans l’application.").button(
                "Aller à la connexion", key="set_goto_login", use_container_width=True,
                on_click=lambda: st.session_state.update(page="Connexion"))

    with t_data:
        setting_row("Conversation", "Supprime les questions et réponses affichées dans l’assistant.").button(
            "Effacer", key="set_clear", use_container_width=True, on_click=lambda: st.session_state.update(history=[]))
        setting_row("Filtres", "Remet l’opérateur, le type d’offre et le budget à zéro.").button(
            "Réinitialiser", key="set_reset", use_container_width=True,
            on_click=lambda: st.session_state.update(f_ops=[], f_types=[], f_budget=0))
        setting_row("Tous les paramètres", "Revient aux réglages d’origine (thème, langue, extraits, filtres).").button(
            "Tout réinitialiser", key="set_all", use_container_width=True, on_click=_reset_all)


def page_login():
    title("Connexion", "Connectez-vous pour retrouver votre espace.")
    user = st.session_state.get("user")
    if user:
        st.markdown(f'<div class="opband" style="--c:#7B2D8E"><span class="opname">Connecté : {html.escape(user["name"])}</span>'
                    f'<span class="optag">{html.escape(user["email"])}</span></div>', unsafe_allow_html=True)
        st.button("Se déconnecter", key="logout", on_click=lambda: st.session_state.update(user=None))
        return
    with st.form("login"):
        name = st.text_input("Nom")
        email = st.text_input("Adresse e-mail")
        st.text_input("Mot de passe", type="password")
        ok = st.form_submit_button("Se connecter", use_container_width=True)
    st.caption("Démonstration : aucun compte réel n’est créé, le mot de passe n’est ni vérifié ni enregistré, "
               "et rien ne quitte votre ordinateur.")
    if ok:
        if name.strip() and "@" in email:
            st.session_state["user"] = {"name": name.strip(), "email": email.strip()}
            st.rerun()
        else:
            st.warning("Entrez votre nom et une adresse e-mail valide.")


# ================================================================== interface v2
import base64
from pathlib import Path

ASSETS = Path(__file__).parent / "assets"
SLUG = {"inwi": "inwi", "Maroc Telecom": "mt", "Orange": "orange"}
ICONS = {"Présentation": "home", "Opérateurs": "cell_tower", "Offres": "sell", "Assistant": "smart_toy",
         "Paramètres": "settings", "Connexion": "account_circle"}
TYPE_ICON = dict(zip(TYPES, ["smartphone", "router", "5g", "business_center"]))


@st.cache_data
def data_uri(path):
    mime = "image/svg+xml" if path.endswith(".svg") else "image/" + path.rsplit(".", 1)[1]
    return f"data:{mime};base64," + base64.b64encode(Path(path).read_bytes()).decode()


def logo_file(op):
    """Logo officiel déposé dans assets/logos/ (None s'il manque)."""
    for ext in ("svg", "png", "webp", "jpg"):
        f = ASSETS / "logos" / f"{SLUG[op]}.{ext}"
        if f.exists():
            return str(f)


def logo(op):
    return f'<div class="logo"><img src="{data_uri(logo_file(op))}" alt="{op}"></div>'


def cards(offers, where, best=False):
    budget = st.session_state.get("f_budget", 0)
    for start in range(0, len(offers), 3):
        for i, (col, o) in enumerate(zip(st.columns(3), offers[start:start + 3]), start):
            with col.container(key=f'c_{SLUG[o["op"]]}_{where}_{i}'):
                flag = "★ Notre sélection" if best and i == 0 else "&nbsp;"
                facts = f'<b>{o["qty"]:g} {o["qu"]}</b><b>{fmt(score(o))} {o["qu"]} pour 10 DH</b>' if score(o) else ""
                if budget:
                    facts += f'<b>{round(o["price"] / budget * 100)} % du budget</b>'
                points = "".join(f"<li>{x.strip(' .')}</li>" for x in re.split(r"(?<=[.]) |, ", o["detail"]) if x.strip(" ."))
                st.markdown(f'<div class="ticket full" style="--c:{OPS[o["op"]]}">'
                            f'<div class="opn">{o["op"]}</div><div class="flag">{flag}</div>'
                            f'<div class="lab">Type d’offre</div><div class="typ">{o["type"]}</div>'
                            f'<div class="lab">Nom de l’offre</div><div class="nm">{o["name"]}</div>'
                            f'<div class="pr">{o["price"]}<small> {o["unit"]}</small></div>'
                            f'<div class="facts">{facts}</div><ul>{points}</ul></div>', unsafe_allow_html=True)


def page_presentation():
    st.markdown('<div class="hero"><div><h1>Trois opérateurs, un seul assistant.</h1><p>Découvrez inwi, Maroc Telecom '
                'et Orange, puis laissez l’assistant comparer leurs offres à partir des catalogues fournis.</p></div>'
                + HERO_SVG + '</div>', unsafe_allow_html=True)
    for i, (key, op) in enumerate(OP_ORDER):
        st.markdown(op_hero_html(op, flip=i % 2 == 1) + pres_more_html(op), unsafe_allow_html=True)
        pool = [ranked(g)[0] for t in TYPES if (g := [o for o in OFFERS if o["op"] == op and o["type"] == t])]
        cards(pool[:3], f"pres{key}")
        a, b = st.columns(2)
        with a.container(key=f"c_{SLUG[op]}_go"):
            st.button(f"Découvrir les offres {op}", key=f"offs_{key}", use_container_width=True, on_click=go, args=("Offres", [op]))
        b.button(f"Découvrir {op}", key=f"pres_{key}", use_container_width=True, on_click=go, args=("Opérateurs", [op]))
    st.markdown('<div class="h-sec">Comment ça marche</div>' + steps_html(), unsafe_allow_html=True)

def page_operators():
    title("Opérateurs", "Touchez un opérateur pour passer à ses couleurs.")
    op = st.session_state["op_sel"]
    for col, (key, name) in zip(st.columns(3), OP_ORDER):
        col.button(name, key=f"opb_{key}", use_container_width=True, type="primary" if op == name else "secondary",
                   on_click=lambda n=name: st.session_state.update(op_sel=n))
    st.markdown(f"<style>{op_theme_css(op)}</style>", unsafe_allow_html=True)
    st.markdown(op_hero_html(op), unsafe_allow_html=True)
    st.write(PROFILES[op]["intro"])
    for n, t in enumerate(TYPES):
        group = ranked([o for o in OFFERS if o["op"] == op and o["type"] == t])
        if group:
            st.markdown(f'<div class="h-sec">{t}</div>', unsafe_allow_html=True)
            cards(group[:3], f"op{n}")
    st.button(f"Toutes les offres de {op}", key="see_op", on_click=go, args=("Offres", [op]))


FIBRE_SVG = (
    '<svg viewBox="0 0 48 48" width="44" height="44" fill="none" stroke="currentColor" stroke-width="3" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<rect x="6" y="27" width="36" height="13" rx="4"/><path d="M13 33.5h.1M20 33.5h.1M28 33.5h7"/>'
    '<path d="M13 27 10 12M35 27l3-15"/><path d="M18 17a9 9 0 0 1 12 0M21.5 21.5a4 4 0 0 1 5 0"/></svg>')


def pick_type(t):
    st.session_state.update(off_type=t, f_types=[t] if t else [])


def page_offers():
    ss = st.session_state
    head, tog = st.columns([3, 1.2], vertical_alignment="center")
    with head:
        title("Les offres", "De quoi avez-vous besoin ?")
    show = tog.toggle("Filtrer et trier", key="show_f")
    if show:
        with st.container(border=True, key="panel"):
            st.pills("Opérateur", list(OPS), selection_mode="multi", key="f_ops")
            a, b = st.columns(2)
            a.number_input("Budget maximal en DH (0 = sans limite)", min_value=0, step=10, key="f_budget")
            b.segmented_control("Trier par", SORTS, key="sort")
            st.button("Réinitialiser", on_click=lambda: (reset_filters(), pick_type(None)))
            st.text_input("Un doute ? Demandez à l’assistant", key="mini_q", on_change=ask_from_offers,
                          placeholder="Laisser vide pour une recommandation selon vos filtres")
            st.button("Demander à l’assistant", key="mini_go", on_click=ask_from_offers)
    ops, budget, cur = ss["f_ops"], ss["f_budget"], ss["off_type"]
    if len(ops) == 1:
        st.markdown(f"<style>{op_theme_css(ops[0])}</style>", unsafe_allow_html=True)
    for n, (col, t, emo) in enumerate(zip(st.columns(4), TYPES, ["📱", FIBRE_SVG, "📶", "💼"])):
        found = filtered(ops, [t], budget)
        low = f"dès {min(o['price'] for o in found)} DH" if found else "aucune offre"
        with col.container(key=f"type{n}"):
            st.markdown(f'<div class="kind{" on" if cur == t else ""}"><i>{emo}</i><h3>{t}</h3>'
                        f'<b>{len(found)} offres</b><span>{low}</span></div>', unsafe_allow_html=True)
            st.button("Voir les offres", key=f"tile{n}",
                      type="primary" if cur == t else "secondary", on_click=pick_type, args=(t,))
    if not cur and not show:
        return
    sort = ss.get("sort") or SORTS[0]
    total = 0
    for n, t in enumerate([cur] if cur else TYPES):
        group = filtered(ops, [t], budget)
        if not group:
            continue
        total += len(group)
        group = ranked(group) if sort == SORTS[0] else sorted(group, key=lambda o: o["price"], reverse=sort == SORTS[2])
        st.markdown(f'<div class="h-sec">{t}</div>', unsafe_allow_html=True)
        cards(group, f"of{n}", best=sort == SORTS[0])
    if not total:
        st.info("Aucune offre ne correspond. Augmentez le budget ou réinitialisez les filtres.")


def nav_button(col, p, prefix):
    col.button(p, key=f"{prefix}{PAGES.index(p)}", icon=f":material/{ICONS[p]}:", use_container_width=True,
               type="primary" if st.session_state["page"] == p else "secondary", on_click=go, args=(p,))


def chrome():
    """Barre du haut, colonne de droite (paramètres, connexion) et robot."""
    ss = st.session_state
    page = ss["page"]
    op = ss["op_sel"] if page == "Opérateurs" else ss["f_ops"][0] if page == "Offres" and len(ss["f_ops"]) == 1 else None
    accent = OPS[op] if op else "#2F7DE1"
    css = f"""
.block-container{{padding-right:7rem}}
.st-key-rail,.st-key-bot{{position:fixed;right:12px;z-index:999}}
.st-key-rail{{bottom:20px;width:96px}} .st-key-bot{{bottom:170px;width:130px}}
.st-key-rail button{{flex-direction:column;min-height:62px;font-size:.75rem}}
.st-key-topnav button[kind="primary"],.st-key-rail button[kind="primary"]{{background:{accent};border-color:{accent};color:#fff}}
.st-key-bot button{{height:132px;width:130px;border:0;color:transparent;
 background:url({data_uri(str(ASSETS / f"robot_{SLUG.get(op, 'default')}.webp"))}) center/contain no-repeat}}
.say{{background:var(--card);color:var(--ink);border:2px solid {accent};border-radius:16px 16px 4px 16px;padding:8px 10px;font-size:.8rem}}
.ticket{{background:var(--card);color:var(--ink);border:1px solid var(--line);border-top:8px solid var(--c);border-radius:20px;padding:16px;min-height:170px}}
.stMarkdown .ticket .opn{{background:var(--c);color:#fff;text-align:center;font-weight:800;font-size:1.2rem;border-radius:12px;padding:6px}}
.ticket .flag{{color:var(--c);font-weight:700;font-size:.8rem;text-align:center;margin:4px 0}}
.ticket .lab{{color:var(--muted);font-size:.72rem;margin-top:8px}}
.ticket .typ{{display:inline-block;border:1.5px solid var(--c);border-radius:8px;padding:2px 10px;font-weight:700;font-size:.85rem}}
.ticket .nm{{font-weight:800;font-size:1.05rem;line-height:1.3;min-height:2.6em}}
.ticket .pr{{color:var(--c);font-size:2.3rem;font-weight:800;border-top:1px solid var(--line);margin-top:8px}}
.ticket small{{font-size:.85rem;font-weight:400;color:var(--muted)}}
.anshead{{background:var(--c);border-radius:10px;padding:7px 14px;font-weight:800;font-size:1.05rem;margin-top:6px}}
.stMarkdown .anshead{{color:#fff}}
[class*="st-key-ans_"] table,[class*="st-key-cmp_"] table{{width:100%;font-size:.85rem}}
[class*="st-key-ans_inwi"] td:nth-child(3){{color:#7B2D8E!important}}
[class*="st-key-ans_mt"] td:nth-child(3){{color:#D7192D!important}}
[class*="st-key-ans_orange"] td:nth-child(3){{color:#FF7900!important}}
[class*="st-key-ans_"] td:nth-child(3){{font-weight:800;white-space:nowrap}}
[class*="st-key-c_"]{{transition:transform .15s}} [class*="st-key-c_"]:hover{{transform:translateY(-4px)}}
.logo{{height:56px;display:flex;align-items:center;justify-content:center;font-size:1.5rem;font-weight:800}} .logo img{{max-height:52px}}
@media(max-width:700px){{.block-container{{padding-right:1rem;padding-bottom:11rem}} .say{{display:none}}
 .st-key-rail{{width:76px;bottom:8px}} .st-key-bot{{width:90px;bottom:145px}} .st-key-bot button{{width:90px;height:92px}}}}
"""
    css += f"""
html{{font-size:18px}}
.block-container{{padding-right:9rem}}
.st-key-rail{{width:128px}} .st-key-bot{{bottom:235px}}
.st-key-rail button{{padding:6px 4px}} .st-key-rail button div{{flex-direction:column;gap:2px}}
.st-key-rail button p{{white-space:nowrap;word-break:normal;font-size:.7rem}}
.st-key-bot button,.st-key-bot button:hover,.st-key-bot button:focus,.st-key-bot button:active{{color:transparent!important;
 box-shadow:none!important;background:url({data_uri(str(ASSETS / f"robot_{SLUG.get(op, 'default')}.webp"))}) center/contain no-repeat!important}}
.ticket.full{{min-height:370px}} .ticket ul{{margin:8px 0 0;padding-left:18px;font-size:.82rem}}
.facts{{display:flex;flex-wrap:wrap;gap:6px}} .facts b{{border:1px solid var(--c);border-radius:99px;padding:1px 9px;font-size:.75rem}}
.kind{{background:var(--card);color:var(--ink);border:1px solid var(--line);border-top:8px solid {accent};border-radius:20px;
 padding:14px;text-align:center;min-height:215px;display:flex;flex-direction:column;align-items:center;justify-content:center}}
.kind.on{{border:3px solid {accent};border-top-width:8px}} .kind i{{font-size:2.4rem;font-style:normal}}
.kind h3{{font-size:1rem;margin:4px 0;padding:0}} .kind span{{color:{accent};font-weight:800;font-size:1.2rem}}
.ophead .logo{{background:#fff;border-radius:14px;width:64px;height:64px;padding:6px;flex:none}} .ophead .logo img{{max-width:100%}}
.chead{{background:var(--card);color:var(--ink);border-left:8px solid {accent};border-radius:18px;padding:14px 20px}}
.chead h2,.chead p{{margin:0;padding:0}}
.kind i{{height:52px;display:flex;align-items:center;justify-content:center;color:{accent}}}
.kind{{min-height:250px}} .kind h3{{min-height:2.6em;display:flex;align-items:center;justify-content:center}}
[class*="st-key-type"]{{gap:.6rem}}
[class*="st-key-type"] [data-testid="stMarkdownContainer"]{{margin-bottom:0}}
[class*="st-key-tile"] .stButton,[class*="st-key-tile"] .stButton>div{{width:100%!important;display:flex;justify-content:center}}
.stApp [class*="st-key-tile"] button{{width:auto;min-height:0;padding:4px 16px;border-radius:99px;border:2px solid {accent};
 box-shadow:0 4px 12px rgba(0,0,0,.18);justify-content:center}}
.stApp [class*="st-key-tile"] button p{{font-size:.85rem!important;font-weight:700;white-space:nowrap}}
.stApp [class*="st-key-tile"] button[kind="primary"]{{background:{accent}!important;border-color:{accent}!important}}
.stApp [class*="st-key-tile"] button[kind="primary"] p{{color:#fff!important}}
[data-testid="stColumn"]:has(.st-key-mascot){{position:sticky;top:1rem;align-self:flex-start}}
.hello{{position:relative;background:var(--card);color:var(--ink);border:3px solid #2F7DE1;border-radius:22px;padding:14px 16px;
 text-align:center;font-size:.95rem;line-height:1.45}}
.hello b{{display:block;font-size:1.15rem}}
.hello::after{{content:"";position:absolute;left:50%;bottom:-10px;width:14px;height:14px;background:var(--card);
 border-right:3px solid #2F7DE1;border-bottom:3px solid #2F7DE1;transform:translateX(-50%) rotate(45deg)}}
.orbit{{position:relative;width:100%;max-width:360px;aspect-ratio:1;margin:30px auto 20px}}
.orbit .ring{{position:absolute;inset:10%;border-radius:50%;border:3px dashed var(--line);
 background:radial-gradient(circle,var(--card) 35%,var(--blob))}}
.orbit img{{position:absolute;left:18%;top:18%;width:64%;height:64%;object-fit:contain;animation:float 3s ease-in-out infinite}}
.orbit .pt{{position:absolute;transform:translate(-50%,-50%);color:#fff;border-radius:99px;padding:5px 11px;
 font-size:.75rem;font-weight:800;white-space:nowrap;border:3px solid var(--card);box-shadow:0 3px 10px rgba(0,0,0,.2)}}
@keyframes float{{50%{{transform:translateY(-12px) rotate(2deg)}}}}
.orbit img.cyc{{opacity:0;animation:float 3s ease-in-out infinite,swap 9s linear infinite}}
.orbit img.c1{{animation-delay:0s,-6s}} .orbit img.c2{{animation-delay:0s,-3s}}
@keyframes swap{{0%,28%{{opacity:1}}33%,95%{{opacity:0}}100%{{opacity:1}}}}
.typing{{display:inline-flex;gap:6px;justify-content:center;align-items:flex-end;height:22px;margin-right:6px}}
.typing i{{width:10px;height:10px;border-radius:50%;background:#2F7DE1;animation:dot 1s ease-in-out infinite}}
.typing i:nth-child(2){{animation-delay:.15s}} .typing i:nth-child(3){{animation-delay:.3s}}
@keyframes dot{{0%,60%,100%{{transform:translateY(0);opacity:.4}}30%{{transform:translateY(-8px);opacity:1}}}}
@media(prefers-reduced-motion:reduce){{.orbit img,.orbit img.cyc{{animation:none}} .orbit img.c0{{opacity:1}}}}
[class*="st-key-sug"] button{{min-height:0;padding:7px 14px;border-radius:18px;border:1.5px solid var(--line);width:auto}}
[class*="st-key-sug"] button *{{white-space:normal!important;overflow:visible!important;text-overflow:clip!important;font-size:.85rem!important}}
[class*="st-key-sug"] button:hover{{border-color:{accent}}}
@media(max-width:700px){{.orbit{{max-width:250px}}}}
@media(max-width:700px){{.block-container{{padding-right:1rem}} .st-key-rail{{width:105px}} .st-key-bot{{bottom:200px}}}}
"""
    for o in OPS:
        f = logo_file(o)
        if f:
            css += (f'.st-key-opb_{SLUG[o]} button p::before{{content:"";display:inline-block;width:38px;height:38px;margin-right:10px;'
                    f'vertical-align:middle;border-radius:8px;background:#fff url({data_uri(f)}) center/contain no-repeat}}')
    for o, s in SLUG.items():
        css += f'[class*="st-key-c_{s}_"] button{{background:{OPS[o]};border-color:{OPS[o]};color:#fff;border-radius:99px}}'
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
    with st.container(key="topnav"):
        for col, p in zip(st.columns(4), PAGES[:4]):
            nav_button(col, p, "top")
    with st.container(key="rail"):
        for p in PAGES[4:]:
            nav_button(st, p, "side")
    if page != "Assistant":
        with st.container(key="bot"):
            say = f"Une question sur {op} ? Je suis là !" if op else "Bienvenue ! Je suis votre assistant."
            st.markdown(f'<div class="say">{say}</div>', unsafe_allow_html=True)
            st.button("\u200b", key="botbtn", on_click=go, args=("Assistant",))


# ================================================================== application
_brand, _theme = st.columns([5, 1.5])
_brand.markdown(
    '<div class="nav"><div class="brand">'
    '<svg width="24" height="24" viewBox="0 0 22 22"><rect x="1" y="12" width="5" height="9" rx="1.5" fill="#7B2D8E"/>'
    '<rect x="8.5" y="6" width="5" height="15" rx="1.5" fill="#D7192D"/>'
    '<rect x="16" y="1" width="5" height="20" rx="1.5" fill="#FF7900"/></svg>'
    "<span>Telecom AI Advisor</span></div></div>",
    unsafe_allow_html=True)
_theme.toggle("Mode sombre", key="dark")
if st.session_state.get("user"):
    _theme.caption(f"Connecté : {st.session_state['user']['name']}")
chrome()
{"Présentation": page_presentation, "Opérateurs": page_operators, "Offres": page_offers, "Assistant": page_assistant,
 "Paramètres": page_settings, "Connexion": page_login}[st.session_state["page"]]()
st.markdown(
    '<div class="foot">Sources : brochure tarifaire inwi B2C, catalogue Entreprises Maroc Telecom 2026, grille Orange Pro. '
    "Prix en DH TTC par mois, sauf mention HT. Le rapport qualité/prix correspond au volume (Go) ou au débit (Mbps) obtenu pour 10 DH. Pour les fibres inwi avec promotion, le débit retenu est celui après les 3 premiers mois (20 Mbps).</div>",
    unsafe_allow_html=True)
