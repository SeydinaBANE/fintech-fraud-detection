import os
import pickle
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Fraud Detection API")

DB_URL = f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"
engine = create_engine(DB_URL)

model_path = "ml/fraud_model.pkl"
if not os.path.exists(model_path):
    raise FileNotFoundError(f"Modèle introuvable : {model_path}. Lancez d'abord : uv run python ml/fraud_model.py")

with open(model_path, "rb") as f:
    artefacts = pickle.load(f)
model    = artefacts["model"]
encoders = artefacts["encoders"]
features = artefacts["features"]

client_llm = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url=os.getenv("OPENROUTER_BASE_URL")
)

class Transaction(BaseModel):
    montant:          float = Field(..., gt=0, description="Montant en FCFA")
    heure:            int   = Field(..., ge=0, le=23, description="Heure de la transaction (0-23)")
    type_tx:          str
    pays_origine:     str
    pays_destination: str

def safe_encode(le, val):
    if val not in le.classes_:
        le.classes_ = np.append(le.classes_, val)
    return int(le.transform([val])[0])

def encoder_transaction(tx: Transaction):
    le_type, le_origine, le_dest = encoders
    nuit          = 1 if tx.heure <= 5 else 0
    gros_montant  = 1 if tx.montant > 200000 else 0
    international = 1 if tx.pays_origine != tx.pays_destination else 0
    return pd.DataFrame([{
        "montant":       tx.montant,
        "heure":         tx.heure,
        "type_tx_enc":   safe_encode(le_type,    tx.type_tx),
        "origine_enc":   safe_encode(le_origine, tx.pays_origine),
        "dest_enc":      safe_encode(le_dest,    tx.pays_destination),
        "nuit":          nuit,
        "gros_montant":  gros_montant,
        "international": international
    }])

def generer_rapport_llm(tx: Transaction, score: float, est_fraude: int) -> str:
    niveau = "CRITIQUE" if score > 0.8 else "ÉLEVÉ" if score > 0.5 else "FAIBLE"
    prompt = f"""Tu es un expert en détection de fraude financière pour une fintech africaine.

Analyse cette transaction et génère un rapport professionnel :

Transaction :
- Montant : {tx.montant:,.0f} FCFA
- Heure : {tx.heure}h
- Type : {tx.type_tx}
- Origine : {tx.pays_origine}
- Destination : {tx.pays_destination}
- Score de fraude : {score:.2%}
- Décision modèle : {"FRAUDE DÉTECTÉE" if est_fraude else "Transaction normale"}
- Niveau de risque : {niveau}

Génère un rapport structuré avec :
1. Résumé de la décision (2 phrases max)
2. Facteurs de risque identifiés (liste)
3. Recommandation d'action (bloquer / surveiller / approuver)
4. Justification (2-3 phrases)

Réponds en français, de manière professionnelle et concise."""

    response = client_llm.chat.completions.create(
        model="anthropic/claude-haiku-4-5",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=500
    )
    return response.choices[0].message.content

@app.get("/")
def home():
    return {"message": "Fraud Detection API opérationnelle", "status": "ok"}

@app.post("/predict")
def predict(tx: Transaction):
    try:
        X          = encoder_transaction(tx)
        score      = float(model.predict_proba(X)[0][1])
        est_fraude = int(model.predict(X)[0])
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur lors de la prédiction : {e}")

    try:
        rapport = generer_rapport_llm(tx, score, est_fraude)
    except Exception:
        rapport = "Rapport LLM indisponible."

    try:
        with engine.connect() as conn:
            conn.execute(text("""
                INSERT INTO transactions
                  (compte_id, type_tx, montant, pays_origine, pays_destination, heure, est_fraude, score_fraude)
                VALUES (1, :type_tx, :montant, :origine, :dest, :heure, :fraude, :score)
            """), {
                "type_tx": tx.type_tx, "montant": tx.montant,
                "origine": tx.pays_origine, "dest": tx.pays_destination,
                "heure": tx.heure, "fraude": est_fraude, "score": score
            })
            conn.commit()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur base de données : {e}")

    return {
        "score_fraude":  round(score, 4),
        "est_fraude":    est_fraude,
        "niveau_risque": "CRITIQUE" if score > 0.8 else "ÉLEVÉ" if score > 0.5 else "FAIBLE",
        "rapport_llm":   rapport
    }

@app.get("/transactions")
def get_transactions():
    try:
        df = pd.read_sql("""
            SELECT t.id, u.nom, t.type_tx, t.montant,
                   t.pays_destination, t.heure,
                   t.est_fraude, t.score_fraude, t.created_at
            FROM transactions t
            JOIN comptes c ON c.id = t.compte_id
            JOIN users u ON u.id = c.user_id
            ORDER BY t.created_at DESC LIMIT 20
        """, engine)
        return df.to_dict(orient="records")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur base de données : {e}")

@app.get("/stats")
def get_stats():
    try:
        with engine.connect() as conn:
            result = conn.execute(text("""
                SELECT
                    COUNT(*) AS total,
                    SUM(est_fraude) AS nb_fraudes,
                    ROUND(AVG(score_fraude)::numeric, 4) AS score_moyen,
                    ROUND(SUM(CASE WHEN est_fraude=1 THEN montant ELSE 0 END)::numeric, 0) AS montant_fraude
                FROM transactions
            """)).fetchone()
        return {
            "total_transactions":  result[0],
            "nb_fraudes":          result[1],
            "score_moyen":         float(result[2]),
            "montant_fraude_fcfa": float(result[3])
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur base de données : {e}")
