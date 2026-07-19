import os
import pickle
import mlflow
import mlflow.sklearn
import pandas as pd
import numpy as np
from sqlalchemy import create_engine
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier
from dotenv import load_dotenv

from domain.features import calculer_gros_montant, calculer_international, calculer_nuit

load_dotenv()

DB_URL = f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}/{os.getenv('DB_NAME')}"

def get_data():
    engine = create_engine(DB_URL)
    df = pd.read_sql("""
        SELECT
            t.montant,
            t.heure,
            t.type_tx,
            t.pays_origine,
            t.pays_destination,
            t.est_fraude
        FROM transactions t
    """, engine)
    return df

def preparer_features(df):
    le_type = LabelEncoder()
    le_origine = LabelEncoder()
    le_dest = LabelEncoder()

    df["type_tx_enc"]   = le_type.fit_transform(df["type_tx"])
    df["origine_enc"]   = le_origine.fit_transform(df["pays_origine"])
    df["dest_enc"]      = le_dest.fit_transform(df["pays_destination"])
    df["nuit"]          = df["heure"].apply(calculer_nuit).astype(int)
    df["gros_montant"]  = df["montant"].apply(calculer_gros_montant).astype(int)
    df["international"] = df.apply(
        lambda ligne: calculer_international(ligne["pays_origine"], ligne["pays_destination"]), axis=1
    ).astype(int)

    features = ["montant", "heure", "type_tx_enc", "origine_enc",
                "dest_enc", "nuit", "gros_montant", "international"]
    return df, features, (le_type, le_origine, le_dest)

def entrainer():
    print("Chargement des données...")
    df = get_data()
    df, features, encoders = preparer_features(df)

    X = df[features]
    y = df["est_fraude"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.3, random_state=42, stratify=y
    )

    # Compenser le déséquilibre des classes (fraude minoritaire)
    scale_pos_weight = (len(y_train) - y_train.sum()) / y_train.sum()
    print(f"scale_pos_weight = {scale_pos_weight:.2f} (ratio normal/fraude)")

    mlflow.set_experiment("fraud_detection")

    with mlflow.start_run(run_name="xgboost_v1"):
        model = XGBClassifier(
            n_estimators=100,
            max_depth=4,
            learning_rate=0.1,
            scale_pos_weight=scale_pos_weight,
            random_state=42,
            eval_metric="logloss"
        )
        model.fit(X_train, y_train)

        y_pred  = model.predict(X_test)
        y_proba = model.predict_proba(X_test)[:, 1]

        auc = roc_auc_score(y_test, y_proba) if len(np.unique(y_test)) > 1 else 1.0

        mlflow.log_param("n_estimators",      100)
        mlflow.log_param("max_depth",         4)
        mlflow.log_param("learning_rate",     0.1)
        mlflow.log_param("scale_pos_weight",  round(float(scale_pos_weight), 4))
        mlflow.log_metric("auc", auc)
        mlflow.sklearn.log_model(model, "model")

        print("\nRésultats :")
        print(classification_report(y_test, y_pred, zero_division=0))
        print(f"AUC Score : {auc:.4f}")

        os.makedirs("ml", exist_ok=True)
        with open("ml/fraud_model.pkl", "wb") as f:
            pickle.dump({"model": model, "encoders": encoders, "features": features}, f)
        print("Modèle sauvegardé : ml/fraud_model.pkl")

        print("\nPrédictions sur toutes les transactions :")
        df["score_fraude"]    = model.predict_proba(X)[:, 1].round(4)
        df["est_fraude_pred"] = model.predict(X)
        print(df[["montant", "heure", "pays_destination", "nuit",
                  "international", "est_fraude", "est_fraude_pred",
                  "score_fraude"]].to_string())

if __name__ == "__main__":
    entrainer()
