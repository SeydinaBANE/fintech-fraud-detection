from sqlalchemy import Engine, text

from domain.entities import (
    FraudAssessment,
    StatsSnapshot,
    TransactionInput,
    TransactionRecord,
)

COMPTE_ID_PAR_DEFAUT = 1
LIMITE_TRANSACTIONS_RECENTES = 20


class PostgresTransactionRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def enregistrer(self, tx: TransactionInput, evaluation: FraudAssessment) -> None:
        with self._engine.connect() as conn:
            conn.execute(
                text(
                    """
                    INSERT INTO transactions
                      (compte_id, type_tx, montant, pays_origine, pays_destination, heure, est_fraude, score_fraude)
                    VALUES (:compte_id, :type_tx, :montant, :origine, :dest, :heure, :fraude, :score)
                    """
                ),
                {
                    "compte_id": COMPTE_ID_PAR_DEFAUT,
                    "type_tx": tx.type_tx,
                    "montant": tx.montant,
                    "origine": tx.pays_origine,
                    "dest": tx.pays_destination,
                    "heure": tx.heure,
                    "fraude": int(evaluation.est_fraude),
                    "score": evaluation.score,
                },
            )
            conn.commit()

    def lister_recentes(self, limite: int = LIMITE_TRANSACTIONS_RECENTES) -> list[TransactionRecord]:
        with self._engine.connect() as conn:
            lignes = (
                conn.execute(
                    text(
                        """
                        SELECT t.id, u.nom, t.type_tx, t.montant,
                               t.pays_destination, t.heure,
                               t.est_fraude, t.score_fraude, t.created_at
                        FROM transactions t
                        JOIN comptes c ON c.id = t.compte_id
                        JOIN users u ON u.id = c.user_id
                        ORDER BY t.created_at DESC LIMIT :limite
                        """
                    ),
                    {"limite": limite},
                )
                .mappings()
                .all()
            )
        return [
            TransactionRecord(
                id=ligne["id"],
                nom=ligne["nom"],
                type_tx=ligne["type_tx"],
                montant=float(ligne["montant"]),
                pays_destination=ligne["pays_destination"],
                heure=ligne["heure"],
                est_fraude=ligne["est_fraude"],
                score_fraude=float(ligne["score_fraude"]),
                created_at=ligne["created_at"],
            )
            for ligne in lignes
        ]

    def obtenir_statistiques(self) -> StatsSnapshot:
        with self._engine.connect() as conn:
            resultat = (
                conn.execute(
                    text(
                        """
                        SELECT
                            COUNT(*) AS total,
                            SUM(est_fraude) AS nb_fraudes,
                            ROUND(AVG(score_fraude)::numeric, 4) AS score_moyen,
                            ROUND(SUM(CASE WHEN est_fraude=1 THEN montant ELSE 0 END)::numeric, 0) AS montant_fraude
                        FROM transactions
                        """
                    )
                )
                .mappings()
                .one()
            )
        return StatsSnapshot(
            total_transactions=resultat["total"],
            nb_fraudes=resultat["nb_fraudes"],
            score_moyen=float(resultat["score_moyen"]),
            montant_fraude_fcfa=float(resultat["montant_fraude"]),
        )
