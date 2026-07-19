from unittest.mock import MagicMock

from domain.entities import FraudAssessment, RiskLevel, TransactionInput
from infrastructure.persistence.postgres_repository import (
    COMPTE_ID_PAR_DEFAUT,
    PostgresTransactionRepository,
)


def _mock_engine(mock_conn: MagicMock) -> MagicMock:
    mock_engine = MagicMock()
    mock_engine.connect.return_value.__enter__.return_value = mock_conn
    mock_engine.connect.return_value.__exit__.return_value = False
    return mock_engine


def test_enregistrer_insere_avec_le_compte_par_defaut_et_commit():
    mock_conn = MagicMock()
    repository = PostgresTransactionRepository(_mock_engine(mock_conn))
    tx = TransactionInput(
        montant=50_000,
        heure=10,
        type_tx="transfert",
        pays_origine="Senegal",
        pays_destination="Mali",
    )
    evaluation = FraudAssessment(score=0.42, est_fraude=False, niveau_risque=RiskLevel.FAIBLE)

    repository.enregistrer(tx, evaluation)

    params = mock_conn.execute.call_args[0][1]
    assert params["compte_id"] == COMPTE_ID_PAR_DEFAUT
    assert params["montant"] == 50_000
    assert params["fraude"] == 0
    mock_conn.commit.assert_called_once()


def test_lister_recentes_mappe_les_lignes_vers_transaction_record():
    mock_conn = MagicMock()
    mock_conn.execute.return_value.mappings.return_value.all.return_value = [
        {
            "id": 1,
            "nom": "Awa",
            "type_tx": "transfert",
            "montant": 50000,
            "pays_destination": "Mali",
            "heure": 10,
            "est_fraude": 0,
            "score_fraude": 0.1,
            "created_at": "2026-01-01",
        },
    ]
    repository = PostgresTransactionRepository(_mock_engine(mock_conn))

    resultats = repository.lister_recentes(limite=20)

    assert len(resultats) == 1
    assert resultats[0].nom == "Awa"
    assert resultats[0].montant == 50000.0


def test_lister_recentes_liste_vide_si_aucune_transaction():
    mock_conn = MagicMock()
    mock_conn.execute.return_value.mappings.return_value.all.return_value = []
    repository = PostgresTransactionRepository(_mock_engine(mock_conn))

    assert repository.lister_recentes(limite=20) == []


def test_obtenir_statistiques_mappe_la_ligne_agregee():
    mock_conn = MagicMock()
    mock_conn.execute.return_value.mappings.return_value.one.return_value = {
        "total": 100,
        "nb_fraudes": 5,
        "score_moyen": 0.12,
        "montant_fraude": 250000,
    }
    repository = PostgresTransactionRepository(_mock_engine(mock_conn))

    stats = repository.obtenir_statistiques()

    assert stats.total_transactions == 100
    assert stats.nb_fraudes == 5
    assert stats.montant_fraude_fcfa == 250000.0
