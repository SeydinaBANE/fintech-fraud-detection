import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import create_engine

from application.predict_fraud import PredictFraudUseCase
from domain.entities import TransactionInput
from domain.exceptions import ErreurPersistance, ErreurScoring
from infrastructure.llm.openrouter_report_generator import OpenRouterReportGenerator
from infrastructure.ml.xgboost_scorer import XGBoostFraudScorer
from infrastructure.persistence.postgres_repository import PostgresTransactionRepository

load_dotenv()

app = FastAPI(title="Fraud Detection API")

DB_URL = f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
engine = create_engine(DB_URL)

MODEL_PATH = "ml/fraud_model.pkl"

scorer = XGBoostFraudScorer(MODEL_PATH)
generateur_rapport = OpenRouterReportGenerator(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url=os.getenv("OPENROUTER_BASE_URL"),
)
repository = PostgresTransactionRepository(engine)
predict_use_case = PredictFraudUseCase(scorer, generateur_rapport, repository)


class Transaction(BaseModel):
    montant:          float = Field(..., gt=0, description="Montant en FCFA")
    heure:            int   = Field(..., ge=0, le=23, description="Heure de la transaction (0-23)")
    type_tx:          str
    pays_origine:     str
    pays_destination: str


@app.get("/")
def home():
    return {"message": "Fraud Detection API opérationnelle", "status": "ok"}


@app.post("/predict")
def predict(tx: Transaction):
    domain_tx = TransactionInput(
        montant=tx.montant,
        heure=tx.heure,
        type_tx=tx.type_tx,
        pays_origine=tx.pays_origine,
        pays_destination=tx.pays_destination,
    )

    try:
        resultat = predict_use_case.executer(domain_tx)
    except ErreurScoring as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la prédiction : {e}")
    except ErreurPersistance as e:
        raise HTTPException(status_code=500, detail=f"Erreur base de données : {e}")

    return {
        "score_fraude":  round(resultat.evaluation.score, 4),
        "est_fraude":    int(resultat.evaluation.est_fraude),
        "niveau_risque": resultat.evaluation.niveau_risque.value,
        "rapport_llm":   resultat.rapport_llm,
    }


@app.get("/transactions")
def get_transactions():
    try:
        return repository.lister_recentes(20)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur base de données : {e}")


@app.get("/stats")
def get_stats():
    try:
        return repository.obtenir_statistiques()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur base de données : {e}")
