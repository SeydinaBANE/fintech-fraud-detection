import pandas as pd

from ml.fraud_model import preparer_features


def test_preparer_features_calcule_les_features_engineered():
    df = pd.DataFrame(
        [
            {
                "montant": 250_000,
                "heure": 3,
                "type_tx": "transfert",
                "pays_origine": "Senegal",
                "pays_destination": "Russie",
                "est_fraude": 1,
            },
            {
                "montant": 10_000,
                "heure": 12,
                "type_tx": "paiement",
                "pays_origine": "Senegal",
                "pays_destination": "Senegal",
                "est_fraude": 0,
            },
        ]
    )

    resultat, features, encoders = preparer_features(df)

    assert resultat.loc[0, "nuit"] == 1
    assert resultat.loc[0, "gros_montant"] == 1
    assert resultat.loc[0, "international"] == 1
    assert resultat.loc[1, "nuit"] == 0
    assert resultat.loc[1, "gros_montant"] == 0
    assert resultat.loc[1, "international"] == 0
    assert features == [
        "montant",
        "heure",
        "type_tx_enc",
        "origine_enc",
        "dest_enc",
        "nuit",
        "gros_montant",
        "international",
    ]
    assert len(encoders) == 3
