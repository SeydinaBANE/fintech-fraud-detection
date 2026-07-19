from typing import Protocol

from domain.entities import (
    FraudAssessment,
    StatsSnapshot,
    TransactionInput,
    TransactionRecord,
)


class FraudScorer(Protocol):
    def evaluer(self, tx: TransactionInput) -> tuple[float, bool]: ...


class GenerateurRapport(Protocol):
    def generer(self, tx: TransactionInput, evaluation: FraudAssessment) -> str: ...


class TransactionRepository(Protocol):
    def enregistrer(self, tx: TransactionInput, evaluation: FraudAssessment) -> None: ...

    def lister_recentes(self, limite: int) -> list[TransactionRecord]: ...

    def obtenir_statistiques(self) -> StatsSnapshot: ...
