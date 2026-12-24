"""Lance les 3 scénarios de test obligatoires et enregistre les réponses dans tests_resultats.md.
Usage :  python run_tests.py      (la base ChromaDB et le LLM doivent être configurés, voir README.md)
"""
import rag

QUESTIONS = [
    "Quelles sont les offres mobiles proposées par les trois opérateurs ?",
    "Quelles sont les offres data pour entreprises proposées par les trois opérateurs ?",
    "Quelle offre recommandez-vous pour une entreprise ayant besoin d'une connexion Internet professionnelle ?",
]

out = ["# Résultats des scénarios de test\n"]
for i, q in enumerate(QUESTIONS, 1):
    r = rag.answer(q)
    out.append(f"## Scénario {i}\n\n**Question :** {q}\n\n**Réponse :**\n\n{r['text']}\n\n**Sources :**\n")
    out += [f"- [{s['n']}] {s['op']} : {s['doc']}, page {s['page']}" for s in r["sources"]]
    out.append("")
    print(f"Scénario {i} terminé ({len(r['sources'])} sources)")
open("tests_resultats.md", "w", encoding="utf-8").write("\n".join(out))
print("Résultats enregistrés dans tests_resultats.md")
