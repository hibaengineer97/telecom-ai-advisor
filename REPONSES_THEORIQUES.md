# Questions théoriques

## 1. Qu'est-ce que l'intelligence artificielle générative ? Différence entre un LLM et un modèle de Machine Learning classique ?

L'IA générative regroupe les modèles capables de **créer de nouveaux contenus** (texte, image, audio, code, vidéo) à partir de ce qu'ils ont appris sur de très grandes quantités de données, au lieu de seulement analyser ou classer des données existantes.

| | Machine Learning classique | LLM (IA générative) |
|---|---|---|
| Objectif | Une tâche précise : classer, prédire une valeur, détecter une anomalie | Comprendre et produire du langage, pour de nombreuses tâches |
| Données | Jeu de données étiqueté, propre à la tâche, souvent de taille modérée | Corpus de textes gigantesque, en grande partie non étiqueté |
| Entraînement | Un modèle par problème (régression, arbre de décision, SVM, réseau de neurones...) | Un seul modèle généraliste, pré-entraîné puis éventuellement affiné |
| Entrée / sortie | Variables structurées -> étiquette ou nombre | Texte (prompt) -> texte généré |
| Exemple | Prédire si un client va résilier son abonnement | Rédiger une réponse à un client ou comparer deux offres |

Un LLM reste un modèle de Machine Learning (apprentissage profond), mais il est généraliste, génératif et se pilote par des instructions en langage naturel.

## 2. Qu'est-ce qu'un LLM ? Exemples de modèles

Un **LLM (Large Language Model)** est un réseau de neurones de type *Transformer*, doté de milliards de paramètres, entraîné à **prédire le mot (token) suivant** dans un texte. Cet entraînement sur d'énormes corpus lui permet de comprendre des consignes, résumer, traduire, raisonner et générer du texte.

Exemples : GPT (OpenAI), Gemini (Google), Claude (Anthropic), Llama (Meta), Mistral, Qwen, DeepSeek. Certains sont accessibles par API (Gemini, GPT, Claude), d'autres peuvent tourner en local avec Ollama (Llama, Mistral).

Limites : ils peuvent **halluciner** (inventer une information plausible mais fausse), leurs connaissances s'arrêtent à la date d'entraînement, et ils ne connaissent pas les documents privés d'une entreprise.

## 3. Qu'est-ce que le RAG ? Quel problème résout-il ?

Le **RAG (Retrieval-Augmented Generation)** consiste à **chercher d'abord les passages pertinents** dans une base de documents, puis à les fournir au LLM dans le prompt pour qu'il génère sa réponse **à partir de ces passages**.

Il résout trois problèmes :
- **Les hallucinations** : la réponse est ancrée dans des documents réels (ici, les catalogues), avec des sources citables.
- **Les connaissances absentes ou périmées** : le LLM ne connaît pas les tarifs 2026 des opérateurs ; la base documentaire les lui apporte, sans réentraîner le modèle.
- **Les données privées** : on peut exploiter des documents internes sans les intégrer au modèle, et mettre à jour la base en remplaçant simplement les PDF.

## 4. Principales étapes d'une architecture RAG

**Phase d'indexation (hors ligne)**
1. **Chargement** des documents (PDF des catalogues, extraits avec PyMuPDF).
2. **Nettoyage et découpage** en chunks (morceaux de texte), avec métadonnées : opérateur, document, page, type de service.
3. **Embeddings** : chaque chunk est transformé en vecteur numérique par un modèle d'embeddings (HuggingFace), de sorte que des textes de sens proche aient des vecteurs proches.
4. **Stockage** des vecteurs et des métadonnées dans une base vectorielle (ChromaDB).

**Phase de question (en ligne)**
5. **Embedding de la question** de l'utilisateur avec le même modèle.
6. **Recherche de similarité** dans ChromaDB : récupération des chunks les plus proches (avec filtres sur les métadonnées).
7. **Construction du prompt** : consignes + extraits retrouvés + question.
8. **Génération** de la réponse par le LLM (Gemini ou Ollama), limitée aux extraits fournis.
9. **Affichage** de la réponse avec les **sources** utilisées (opérateur, document, page).
