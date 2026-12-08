# VéloCité : la station de l'Accor Arena sera-t-elle vide dans l'heure ?

[![CI](https://github.com/Sabri-hub-web/velocite/actions/workflows/ci.yml/badge.svg)](https://github.com/Sabri-hub-web/velocite/actions/workflows/ci.yml)

TP maison MLOps (aivancity PGE3, 2026-2027), en binôme : **Sabri Serradj** et **Antonin Amouyal**.
Version actuelle : voir le fichier [`VERSION`](VERSION) et le [`CHANGELOG.md`](CHANGELOG.md).

## Le cas

VéloCité est une équipe **fictive** d'exploitation de vélos en libre-service. Elle s'occupe de la
station de **Paris-Bercy, devant l'Accor Arena** (12e). À la sortie d'un concert, des centaines de
spectateurs cherchent un vélo en même temps ; le week-end, Bercy Village et le parc de Bercy
attirent du monde. L'équipe veut prévoir **si la station sera vide dans l'heure** pour y envoyer à
l'avance un camion de vélos.

Nous avons reçu le prototype d'un data scientist, qui « marchait sur son PC », et nous en avons
fait un service **versionné, reproductible, testé, vérifié par une CI, conteneurisé et livré en
deux versions**.

## Les données (`data/raw/`)

`releves.csv` : un relevé par heure, du 1er octobre au 25 novembre 2026 (1344 lignes).
Réel : dates, vacances de la Toussaint, jours fériés, programmation de l'Accor Arena, météo
(Open-Meteo, CC BY 4.0). Simulé : le nombre de vélos et la cible. L'empreinte md5 des fichiers
bruts est dans `data/raw/releves.csv.md5` et vérifiée à chaque `./run.sh`.

| Colonne | Signification |
|---|---|
| `heure` | 0 à 23 |
| `jour_semaine` | `lundi` … `dimanche` |
| `vacances_scolaires`, `jour_ferie` | 0 ou 1 |
| `meteo` | `soleil`, `nuageux` ou `pluie` |
| `temperature` | °C |
| `velos_dispo` | vélos présents (0 à 35) |
| `evenement_arena` | `aucun`, `concert` ou `spectacle` |
| `vide_dans_1h` | **cible** : 1 si la station a été vide dans l'heure suivante |

## Structure

```
data/raw/                  données brutes + empreinte md5
params.yaml                TOUS les réglages : graines, modèle, seuils de qualité
run.sh                     chaîne complète : md5 -> prepare -> train -> evaluate -> porte de qualité
src/verifier_donnees.py    contrôle md5 (hashlib : marche sous Windows, Mac, Linux, CI)
src/prepare.py             encodage + découpage -> data/processed/
src/train.py               entraînement -> models/model.pkl
src/evaluate.py            évaluation -> metrics.json
src/verifier_qualite.py    porte de qualité (code de sortie 1 sous les seuils)
src/predict.py             encodage commun + prédiction sur un CSV
app/main.py                API FastAPI (/health, /predict) avec validation des entrées
tests/                     pytest : données, porte de qualité, modèle, API
Dockerfile, compose.yaml   image et service (healthcheck)
.github/workflows/         ci.yml (CI) et publier-image.yml (bonus GHCR)
VERSION, CHANGELOG.md      version livrée et historique
```

## Tout relancer depuis un poste neuf

Prérequis : Git, Python 3.12, Docker (ou GitHub Codespaces : bouton *Code › Codespaces*,
l'environnement est déjà configuré par `.devcontainer/`). Sous Windows, utiliser **Git Bash**.

```bash
git clone https://github.com/Sabri-hub-web/velocite.git velocite
cd velocite
python -m venv .venv
source .venv/bin/activate          # Windows (Git Bash) : source .venv/Scripts/activate
pip install -r requirements.txt

./run.sh                           # chaîne complète + porte de qualité
pytest -v                          # 33 tests
git status                         # propre : metrics.json n'a pas changé

# Le service dans Docker
VERSION=$(cat VERSION) docker compose up -d --build
docker compose ps                  # STATUS : healthy
curl http://127.0.0.1:8000/health
docker compose down
```

## Reproductibilité : les métriques ne changent plus

Avant correction, deux lancements du kit donnaient des résultats différents :

| Lancement (kit d'origine) | accuracy | F1 | ROC AUC |
|---|---|---|---|
| 1 | 0,8401 | 0,656 | 0,9222 |
| 2 | 0,8216 | 0,600 | 0,8835 |

Après correction, `./run.sh` lancé deux fois de suite (v1.1.0) :

```
== 4/5 Évaluation
{'accuracy': 0.7658, 'f1': 0.5882, 'roc_auc': 0.8628}
== 5/5 Porte de qualité
Qualité OK : roc_auc = 0.8628, f1 = 0.5882
== Chaîne terminée sans erreur
```

Identique aux deux exécutions, et `git status` reste propre : la CI le vérifie aussi
(`git diff --exit-code` après `run.sh`).

## Seuils de qualité (dans `params.yaml`)

| Seuil | Valeur | Justification |
|---|---|---|
| `roc_auc_min` | **0,85** | La règle naïve « peu de vélos ⇒ station vide » (score = −`velos_dispo`) obtient déjà une AUC de **0,851** sur le jeu de test. Un modèle qui fait moins bien que cette règle ne sert à rien : on le refuse. |
| `f1_min` | **0,55** | Seulement 20 % des heures sont « vides » : l'accuracy est trompeuse. Prédire « vide » à chaque fois donne F1 = **0,33** ; la meilleure règle simple sur les vélos atteint 0,59. On exige 0,55 : un camion envoyé pour rien coûte, une station vide non prévue fait perdre des clients. |

`run.sh` s'arrête (code de sortie 1) si un seuil n'est pas atteint. Exemple avec des arbres sans
limite de profondeur (`max_depth: null`) :

```
Qualité INSUFFISANTE, modèle refusé : roc_auc = 0.8482 < 0.85
```

## Intégration continue

`.github/workflows/ci.yml` tourne à chaque push et à chaque pull request : lint (ruff), `./run.sh`,
`pytest`, vérification que le dépôt reste propre, construction de l'image Docker, `/health` dans
le conteneur et vérification de l'utilisateur non-root. Badge en haut de ce README ; historique
des exécutions dans l'onglet [*Actions*](https://github.com/Sabri-hub-web/velocite/actions/workflows/ci.yml).

## Docker et API

Sorties réelles, obtenues sur une machine Linux de GitHub Actions
([exécution 47948866569](https://github.com/Sabri-hub-web/velocite/actions/runs/47948866569)).

```bash
$ VERSION=$(cat VERSION) docker compose up -d --build
$ docker compose ps
NAME             IMAGE            COMMAND                  SERVICE   CREATED         STATUS                   PORTS
velocite-api-1   velocite:1.1.0   "uvicorn app.main:ap…"   api       7 seconds ago   Up 6 seconds (healthy)   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
$ docker compose exec api whoami
velocite
```

Une sortie de concert (mardi 22 h, pluie, 3 vélos) :

```bash
$ curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"pluie","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
{"risque":0.749,"vide_dans_1h":true,"version":"1.1.0"}
```

`"meteo": "neige"` est refusé avec une **erreur 422** (et non plus 500) :

```bash
$ curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"heure":22,"jour_semaine":"mardi","vacances_scolaires":0,"jour_ferie":0,"meteo":"neige","temperature":9.5,"velos_dispo":3,"evenement_arena":"concert"}'
422
```

Corps de la réponse : `Input should be 'soleil', 'nuageux' or 'pluie'`. Même chose pour
`"heure": 25`, `velos_dispo` négatif ou supérieur à 35, un champ inconnu ou manquant.

## Deux versions : 1.0.0 puis 1.1.0

| Métrique | 1.0.0 (`max_depth: 8`) | 1.1.0 (`max_depth: 4`) |
|---|---|---|
| ROC AUC | 0,8588 | **0,8628** |
| F1 | 0,5874 | **0,5882** |
| Accuracy | **0,7807** | 0,7658 |

**La v1.1.0 est-elle meilleure ?** Oui, légèrement : elle classe mieux les heures à risque
(AUC +0,004) et rate un peu moins de stations vides (F1 +0,001) ; l'accuracy baisse, mais elle est
peu pertinente avec 20 % d'heures « vides ».
**La garderiez-vous en service ?** Oui : elle passe la porte de qualité, elle est plus simple
(arbres de profondeur 4, moins de sur-apprentissage) et l'API ne change pas ; l'écart reste faible,
donc on surveillerait ses résultats réels, avec `velocite:1.0.0` prête pour un retour arrière.

Passage de l'une à l'autre :

```bash
$ docker run -d --name velo -p 8000:8000 velocite:1.1.0 && sleep 3
$ curl http://127.0.0.1:8000/health
{"status":"ok","version":"1.1.0"}
$ docker rm -f velo                                     # retour arrière
$ docker run -d --name velo -p 8000:8000 velocite:1.0.0 && sleep 3
$ curl http://127.0.0.1:8000/health
{"status":"ok","version":"1.0.0"}
```

## Défauts trouvés

| # | Défaut | Cause | Correction |
|---|---|---|---|
| 1 | Deux lancements donnent des métriques différentes (AUC 0,92 puis 0,88) | `train_test_split` sans `random_state` : le découpage train/test change à chaque fois (la `seed` de `params.yaml` n'était pas lue) | `random_state=params["seed"]` dans `src/prepare.py` |
| 2 | Même avec le même découpage, le modèle change | `RandomForestClassifier` sans `random_state` : les arbres sont tirés au hasard | `random_state=params["seed"]` dans `src/train.py` |
| 3 | Le projet ne s'installera pas pareil dans six mois | `requirements.txt` sans versions : pip prend les dernières | Versions épinglées (`==`), `.python-version` = 3.12 |
| 4 | Rien ne détecte des données modifiées | Pas d'empreinte des données | `data/raw/releves.csv.md5` + `src/verifier_donnees.py` (hashlib), lancé par `run.sh` |
| 5 | `"meteo": "neige"` → erreur **500** | `meteo: str` accepte tout, puis `METEO["neige"]` lève `KeyError` | `Literal["soleil","nuageux","pluie"]` → **422** |
| 6 | `"heure": 25`, vélos négatifs, champ inconnu → **200** avec une prédiction absurde | Aucune contrainte sur les champs | `Field(ge=0, le=23)`, `velos_dispo` 0–35, `Literal[0, 1]`, `extra="forbid"` → 422 |
| 7 | On pouvait livrer un modèle moins bon sans s'en rendre compte | Ni seuil ni contrôle des métriques ; pas de tests ; `test_api.py` vide | Seuils dans `params.yaml`, `src/verifier_qualite.py` dans `run.sh`, 33 tests pytest, CI |
| 8 | Impossible de savoir quelle version tourne | `/health` renvoyait seulement `{"status": "ok"}` | Fichier `VERSION`, renvoyé par `/health` et `/predict` |
| 9 | L'API plante si on la lance hors de la racine du projet | Chemin relatif `models/model.pkl`, `sys.path.append("src")` | Chemins calculés depuis `__file__` (`app/main.py`) |
| 10 | Encodage météo/jour/événement écrit deux fois (`prepare.py` et `predict.py`) | Copier-coller : une modification d'un côté casserait l'API | `prepare.py` importe les tables de `predict.py` |
| 11 | Pas de Git, pas de `.gitignore`, pas de `run.sh` | Prototype « sur un PC » | Dépôt Git/GitHub, `.gitignore`, `.gitattributes` (fins de ligne LF, sinon md5 et `run.sh` cassent) |

## Bonus

- **ruff + pre-commit** : ruff vérifie le style et détecte les erreurs (import inutile, variable
  non définie) ; `pre-commit install` le lance à chaque `git commit`, et la CI a une étape « Lint ».
- **Dependabot** : `.github/dependabot.yml` vérifie chaque semaine `requirements.txt` et les actions
  GitHub, et ouvre une pull request quand une mise à jour (souvent de sécurité) sort.
- **Image non-root** : `USER velocite` dans le `Dockerfile` ; si l'API est compromise, l'attaquant
  n'est pas root dans le conteneur. Preuve : `docker compose exec api whoami` → `velocite`
  (aussi vérifié par la CI).
- **Publication sur GHCR** : `.github/workflows/publier-image.yml` construit l'image à chaque
  étiquette `v*` et la publie dans `ghcr.io/sabri-hub-web/velocite` (onglet *Packages*), avec le
  jeton automatique `GITHUB_TOKEN`.
