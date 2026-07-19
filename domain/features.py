from domain.entities import FeaturesTransaction, TransactionInput

SEUIL_HEURE_NUIT = 5
SEUIL_GROS_MONTANT = 200_000


def calculer_nuit(heure: int) -> bool:
    return heure <= SEUIL_HEURE_NUIT


def calculer_gros_montant(montant: float) -> bool:
    return montant > SEUIL_GROS_MONTANT


def calculer_international(pays_origine: str, pays_destination: str) -> bool:
    return pays_origine != pays_destination


def calculer_features(tx: TransactionInput) -> FeaturesTransaction:
    return FeaturesTransaction(
        nuit=calculer_nuit(tx.heure),
        gros_montant=calculer_gros_montant(tx.montant),
        international=calculer_international(tx.pays_origine, tx.pays_destination),
    )
