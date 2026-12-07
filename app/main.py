"""API de prédiction VéloCité : la station de l'Accor Arena sera-t-elle vide dans l'heure ?"""
import sys
from pathlib import Path
from typing import Literal

import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

# Chemins calculés à partir de ce fichier, et non du dossier courant :
# l'API démarre quel que soit le dossier d'où on la lance (et dans Docker).
RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE / "src"))
from predict import charger_modele, preparer  # noqa: E402

# Version du service, lue dans le fichier VERSION : on sait toujours ce qui tourne
VERSION = (RACINE / "VERSION").read_text(encoding="utf-8").strip()
SEUIL_DECISION = 0.5   # au-dessus : on annonce la station vide dans l'heure

app = FastAPI(title="VéloCité - station Accor Arena vide dans l'heure", version=VERSION)
model = charger_modele(RACINE / "models" / "model.pkl")


class Releve(BaseModel):
    """Un relevé horaire. Toute valeur hors de ces règles est refusée avec une erreur 422."""
    model_config = ConfigDict(extra="forbid")   # champ inconnu (faute de frappe) -> refusé

    heure: int = Field(ge=0, le=23)                             # 25 -> refusé
    jour_semaine: Literal["lundi", "mardi", "mercredi", "jeudi", "vendredi",
                          "samedi", "dimanche"]
    vacances_scolaires: Literal[0, 1]
    jour_ferie: Literal[0, 1]
    meteo: Literal["soleil", "nuageux", "pluie"]                # « neige » -> refusé
    temperature: float = Field(ge=-30, le=50)
    velos_dispo: int = Field(ge=0, le=35)                       # 35 bornes à la station
    evenement_arena: Literal["aucun", "concert", "spectacle"]


@app.get("/health")
def health():
    return {"status": "ok", "version": VERSION}


@app.post("/predict")
def predict(releve: Releve):
    X = preparer(pd.DataFrame([releve.model_dump()]), model.feature_names_in_)
    risque = float(model.predict_proba(X)[0, 1])
    return {"risque": round(risque, 3), "vide_dans_1h": risque >= SEUIL_DECISION,
            "version": VERSION}
