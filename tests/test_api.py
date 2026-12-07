"""Tests de l'API : santé, prédiction, refus des entrées invalides (erreur 422, jamais 500).

À lancer après ./run.sh : l'API charge models/model.pkl à son démarrage.
Lancer : pytest tests/test_api.py -v   (depuis la racine du projet)
"""
import pytest

# Un relevé valide : sortie de concert, mardi soir de pluie, 3 vélos restants.
RELEVE = {"heure": 22, "jour_semaine": "mardi", "vacances_scolaires": 0, "jour_ferie": 0,
          "meteo": "pluie", "temperature": 9.5, "velos_dispo": 3,
          "evenement_arena": "concert"}


@pytest.fixture(scope="module")
def api():
    """Un faux client HTTP qui appelle l'API sans lancer uvicorn."""
    from fastapi.testclient import TestClient

    try:
        from app.main import app
    except FileNotFoundError:
        pytest.fail("models/model.pkl absent : lancez d'abord ./run.sh")
    return TestClient(app, raise_server_exceptions=False)


def test_health(api):
    reponse = api.get("/health")
    assert reponse.status_code == 200
    assert reponse.json()["status"] == "ok"


def test_health_donne_la_version(api):
    with open("VERSION", encoding="utf-8") as f:
        version = f.read().strip()
    assert api.get("/health").json()["version"] == version


def test_predict(api):
    reponse = api.post("/predict", json=RELEVE)
    assert reponse.status_code == 200
    corps = reponse.json()
    assert 0 <= corps["risque"] <= 1
    assert isinstance(corps["vide_dans_1h"], bool)


def test_sortie_de_concert_annoncee_vide(api):
    assert api.post("/predict", json=RELEVE).json()["vide_dans_1h"] is True


def test_refuse_une_meteo_inconnue(api):
    reponse = api.post("/predict", json=RELEVE | {"meteo": "neige"})
    assert reponse.status_code == 422


@pytest.mark.parametrize("champ, valeur", [
    ("heure", 25),                     # l'heure va de 0 à 23
    ("heure", -1),
    ("velos_dispo", -3),               # impossible
    ("velos_dispo", 50),               # la station n'a que 35 bornes
    ("jour_semaine", "funday"),
    ("evenement_arena", "match"),
    ("vacances_scolaires", 2),         # 0 ou 1
    ("temperature", "chaud"),          # mauvais type
])
def test_refuse_une_valeur_invalide(api, champ, valeur):
    reponse = api.post("/predict", json=RELEVE | {champ: valeur})
    assert reponse.status_code == 422


def test_refuse_un_champ_inconnu(api):
    reponse = api.post("/predict", json=RELEVE | {"vent": 30})
    assert reponse.status_code == 422


def test_refuse_un_champ_manquant(api):
    incomplet = {k: v for k, v in RELEVE.items() if k != "meteo"}
    assert api.post("/predict", json=incomplet).status_code == 422
