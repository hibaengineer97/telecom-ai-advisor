"""Étapes 2 et 3 : base vectorielle (ChromaDB) + système RAG.

    python rag.py            -> construit la base ChromaDB à partir de data/chunks.json
    python rag.py "question" -> pose une question en ligne de commande

Configuration par variables d'environnement (voir README.md) :
    LLM_PROVIDER   gemini (défaut) ou ollama
    GOOGLE_API_KEY clé API Gemini (si LLM_PROVIDER=gemini)
    GEMINI_MODEL   modèle Gemini (défaut : gemini-3.5-flash-lite)
    OLLAMA_MODEL   modèle Ollama (défaut : llama3.1)
    EMBED_MODEL    modèle d'embeddings HuggingFace
"""
import json
import os
import re
import sys
from pathlib import Path



def _load_env():
    """Lit le fichier .env (GOOGLE_API_KEY=...) s'il existe, à côté de ce fichier ou dans le dossier courant."""
    for folder in (Path(__file__).resolve().parent, Path.cwd()):
        f = folder / ".env"
        if f.exists():
            for line in f.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, v = line.split("=", 1)
                    os.environ[k.strip()] = v.strip().strip('"').strip("'")


_load_env()
CHUNKS_FILE = Path("data/chunks.json")
CHROMA_DIR = "chroma_db"
COLLECTION = "telecom_catalogues"
EMBED_MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
OPERATORS = ["inwi", "Maroc Telecom", "Orange"]
K_PER_OPERATOR = int(os.getenv('K_PER_OPERATOR', '12'))  # extraits récupérés par opérateur (garantit que les 3 opérateurs sont représentés)


class RAGError(Exception):
    """Erreur lisible par l'utilisateur (clé API manquante, base absente...)."""


# ------------------------------------------------------------------ modèles
_embeddings = None


def get_embeddings():
    """Modèle d'embeddings HuggingFace (multilingue, fonctionne bien en français)."""
    global _embeddings
    if _embeddings is None:
        from langchain_huggingface import HuggingFaceEmbeddings
        _embeddings = HuggingFaceEmbeddings(model_name=EMBED_MODEL)
    return _embeddings


def get_llm():
    """Modèle de langage : Gemini (API) ou Ollama (local)."""
    provider = os.getenv("LLM_PROVIDER", "gemini").lower()
    if provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(model=os.getenv("OLLAMA_MODEL", "llama3.1"), temperature=0,
                          base_url=os.getenv("OLLAMA_URL", "http://localhost:11434"),
                          num_ctx=int(os.getenv("OLLAMA_NUM_CTX", "16384")))
    if not os.getenv("GOOGLE_API_KEY"):
        raise RAGError("Clé Gemini absente. Créez un fichier .env dans le dossier du projet avec la ligne "
                       "GOOGLE_API_KEY=votre_cle (voir README.md), puis relancez l'application.")
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"), temperature=0)


# ------------------------------------------------------------------ étape 2 : base vectorielle
_store = None


def _open_store():
    from langchain_chroma import Chroma
    return Chroma(collection_name=COLLECTION, embedding_function=get_embeddings(), persist_directory=CHROMA_DIR)


def build_index(force=False):
    """Transforme les chunks en vecteurs et les stocke dans ChromaDB avec leurs métadonnées."""
    global _store
    if not CHUNKS_FILE.exists():
        raise RAGError("data/chunks.json introuvable. Lancez d'abord : python ingest.py")
    chunks = json.loads(CHUNKS_FILE.read_text(encoding="utf-8"))
    store = _open_store()
    if force:
        store.delete_collection()
        store = _open_store()
    if store._collection.count() != len(chunks):
        if store._collection.count():
            store.delete_collection()
            store = _open_store()
        for i in range(0, len(chunks), 64):
            batch = chunks[i:i + 64]
            store.add_texts(texts=[c["text"] for c in batch],
                            metadatas=[c["metadata"] for c in batch],
                            ids=[c["id"] for c in batch])
    _store = store
    return store


def get_store():
    global _store
    return _store if _store is not None else build_index()


# ------------------------------------------------------------------ étape 3 : recherche + génération
_STOP = {"quelle", "quelles", "sont", "offre", "offres", "proposée", "proposées", "proposee", "proposees", "trois",
         "opérateurs", "operateurs", "recommandez", "vous", "pour", "entreprise", "entreprises", "ayant", "besoin",
         "avec", "dans", "une", "des", "les", "quel", "quels", "est", "que", "qui", "par", "sur", "mois"}
_chunks_cache = None


def _lexical(question, op, n=4):
    """Recherche par mots-clés (complète la recherche vectorielle) : trouve les passages qui contiennent les mots de la question."""
    global _chunks_cache
    from langchain_core.documents import Document
    if _chunks_cache is None:
        _chunks_cache = json.loads(CHUNKS_FILE.read_text(encoding="utf-8")) if CHUNKS_FILE.exists() else []
    toks = {t.rstrip("s") for t in re.findall(r"[a-zàâçéèêëîïôûùüÿ0-9]+", question.lower())
            if len(t) >= 4 and t not in _STOP}
    scored = []
    for c in _chunks_cache:
        if c["metadata"]["operateur"] != op:
            continue
        low = c["text"].lower()
        score = sum(min(low.count(t), 3) for t in toks) + 0.5 * min(low.count("dh"), 6)
        if score > 0:
            scored.append((score, c))
    scored.sort(key=lambda x: -x[0])
    return [Document(page_content=c["text"], metadata=c["metadata"]) for _, c in scored[:n]]


def retrieve(question, ops=None, types=None, k=None):
    k = k or K_PER_OPERATOR
    """Recherche sémantique par opérateur (filtres sur les métadonnées)."""
    store = get_store()
    query = question + " — offres, forfaits, tarifs, prix en DH par mois"  # favorise les passages qui contiennent des prix
    from langchain_core.documents import Document
    from fiches import fiches
    # les fiches vérifiées passent en premier : les offres principales sont toujours disponibles
    found = [Document(page_content=text, metadata=meta) for text, meta in fiches(ops, types)]
    seen = set()
    for op in (ops or OPERATORS):
        docs = []
        if types:
            docs = store.similarity_search(query, k=k, filter={"$and": [
                {"operateur": op}, {"type_service": {"$in": list(types)}}]})
        if len(docs) < 2:  # le type est deviné automatiquement : on élargit si besoin
            docs = store.similarity_search(query, k=k, filter={"operateur": op})
        docs = docs + _lexical(question, op)
        for d in docs:
            key = (d.metadata["operateur"], d.metadata["page"], d.page_content[:80])
            if key not in seen:
                seen.add(key)
                found.append(d)
    return found


PROMPT = """Tu es Telecom AI Advisor, un assistant qui recommande des offres télécoms marocaines \
(inwi, Maroc Telecom, Orange) à partir des extraits de catalogues ci-dessous.

RÈGLES STRICTES
- Réponds uniquement avec les informations présentes dans les extraits. N'invente jamais un tarif, \
un débit, un volume ou une condition. Si une information manque, écris-le clairement.
- {source_rule}

TON RÔLE DE CONSEILLER
- Tu guides la personne vers l'offre adaptée à SON besoin : particulier ou entreprise, usage (appels, internet, fixe, services), \
nombre de personnes, budget. Tiens compte de ce qu'elle a déjà dit dans l'échange précédent et ne le redemande pas.
- Si son besoin est trop vague pour conseiller (« je veux un forfait », « aide-moi à choisir »), pose 1 ou 2 questions simples \
avant de lister des offres. Tu peux ajouter une première piste en une phrase.
- Si son besoin est assez clair, recommande UNE offre principale et au plus une alternative, en disant pourquoi elle répond à son besoin \
(et ce qu'elle ne couvre pas). Ne montre les tableaux des trois opérateurs que s'il veut voir ou comparer les offres.
- Donne des offres CONCRÈTES (nom exact de l'offre) avec leur prix et leur unité (DH TTC ou HT, par mois).
- Réponds UNIQUEMENT à ce qui est demandé. Si la question vise un opérateur, un type d'offre ou un budget précis, limite-toi à cela : n'ajoute pas d'autres opérateurs, de tableau comparatif, de note ni de rappel que l'utilisateur n'a pas demandés.
- La brochure inwi s'adresse au grand public ; les catalogues Maroc Telecom et Orange s'adressent aux entreprises : ne le précise que si c'est utile pour répondre.
- Si l'utilisateur donne un budget, ne recommande que des offres dont le prix mensuel est inférieur ou égal à ce budget.
- {lang_rule} Garde les noms d'offres et les prix tels qu'ils sont écrits dans les extraits.

PRÉSENTATION (l'utilisateur doit comprendre en quelques secondes, ton rôle est de l'aider à CHOISIR)
1. Quand tu recommandes, commence par « **Mon conseil :** » suivi d'une ou deux phrases : quelle offre choisir et pourquoi.
2. Pour présenter des offres, écris une section par opérateur concerné, avec un titre exactement de la forme « ### inwi », \
« ### Maroc Telecom » ou « ### Orange », suivi d'un tableau markdown à 4 colonnes dans cet ordre : Offre | Type | Prix par mois | Inclus.
3. Au maximum 3 offres par opérateur (entrée de gamme, intermédiaire, haut de gamme), triées par prix, sauf si l'utilisateur demande toutes les offres. \
La colonne « Inclus » tient en quelques mots. La colonne « Type » vaut Mobile, Fibre / ADSL, Internet 4G/5G ou Services entreprises.
4. Ne mets aucun numéro d'extrait dans les tableaux.
5. Si l'utilisateur demande de COMPARER : un seul tableau, sans titres par opérateur, avec les colonnes Opérateur | Type | Offre | Prix par mois | Inclus, \
regroupé par opérateur puis trié par prix, suivi d'une phrase disant laquelle choisir.
6. Pas de paragraphes longs, pas de listes à puces d'offres, pas de balise HTML. Une seule valeur par cellule.
7. Pour une demande d'entreprise, la brochure inwi est grand public : dis-le clairement sous le tableau inwi.
8. Termine par une seule question courte pour préciser le besoin (budget, appels ou internet), si cela peut changer ton conseil.
Pour une question qui ne porte pas sur des offres précises (une condition, un détail), réponds simplement en quelques phrases.

CONTRAINTES DE L'UTILISATEUR
{constraints}

{history}EXTRAITS DES CATALOGUES
{context}

QUESTION DE L'UTILISATEUR : {question}
REFORMULATION EN FRANÇAIS (fautes corrigées) : {question_fr}

RÉPONSE :"""


def _context(docs):
    parts = []
    for i, d in enumerate(docs, 1):
        m = d.metadata
        parts.append(f"[{i}] {m['operateur']} | {m['document']} | page {m['page']} | {m['type_service']}\n{d.page_content}")
    return "\n\n".join(parts)


UNDERSTAND = """Tu aides un moteur de recherche sur des catalogues télécoms marocains (en français).
La question suivante peut être écrite en français, anglais, arabe, darija (lettres latines ou arabes) ou mélanger les langues, \
avec des fautes d'orthographe ou de frappe. Corrige les fautes et reformule-la en une phrase claire en FRANÇAIS, \
en gardant tous les chiffres et noms d'opérateurs (inwi, Maroc Telecom, Orange). Indique aussi la langue de la question.
{context}Si la question est une suite de l'échange précédent (par exemple « et chez Orange ? », « laquelle est la moins chère ? »), \
reformule-la en une question COMPLÈTE et autonome en t'aidant de l'échange précédent.
Indique aussi l'intention : "offres" si la personne demande des informations, des prix, une comparaison ou une recommandation sur des offres \
télécoms, décrit son besoin ou sa situation, répond à une question de conseil ou demande de l'aide pour choisir ; "discussion" si c'est une salutation, un remerciement, une question sur toi, ou tout message qui ne demande pas d'offres.
Réponds uniquement avec un JSON : {{"fr": "...", "lang": "...", "intent": "offres ou discussion"}}

Question : {question}"""


def _history_text(history, max_chars=2500):
    """Derniers échanges (question, réponse) sous forme de texte court pour le prompt."""
    return "\n".join(f"- Question : {q}\n  Réponse : {re.sub(r'\[[0-9 ,;]+\]', '', a or '')[:max_chars]}" for q, a in (history or [])[-3:])


_GREET = set("""salam salut bonjour bonsoir hello hi hey coucou merci shukran chokran choukran beaucoup bzaf bezzaf mrhba marhba labas
la bas ça ca va cv ok okay daccord d accord bye revoir au wa alaykum 3alaykum alikum aleykum assalamu assalam tout le monde bien et toi vous
bonne journée soirée السلام عليكم مرحبا شكرا سلام اهلا أهلا""".split())


def is_smalltalk(question):
    """Vrai pour une simple salutation ou un remerciement (pas besoin de chercher dans les catalogues)."""
    words = re.findall(r"[\w'’]+", question.lower().replace("'", " ").replace("’", " "))
    return 0 < len(words) <= 6 and all(w in _GREET for w in words)


CHAT = """Tu es Telecom AI Advisor, un assistant qui aide à choisir des offres télécoms marocaines (inwi, Maroc Telecom, Orange) \
à partir de leurs catalogues. Voici le message de l'utilisateur : « {question} »
Réponds en 1 à 3 phrases, chaleureuses, dans la MÊME LANGUE que lui. Ne liste AUCUNE offre, AUCUN prix et AUCUN tableau. \
Si c'est une salutation, salue-le et propose en une phrase ce que tu peux faire (comparer les offres des 3 opérateurs, \
recommander selon un budget, répondre à des questions sur un opérateur). Si c'est un remerciement, réponds simplement.
Si c'est une question sur toi, explique brièvement ton rôle."""


def understand(llm, question, history=None):
    """Retourne (question_en_français_corrigée, langue, intention). En cas de problème, renvoie la question telle quelle."""
    try:
        ctx = f"Échange précédent :\n{_history_text(history, 350)}\n\n" if history else ""
        raw = llm.invoke(UNDERSTAND.format(context=ctx, question=question)).content
        if isinstance(raw, list):
            raw = "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in raw)
        data = json.loads(re.search(r"\{.*\}", raw, re.S).group(0))
        return (data.get("fr") or question).strip(), (data.get("lang") or "").strip(), (data.get("intent") or "offres").strip().lower()
    except Exception:
        return question, "", "offres"


_SOURCE = re.compile(r"\bsources?\b|\bpages?\b|preuve|référence|d['’]o[uù]\b|quel catalogue|مصدر|صفحة|fin jbti", re.I)


def wants_source(question):
    return bool(_SOURCE.search(question))


def strip_refs(text):
    """Retire les numéros d'extraits, les lignes « Sources » et les mentions de page."""
    text = re.sub(r"(?im)^[ \t*_]*sources?[ \t*_]*:.*$", "", text)
    text = re.sub(r"[ \t]*\[\d+(?:\s*[,;]\s*\d+)*\]", "", text)
    text = re.sub(r"(?i)[ \t]*\((?:voir )?(?:page|p\.)\s*\d+\)", "", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def answer(question, ops=None, types=None, budget=0, k=None, reply_lang=None, history=None):
    """Retourne {"text", "sources", "tags", "offers"} pour l'interface Streamlit."""
    llm = get_llm()
    if is_smalltalk(question):
        question_fr, lang, intent = question, "", "discussion"
    else:
        question_fr, lang, intent = understand(llm, question, history)
    if intent.startswith("discussion"):
        text = llm.invoke(CHAT.format(question=question)).content
        if isinstance(text, list):
            text = "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in text)
        return {"text": text.strip(), "sources": [], "tags": [], "offers": []}
    docs = retrieve(question_fr, ops, types, k)
    tags = [" + ".join(types)] if types else []
    tags.append(" + ".join(ops) if ops else "Les trois opérateurs")
    tags.append(f"Budget : {budget} DH" if budget else "Sans limite de budget")
    if not docs:
        return {"text": "Aucun extrait des catalogues ne correspond à votre demande.",
                "sources": [], "tags": tags, "offers": []}
    constraints = []
    if ops:
        constraints.append("Opérateurs demandés : " + ", ".join(ops))
    if types:
        constraints.append("Types d'offres demandés : " + ", ".join(types))
    if budget:
        constraints.append(f"Budget maximal : {budget} DH par mois")
    lang_rule = (f"Réponds en {reply_lang}, quelle que soit la langue de la question." if reply_lang else
                 "Réponds dans la MÊME LANGUE que la question de l'utilisateur (français, anglais, arabe, darija en lettres latines ou arabes...).")
    hist_txt = (f"ÉCHANGE PRÉCÉDENT (seulement pour comprendre les questions de suivi ; les prix doivent venir des extraits)\n{_history_text(history)}\n\n" if history else "")
    asked = wants_source(question)
    source_rule = ("L'utilisateur demande les sources : indique après chaque offre son numéro d'extrait entre crochets, par exemple [2]."
                   if asked else "N'écris AUCUN numéro d'extrait, numéro de page ni ligne « Sources ».")
    prompt = PROMPT.format(source_rule=source_rule, history=hist_txt, lang_rule=lang_rule, question_fr=question_fr, constraints="\n".join(constraints) or "Aucune.", context=_context(docs), question=question)
    text = llm.invoke(prompt).content
    if isinstance(text, list):  # certains modèles renvoient une liste de blocs
        text = "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in text)

    cited = sorted({int(n) for grp in re.findall(r"\[(\d+(?:\s*[,;]\s*\d+)*)\]", text)
                    for n in re.split(r"[,;]", grp) if 0 < int(n) <= len(docs)})
    shown = cited or range(1, len(docs) + 1)
    sources = [{"n": n, "op": docs[n - 1].metadata["operateur"], "doc": docs[n - 1].metadata["document"],
                "page": docs[n - 1].metadata["page"], "text": docs[n - 1].page_content} for n in shown]
    return {"text": text.strip() if asked else strip_refs(text), "sources": sources, "show_sources": asked,
            "tags": tags, "offers": []}


if __name__ == "__main__":
    if len(sys.argv) > 1:
        r = answer(" ".join(sys.argv[1:]))
        print(r["text"], "\n\nSources :")
        for s in r["sources"]:
            print(f"  [{s['n']}] {s['op']} - {s['doc']}, p.{s['page']}")
    else:
        build_index(force=True)
        print(f"Base ChromaDB construite dans {CHROMA_DIR}/ ({get_store()._collection.count()} vecteurs).")
