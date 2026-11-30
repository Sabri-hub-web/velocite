"""Tests des données brutes : le « contrat » que data/raw/releves.csv doit respecter.

Si un test échoue, ce n'est pas le code qui est en cause, ce sont les données reçues.
"""
import pandas as pd
import pytest

from verifier_donnees import verifier

COLONNES = ["date_heure", "heure", "jour_semaine", "vacances_scolaires", "jour_ferie", "meteo",
            "temperature", "velos_dispo", "evenement_arena", "evenement_nom", "vide_dans_1h"]
JOURS = {"lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"}


@pytest.fixture(scope="module")
def releves():
    return pd.read_csv("data/raw/releves.csv")


def test_empreinte_md5_conforme():
    assert verifier() == []


def test_colonnes_attendues(releves):
    assert list(releves.columns) == COLONNES


def test_un_releve_par_heure(releves):
    assert len(releves) == 1344                     # 56 jours x 24 heures
    assert releves["date_heure"].is_unique


def test_aucune_valeur_manquante_hors_nom_evenement(releves):
    assert not releves.drop(columns=["evenement_nom"]).isna().any().any()


def test_modalites_connues(releves):
    assert set(releves["meteo"]) <= {"soleil", "nuageux", "pluie"}
    assert set(releves["jour_semaine"]) <= JOURS
    assert set(releves["evenement_arena"]) <= {"aucun", "concert", "spectacle"}


def test_valeurs_dans_les_plages(releves):
    assert releves["heure"].between(0, 23).all()
    assert releves["velos_dispo"].between(0, 35).all()
    assert releves["temperature"].between(-20, 45).all()
    for col in ["vacances_scolaires", "jour_ferie", "vide_dans_1h"]:
        assert set(releves[col]) <= {0, 1}


def test_evenements_seulement_le_soir(releves):
    soirees = releves[releves["evenement_arena"] != "aucun"]
    assert soirees["heure"].between(18, 23).all()


def test_taux_de_station_vide_plausible(releves):
    assert 0.05 <= releves["vide_dans_1h"].mean() <= 0.50
