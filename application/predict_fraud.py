from dataclasses import dataclass

from domain.entities import FraudAssessment, TransactionInput, determiner_niveau_risque
from domain.exceptions import ErreurPersistance, ErreurScoring
from domain.ports import FraudScorer, GenerateurRapport, TransactionRepository

RAPPORT_INDISPONIBLE = "Rapport LLM indisponible."


@dataclass(frozen=True)
class PredictionResult:
    evaluation: FraudAssessment
    rapport_llm: str


class PredictFraudUseCase:
    def __init__(
        self,
        scorer: FraudScorer,
        generateur_rapport: GenerateurRapport,
        repository: TransactionRepository,
    ) -> None:
        self._scorer = scorer
        self._generateur_rapport = generateur_rapport
        self._repository = repository

    def executer(self, tx: TransactionInput) -> PredictionResult:
        try:
            score, est_fraude = self._scorer.evaluer(tx)
        except Exception as e:
            raise ErreurScoring(str(e)) from e

        evaluation = FraudAssessment(
            score=score,
            est_fraude=est_fraude,
            niveau_risque=determiner_niveau_risque(score),
        )

        try:
            rapport = self._generateur_rapport.generer(tx, evaluation)
        except Exception:
            rapport = RAPPORT_INDISPONIBLE

        try:
            self._repository.enregistrer(tx, evaluation)
        except Exception as e:
            raise ErreurPersistance(str(e)) from e

        return PredictionResult(evaluation=evaluation, rapport_llm=rapport)
