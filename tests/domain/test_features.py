from domain.entities import TransactionInput
from domain.features import (
    calculer_features,
    calculer_gros_montant,
    calculer_international,
    calculer_nuit,
)


def test_calculer_nuit_heure_limite_nuit():
    assert calculer_nuit(5) is True


def test_calculer_nuit_heure_limite_jour():
    assert calculer_nuit(6) is False


def test_calculer_gros_montant_seuil_normal():
    assert calculer_gros_montant(200_000) is False


def test_calculer_gros_montant_seuil_depasse():
    assert calculer_gros_montant(200_001) is True


def test_calculer_international_meme_pays():
    assert calculer_international("Senegal", "Senegal") is False


def test_calculer_international_pays_differents():
    assert calculer_international("Senegal", "Russie") is True


def test_calculer_features_combine_les_trois_regles():
    tx = TransactionInput(
        montant=250_000,
        heure=3,
        type_tx="transfert",
        pays_origine="Senegal",
        pays_destination="Russie",
    )
    features = calculer_features(tx)
    assert features.nuit is True
    assert features.gros_montant is True
    assert features.international is True
