"""Porte de qualité : refuse le modèle si ses métriques sont sous les seuils de params.yaml.

Usage : python src/verifier_qualite.py      (code de sortie 1 si un seuil n'est pas atteint)
"""
import json
import sys

import yaml


def verifier(metriques, seuils):
    """Renvoie la liste des problèmes (liste vide = modèle accepté)."""
    problemes = []
    for nom, minimum in [("roc_auc", seuils["roc_auc_min"]), ("f1", seuils["f1_min"])]:
        if metriques[nom] < minimum:
            problemes.append(f"{nom} = {metriques[nom]} < {minimum}")
    return problemes


if __name__ == "__main__":
    with open("metrics.json", encoding="utf-8") as f:
        metriques = json.load(f)
    with open("params.yaml", encoding="utf-8") as f:
        seuils = yaml.safe_load(f)["seuils"]
    problemes = verifier(metriques, seuils)
    if problemes:
        print("Qualité INSUFFISANTE, modèle refusé : " + " ; ".join(problemes))
        sys.exit(1)
    print(f"Qualité OK : roc_auc = {metriques['roc_auc']}, f1 = {metriques['f1']}")
