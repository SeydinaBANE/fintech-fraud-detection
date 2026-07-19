from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class RiskLevel(str, Enum):
    CRITIQUE = "CRITIQUE"
    ELEVE = "ÉLEVÉ"
    FAIBLE = "FAIBLE"


SEUIL_SCORE_CRITIQUE = 0.8
SEUIL_SCORE_ELEVE = 0.5


def determiner_niveau_risque(score: float) -> RiskLevel:
    if score > SEUIL_SCORE_CRITIQUE:
        return RiskLevel.CRITIQUE
    if score > SEUIL_SCORE_ELEVE:
        return RiskLevel.ELEVE
    return RiskLevel.FAIBLE


@dataclass(frozen=True)
class TransactionInput:
    montant: float
    heure: int
    type_tx: str
    pays_origine: str
    pays_destination: str


@dataclass(frozen=True)
class FeaturesTransaction:
    nuit: bool
    gros_montant: bool
    international: bool


@dataclass(frozen=True)
class FraudAssessment:
    score: float
    est_fraude: bool
    niveau_risque: RiskLevel


@dataclass(frozen=True)
class TransactionRecord:
    id: int
    nom: str
    type_tx: str
    montant: float
    pays_destination: str
    heure: int
    est_fraude: int
    score_fraude: float
    created_at: datetime


@dataclass(frozen=True)
class StatsSnapshot:
    total_transactions: int
    nb_fraudes: int
    score_moyen: float
    montant_fraude_fcfa: float
