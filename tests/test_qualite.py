"""Tests du code de la porte de qualité (sans modèle ni données)."""
import yaml

from verifier_qualite import verifier

SEUILS = {"roc_auc_min": 0.85, "f1_min": 0.55}


def test_modele_au_dessus_des_seuils_accepte():
    assert verifier({"roc_auc": 0.8588, "f1": 0.5874}, SEUILS) == []


def test_auc_trop_basse_refusee():
    # Arbres sans limite de profondeur : AUC 0.8482, sous la règle naïve « peu de vélos »
    assert verifier({"roc_auc": 0.8482, "f1": 0.5738}, SEUILS) == ["roc_auc = 0.8482 < 0.85"]


def test_f1_trop_bas_refuse():
    assert verifier({"roc_auc": 0.90, "f1": 0.33}, SEUILS) == ["f1 = 0.33 < 0.55"]


def test_seuil_exactement_atteint_accepte():
    assert verifier({"roc_auc": 0.85, "f1": 0.55}, SEUILS) == []


def test_les_seuils_sont_dans_params_yaml():
    with open("params.yaml", encoding="utf-8") as f:
        seuils = yaml.safe_load(f)["seuils"]
    assert 0.5 < seuils["roc_auc_min"] <= 1
    assert 0 < seuils["f1_min"] <= 1
