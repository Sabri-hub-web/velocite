"""Prépare les données : encodage, découpage entraînement / test.

Tous les réglages viennent de params.yaml ; la graine (seed) rend le découpage
identique à chaque exécution.
"""
import os
import sys

import pandas as pd
import yaml
from sklearn.model_selection import train_test_split

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from predict import EVENEMENT, JOURS, METEO  # noqa: E402  (un seul encodage pour tout le projet)

with open("params.yaml", encoding="utf-8") as f:
    params = yaml.safe_load(f)["prepare"]

df = pd.read_csv("data/raw/releves.csv")
df = df.drop(columns=["date_heure", "evenement_nom"])

# Encodage de la météo, du jour et de l'événement (mêmes tables que l'API, dans predict.py)
df["meteo"] = df["meteo"].map(METEO)
df["jour_semaine"] = df["jour_semaine"].map(JOURS)
df["evenement_arena"] = df["evenement_arena"].map(EVENEMENT)

train, test = train_test_split(df, test_size=params["test_size"],
                               random_state=params["seed"],      # graine : même découpage à chaque fois
                               stratify=df["vide_dans_1h"])

os.makedirs("data/processed", exist_ok=True)
train.to_csv("data/processed/train.csv", index=False)
test.to_csv("data/processed/test.csv", index=False)
print("train :", train.shape, "test :", test.shape)
