import pytest

from application.predict_fraud import RAPPORT_INDISPONIBLE, PredictFraudUseCase
from domain.entities import FraudAssessment, TransactionInput, TransactionRecord, StatsSnapshot
from domain.exceptions import ErreurPersistance, ErreurScoring


class FauxScorer:
    def __init__(self, score: float, est_fraude: bool) -> None:
        self._score = score
        self._est_fraude = est_fraude

    def evaluer(self, tx: TransactionInput) -> tuple[float, bool]:
        return self._score, self._est_fraude


class ScorerEnErreur:
    def evaluer(self, tx: TransactionInput) -> tuple[float, bool]:
        raise RuntimeError("modèle indisponible")


class FauxGenerateurRapport:
    def __init__(self, rapport: str = "Rapport ok") -> None:
        self._rapport = rapport

    def generer(self, tx: TransactionInput, evaluation: FraudAssessment) -> str:
        return self._rapport


class GenerateurRapportEnErreur:
    def generer(self, tx: TransactionInput, evaluation: FraudAssessment) -> str:
        raise RuntimeError("LLM indisponible")


class FauxRepository:
    def __init__(self) -> None:
        self.transactions_enregistrees: list[tuple[TransactionInput, FraudAssessment]] = []

    def enregistrer(self, tx: TransactionInput, evaluation: FraudAssessment) -> None:
        self.transactions_enregistrees.append((tx, evaluation))

    def lister_recentes(self, limite: int) -> list[TransactionRecord]:
        return []

    def obtenir_statistiques(self) -> StatsSnapshot:
        raise NotImplementedError


class RepositoryEnErreur:
    def enregistrer(self, tx: TransactionInput, evaluation: FraudAssessment) -> None:
        raise RuntimeError("base indisponible")

    def lister_recentes(self, limite: int) -> list[TransactionRecord]:
        return []

    def obtenir_statistiques(self) -> StatsSnapshot:
        raise NotImplementedError


def _transaction() -> TransactionInput:
    return TransactionInput(
        montant=50_000,
        heure=10,
        type_tx="transfert",
        pays_origine="Senegal",
        pays_destination="Mali",
    )


def test_executer_cas_nominal_enregistre_et_retourne_le_rapport():
    repository = FauxRepository()
    use_case = PredictFraudUseCase(
        scorer=FauxScorer(score=0.2, est_fraude=False),
        generateur_rapport=FauxGenerateurRapport("Rapport détaillé"),
        repository=repository,
    )

    resultat = use_case.executer(_transaction())

    assert resultat.evaluation.score == 0.2
    assert resultat.evaluation.est_fraude is False
    assert resultat.rapport_llm == "Rapport détaillé"
    assert len(repository.transactions_enregistrees) == 1


def test_executer_rapport_llm_en_echec_utilise_le_fallback_et_persiste_quand_meme():
    repository = FauxRepository()
    use_case = PredictFraudUseCase(
        scorer=FauxScorer(score=0.9, est_fraude=True),
        generateur_rapport=GenerateurRapportEnErreur(),
        repository=repository,
    )

    resultat = use_case.executer(_transaction())

    assert resultat.rapport_llm == RAPPORT_INDISPONIBLE
    assert len(repository.transactions_enregistrees) == 1


def test_executer_scorer_en_echec_leve_erreur_scoring_et_ne_persiste_rien():
    repository = FauxRepository()
    use_case = PredictFraudUseCase(
        scorer=ScorerEnErreur(),
        generateur_rapport=FauxGenerateurRapport(),
        repository=repository,
    )

    with pytest.raises(ErreurScoring):
        use_case.executer(_transaction())

    assert repository.transactions_enregistrees == []


def test_executer_persistance_en_echec_leve_erreur_persistance():
    use_case = PredictFraudUseCase(
        scorer=FauxScorer(score=0.2, est_fraude=False),
        generateur_rapport=FauxGenerateurRapport(),
        repository=RepositoryEnErreur(),
    )

    with pytest.raises(ErreurPersistance):
        use_case.executer(_transaction())
