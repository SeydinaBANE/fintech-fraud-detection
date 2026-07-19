import os
import pickle

import numpy as np
import pandas as pd
from sklearn.preprocessing import LabelEncoder

from domain.entities import TransactionInput
from domain.features import calculer_features


def safe_encode(encodeur: LabelEncoder, valeur: str) -> int:
    if valeur not in encodeur.classes_:
        encodeur.classes_ = np.append(encodeur.classes_, valeur)
    return int(encodeur.transform([valeur])[0])


class XGBoostFraudScorer:
    def __init__(self, model_path: str) -> None:
        if not os.path.exists(model_path):
            raise FileNotFoundError(
                f"Modèle introuvable : {model_path}. Lancez d'abord : uv run python ml/fraud_model.py"
            )
        with open(model_path, "rb") as f:
            artefacts = pickle.load(f)
        self._model = artefacts["model"]
        self._encodeur_type, self._encodeur_origine, self._encodeur_dest = artefacts["encoders"]
        self._features = artefacts["features"]

    def evaluer(self, tx: TransactionInput) -> tuple[float, bool]:
        features = calculer_features(tx)
        ligne = pd.DataFrame(
            [
                {
                    "montant": tx.montant,
                    "heure": tx.heure,
                    "type_tx_enc": safe_encode(self._encodeur_type, tx.type_tx),
                    "origine_enc": safe_encode(self._encodeur_origine, tx.pays_origine),
                    "dest_enc": safe_encode(self._encodeur_dest, tx.pays_destination),
                    "nuit": int(features.nuit),
                    "gros_montant": int(features.gros_montant),
                    "international": int(features.international),
                }
            ]
        )[self._features]
        score = float(self._model.predict_proba(ligne)[0][1])
        est_fraude = bool(self._model.predict(ligne)[0])
        return score, est_fraude
