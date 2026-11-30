"""Tests du modèle entraîné. À lancer après ./run.sh."""
import json
import pickle

import pandas as pd
import pytest
import yaml

from predict import preparer


@pytest.fixture(scope="module")
def modele():
    try:
        with open("models/model.pkl", "rb") as f:
            return pickle.load(f)
    except FileNotFoundError:
        pytest.fail("models/model.pkl absent : lancez d'abord ./run.sh")


def risque(modele, **modifs):
    """Risque prédit pour un relevé « mardi 15 h, nuageux, 15 vélos », légèrement modifié."""
    base = {"heure": 15, "jour_semaine": "mardi", "vacances_scolaires": 0, "jour_ferie": 0,
            "meteo": "nuageux", "temperature": 12.0, "velos_dispo": 15, "evenement_arena": "aucun"}
    X = preparer(pd.DataFrame([base | modifs]), modele.feature_names_in_)
    return modele.predict_proba(X)[0, 1]


def test_metriques_au_dessus_des_seuils():
    with open("metrics.json", encoding="utf-8") as f:
        metriques = json.load(f)
    with open("params.yaml", encoding="utf-8") as f:
        seuils = yaml.safe_load(f)["seuils"]
    assert metriques["roc_auc"] >= seuils["roc_auc_min"]
    assert metriques["f1"] >= seuils["f1_min"]


def test_probabilites_entre_0_et_1(modele):
    test = pd.read_csv("data/processed/test.csv")
    proba = modele.predict_proba(test.drop(columns=["vide_dans_1h"]))[:, 1]
    assert ((proba >= 0) & (proba <= 1)).all()


def test_sortie_de_concert_plus_risquee_qu_une_nuit_calme(modele):
    concert = risque(modele, heure=22, evenement_arena="concert", velos_dispo=3)
    nuit = risque(modele, heure=3, velos_dispo=30)
    assert concert > nuit


def test_moins_de_velos_ne_diminue_pas_le_risque(modele):
    assert risque(modele, velos_dispo=1) >= risque(modele, velos_dispo=30)
