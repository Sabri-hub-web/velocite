# Journal des versions de VéloCité

Format : une section par version, la plus récente en haut.
Numérotation `MAJEUR.MINEUR.CORRECTIF` :
- MAJEUR : l'API change de façon incompatible (un champ renommé, supprimé…) ;
- MINEUR : nouveauté compatible (nouveau réglage du modèle, nouveau champ facultatif) ;
- CORRECTIF : correction sans changement visible pour les utilisateurs.

## 1.1.0 — arbres moins profonds

- Un seul réglage changé dans `params.yaml` : `train.max_depth` passe de **8 à 4**.
  Des arbres moins profonds apprennent moins « par cœur » les 1075 relevés d'entraînement
  (moins de sur-apprentissage) et classent mieux les heures à risque.
- Métriques sur le même jeu de test (même graine, même découpage) :

  | Métrique | 1.0.0 (profondeur 8) | 1.1.0 (profondeur 4) | Écart |
  |---|---|---|---|
  | ROC AUC | 0,8588 | **0,8628** | +0,0040 |
  | F1 | 0,5874 | **0,5882** | +0,0008 |
  | Accuracy | **0,7807** | 0,7658 | −0,0149 |

- Porte de qualité : acceptée (0,8628 ≥ 0,85 et 0,5882 ≥ 0,55). API inchangée.
- Image Docker `velocite:1.1.0`. Retour arrière : relancer `velocite:1.0.0`.

## 1.0.0 — première version livrée (prototype corrigé)

- Chaîne reproductible : graines lues dans `params.yaml`, versions épinglées, empreinte md5
  des données, `run.sh` ; deux exécutions donnent les mêmes métriques.
- Porte de qualité : ROC AUC ≥ 0,85 et F1 ≥ 0,55, sinon `run.sh` s'arrête.
- Modèle RandomForest (200 arbres, **profondeur 8**, graine 42) ;
  métriques sur le jeu de test (269 relevés) : **accuracy 0,7807 · F1 0,5874 · ROC AUC 0,8588**.
- API : `GET /health` (avec la version), `POST /predict` avec validation des entrées
  (erreur 422 au lieu de 500).
- Image Docker `velocite:1.0.0` (python:3.12-slim, utilisateur non-root).
