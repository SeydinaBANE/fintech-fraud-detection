from unittest.mock import MagicMock, patch

from domain.entities import FraudAssessment, RiskLevel, TransactionInput
from infrastructure.llm.openrouter_report_generator import (
    MAX_TOKENS_RAPPORT,
    MODELE_LLM,
    OpenRouterReportGenerator,
)


def _transaction() -> TransactionInput:
    return TransactionInput(
        montant=50_000,
        heure=2,
        type_tx="transfert",
        pays_origine="Senegal",
        pays_destination="Russie",
    )


@patch("infrastructure.llm.openrouter_report_generator.OpenAI")
def test_generer_retourne_le_contenu_de_la_reponse_llm(mock_openai_cls):
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.choices[0].message.content = "Rapport généré"
    mock_client.chat.completions.create.return_value = mock_response
    mock_openai_cls.return_value = mock_client

    generateur = OpenRouterReportGenerator(api_key="fake", base_url="https://openrouter.ai/api/v1")
    evaluation = FraudAssessment(score=0.92, est_fraude=True, niveau_risque=RiskLevel.CRITIQUE)
    rapport = generateur.generer(_transaction(), evaluation)

    assert rapport == "Rapport généré"
    _, kwargs = mock_client.chat.completions.create.call_args
    assert kwargs["model"] == MODELE_LLM
    assert kwargs["max_tokens"] == MAX_TOKENS_RAPPORT
    assert "CRITIQUE" in kwargs["messages"][0]["content"]
    assert "FRAUDE DÉTECTÉE" in kwargs["messages"][0]["content"]


@patch("infrastructure.llm.openrouter_report_generator.OpenAI")
def test_generer_transaction_normale_mentionne_decision_normale(mock_openai_cls):
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_response.choices[0].message.content = "OK"
    mock_client.chat.completions.create.return_value = mock_response
    mock_openai_cls.return_value = mock_client

    generateur = OpenRouterReportGenerator(api_key="fake", base_url="https://openrouter.ai/api/v1")
    evaluation = FraudAssessment(score=0.1, est_fraude=False, niveau_risque=RiskLevel.FAIBLE)
    generateur.generer(_transaction(), evaluation)

    _, kwargs = mock_client.chat.completions.create.call_args
    assert "Transaction normale" in kwargs["messages"][0]["content"]
