# Telecom AI Advisor

Assistant RAG qui recommande des offres télécoms à partir des catalogues inwi, Maroc Telecom et Orange.

## Structure

| Fichier | Rôle |
|---|---|
| `pdfs/` | les 3 catalogues PDF |
| `ingest.py` | Étape 1 : extraction PyMuPDF, nettoyage, chunks + métadonnées -> `data/chunks.json` |
| `rag.py` | Étapes 2 et 3 : embeddings HuggingFace, base ChromaDB, recherche, LLM, sources |
| `app.py` | Étape 4 : interface Streamlit (Opérateurs, Offres, Assistant) |
| `run_tests.py` | lance les 3 scénarios de test -> `tests_resultats.md` |
| `REPONSES_THEORIQUES.md` | réponses aux questions théoriques |

## Installation

```bash
python -m venv venv
venv\Scripts\activate          # Windows   (Mac/Linux : source venv/bin/activate)
pip install -r requirements.txt
```

## Choisir le LLM

**Option A : Gemini (par défaut).** Créez une clé gratuite sur https://aistudio.google.com/apikey puis :

```bash
set GOOGLE_API_KEY=votre_cle                 # Windows (cmd)
$env:GOOGLE_API_KEY="votre_cle"              # Windows (PowerShell)
export GOOGLE_API_KEY=votre_cle              # Mac / Linux
```

Si le modèle `gemini-2.5-flash` n'est plus disponible, changez-le : `set GEMINI_MODEL=gemini-2.0-flash` (ou un autre modèle listé dans AI Studio).

**Option B : Ollama (local, sans clé).** Installez Ollama (https://ollama.com), puis :

```bash
ollama pull llama3.1
set LLM_PROVIDER=ollama
```

## Lancer le projet

```bash
python ingest.py        # facultatif : data/chunks.json est déjà fourni
python rag.py           # construit la base ChromaDB (le 1er lancement télécharge le modèle d'embeddings, ~500 Mo)
streamlit run app.py    # ouvre l'application dans le navigateur, page « Assistant »
```

## Scénarios de test (captures d'écran)

Dans la page **Assistant**, cliquez sur les 3 suggestions (ce sont les 3 questions imposées) et faites une capture
de chaque réponse avec ses sources. `python run_tests.py` produit aussi un fichier texte avec les 3 réponses.

## Comment ça marche

1. `ingest.py` découpe les PDF en 323 chunks (900 caractères, chevauchement 120) avec : opérateur, document, page, type de service.
2. `rag.py` transforme chaque chunk en vecteur (HuggingFace) et le stocke dans ChromaDB avec ses métadonnées.
3. À chaque question, on cherche les 5 extraits les plus proches **par opérateur** (les 3 opérateurs sont donc toujours représentés), en appliquant les filtres opérateur / type choisis dans l'interface.
4. Les extraits numérotés sont envoyés au LLM avec des règles strictes : répondre uniquement avec les extraits, ne jamais inventer de tarif, citer `[n]`.
5. L'interface affiche la réponse, les sources citées (opérateur, document, page) et les extraits utilisés.
