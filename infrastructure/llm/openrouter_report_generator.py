from openai import OpenAI

from domain.entities import FraudAssessment, TransactionInput

MODELE_LLM = "anthropic/claude-haiku-4-5"
MAX_TOKENS_RAPPORT = 500


class OpenRouterReportGenerator:
    def __init__(self, api_key: str, base_url: str) -> None:
        self._client = OpenAI(api_key=api_key, base_url=base_url)

    def generer(self, tx: TransactionInput, evaluation: FraudAssessment) -> str:
        prompt = self._construire_prompt(tx, evaluation)
        response = self._client.chat.completions.create(
            model=MODELE_LLM,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=MAX_TOKENS_RAPPORT,
        )
        return response.choices[0].message.content

    @staticmethod
    def _construire_prompt(tx: TransactionInput, evaluation: FraudAssessment) -> str:
        decision = "FRAUDE DÉTECTÉE" if evaluation.est_fraude else "Transaction normale"
        return f"""Tu es un expert en détection de fraude financière pour une fintech africaine.

Analyse cette transaction et génère un rapport professionnel :

Transaction :
- Montant : {tx.montant:,.0f} FCFA
- Heure : {tx.heure}h
- Type : {tx.type_tx}
- Origine : {tx.pays_origine}
- Destination : {tx.pays_destination}
- Score de fraude : {evaluation.score:.2%}
- Décision modèle : {decision}
- Niveau de risque : {evaluation.niveau_risque.value}

Génère un rapport structuré avec :
1. Résumé de la décision (2 phrases max)
2. Facteurs de risque identifiés (liste)
3. Recommandation d'action (bloquer / surveiller / approuver)
4. Justification (2-3 phrases)

Réponds en français, de manière professionnelle et concise."""
