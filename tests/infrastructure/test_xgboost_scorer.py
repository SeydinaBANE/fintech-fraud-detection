import pickle
from pathlib import Path

import numpy as np
import pytest
from sklearn.preprocessing import LabelEncoder

from domain.entities import TransactionInput
from infrastructure.ml.xgboost_scorer import XGBoostFraudScorer


class FauxModel:
    def predict_proba(self, X):
        return np.array([[0.7, 0.3]])

    def predict(self, X):
        return np.array([0])


def _creer_pickle_modele(tmp_path: Path) -> str:
    le_type = LabelEncoder().fit(["transfert", "paiement"])
    le_origine = LabelEncoder().fit(["Senegal", "Mali"])
    le_dest = LabelEncoder().fit(["Senegal", "Mali"])
    artefacts = {
        "model": FauxModel(),
        "encoders": (le_type, le_origine, le_dest),
        "features": [
            "montant",
            "heure",
            "type_tx_enc",
            "origine_enc",
            "dest_enc",
            "nuit",
            "gros_montant",
            "international",
        ],
    }
    chemin = tmp_path / "fraud_model.pkl"
    with open(chemin, "wb") as f:
        pickle.dump(artefacts, f)
    return str(chemin)


def test_evaluer_retourne_score_et_decision_du_modele(tmp_path):
    scorer = XGBoostFraudScorer(_creer_pickle_modele(tmp_path))
    tx = TransactionInput(
        montant=50_000,
        heure=10,
        type_tx="transfert",
        pays_origine="Senegal",
        pays_destination="Mali",
    )

    score, est_fraude = scorer.evaluer(tx)

    assert score == 0.3
    assert est_fraude is False


def test_evaluer_encode_dynamiquement_une_valeur_inconnue(tmp_path):
    scorer = XGBoostFraudScorer(_creer_pickle_modele(tmp_path))
    tx = TransactionInput(
        montant=50_000,
        heure=10,
        type_tx="retrait",
        pays_origine="Senegal",
        pays_destination="Nigeria",
    )

    score, est_fraude = scorer.evaluer(tx)

    assert isinstance(score, float)
    assert isinstance(est_fraude, bool)


def test_constructeur_leve_erreur_si_pickle_absent(tmp_path):
    with pytest.raises(FileNotFoundError):
        XGBoostFraudScorer(str(tmp_path / "absent.pkl"))
