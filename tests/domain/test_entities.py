from domain.entities import RiskLevel, determiner_niveau_risque


def test_determiner_niveau_risque_critique_au_dessus_du_seuil():
    assert determiner_niveau_risque(0.81) == RiskLevel.CRITIQUE


def test_determiner_niveau_risque_eleve_egal_au_seuil_critique():
    assert determiner_niveau_risque(0.8) == RiskLevel.ELEVE


def test_determiner_niveau_risque_eleve_au_dessus_du_seuil():
    assert determiner_niveau_risque(0.51) == RiskLevel.ELEVE


def test_determiner_niveau_risque_faible_egal_au_seuil_eleve():
    assert determiner_niveau_risque(0.5) == RiskLevel.FAIBLE


def test_determiner_niveau_risque_faible_score_nul():
    assert determiner_niveau_risque(0.0) == RiskLevel.FAIBLE
