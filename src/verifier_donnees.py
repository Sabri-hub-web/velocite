"""Vérifie l'empreinte md5 des données brutes (équivalent de « md5sum -c »).

Écrit en Python (hashlib) pour fonctionner partout : Windows, Mac (pas de md5sum), Linux, CI.
Usage : python src/verifier_donnees.py      (code de sortie 1 si un fichier a changé)
"""
import hashlib
import sys

FICHIER_EMPREINTES = "data/raw/releves.csv.md5"


def md5(chemin):
    with open(chemin, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def verifier(fichier_empreintes=FICHIER_EMPREINTES):
    """Renvoie la liste des fichiers dont l'empreinte ne correspond plus."""
    problemes = []
    with open(fichier_empreintes, encoding="utf-8") as f:
        for ligne in f:
            if ligne.strip():
                attendue, chemin = ligne.split(maxsplit=1)
                if md5(chemin.strip()) != attendue:
                    problemes.append(chemin.strip())
    return problemes


if __name__ == "__main__":
    problemes = verifier()
    if problemes:
        print("Données MODIFIÉES (empreinte md5 différente) : " + ", ".join(problemes))
        sys.exit(1)
    print("Données OK : empreintes md5 conformes")
