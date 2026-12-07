"""Chercher dans les runbooks : recherche naïve, BM25, puis recherche hybride.

Usage :
    python3 recherche.py naive "redémarrer"
    python3 recherche.py idf "redémarrer le service payment-api"
    python3 recherche.py bm25 "redémarrer le service payment-api" [--k1 1.2] [--b 0.75] [--racines]
    python3 recherche.py hybride "comment redémarrer payment-api"
"""

import argparse
import json
import math
import re
from pathlib import Path

DOSSIER = Path(__file__).parent

MOTS_VIDES = {
    "a", "à", "au", "aux", "avec", "c", "ce", "cette", "comment", "d", "dans", "de", "des",
    "du", "elle", "en", "est", "et", "il", "j", "l", "la", "le", "les", "n", "ne", "nous",
    "on", "ou", "par", "pas", "plus", "pour", "puis", "qu", "que", "qui", "s", "sa", "se",
    "ses", "si", "son", "sur", "un", "une", "vous",
}

SUFFIXES = (
    "ements", "ement", "ations", "ation", "ages", "age",
    "ées", "ée", "és", "é", "ers", "er", "ez", "es", "e", "s",
)


# ---------------------------------------------------------------------------
# Fourni : lire les pages et les découper en mots
# ---------------------------------------------------------------------------

def charger(nom):
    return json.loads((DOSSIER / nom).read_text(encoding="utf-8"))


def texte_de(page):
    return page["titre"] + "\n" + page["texte"]


def raciner(mot):
    """Racinisation grossière : retire une terminaison courante du français."""
    if not mot.isalpha() or len(mot) <= 4:
        return mot
    for suffixe in SUFFIXES:
        if mot.endswith(suffixe) and len(mot) - len(suffixe) >= 3:
            return mot[: -len(suffixe)]
    return mot


def mots(texte, racines=False):
    """Minuscules, découpage en mots, mots vides retirés, racines si demandé."""
    liste = re.findall(r"[\w-]+", texte.lower())
    liste = [mot for mot in liste if mot not in MOTS_VIDES]
    if racines:
        liste = [raciner(mot) for mot in liste]
    return liste


# ---------------------------------------------------------------------------
# Fourni : la recherche naïve, comme grep ou Ctrl+F
# ---------------------------------------------------------------------------

def recherche_naive(pages, expression):
    return [page["id"] for page in pages if expression in texte_de(page)]


# ---------------------------------------------------------------------------
# À compléter
# ---------------------------------------------------------------------------

def idf(N, n):
    """Rareté d'un mot présent dans n pages sur N."""
    # Étape « Mesurer la rareté d'un mot »
    raise NotImplementedError("la fonction idf()")


def poids(tf, longueur, longueur_moyenne, k1, b):
    """Poids BM25 d'un mot présent tf fois dans une page de `longueur` mots."""
    # Étape « Noter les pages avec BM25 »
    raise NotImplementedError("la fonction poids()")


def rrf(classements, k=60):
    """Fusionne des classements (listes d'ids, du 1er au dernier).

    Renvoie une liste de (id, score), du meilleur score au moins bon.
    """
    # Étape « Fusionner avec la recherche vectorielle »
    raise NotImplementedError("la fonction rrf()")


# ---------------------------------------------------------------------------
# Fourni : l'index et le score BM25 d'une page
# ---------------------------------------------------------------------------

class Index:
    def __init__(self, pages, racines=False):
        self.racines = racines
        self.mots_par_page = {page["id"]: mots(texte_de(page), racines) for page in pages}
        self.N = len(pages)
        self.longueur_moyenne = sum(len(m) for m in self.mots_par_page.values()) / self.N

    def nb_pages_avec(self, mot):
        return sum(1 for liste in self.mots_par_page.values() if mot in liste)

    def points_par_mot(self, page_id, question, k1, b):
        """Points que chaque mot de la question rapporte à la page : idf × poids."""
        liste = self.mots_par_page[page_id]
        points = {}
        for mot in question:
            tf = liste.count(mot)
            if tf == 0:
                points[mot] = 0.0
            else:
                points[mot] = idf(self.N, self.nb_pages_avec(mot)) * poids(
                    tf, len(liste), self.longueur_moyenne, k1, b
                )
        return points

    def score_bm25(self, page_id, question, k1, b):
        """Score de la page : la somme des points de chaque mot de la question."""
        return sum(self.points_par_mot(page_id, question, k1, b).values())

    def classement_bm25(self, texte_question, k1=1.2, b=0.75):
        question = list(dict.fromkeys(mots(texte_question, self.racines)))
        scores = [(page_id, self.score_bm25(page_id, question, k1, b)) for page_id in self.mots_par_page]
        scores = [(page_id, score) for page_id, score in scores if score > 0]
        return sorted(scores, key=lambda paire: paire[1], reverse=True)


# ---------------------------------------------------------------------------
# Fourni : les commandes
# ---------------------------------------------------------------------------

def commande_naive(args):
    trouvees = recherche_naive(charger("runbooks.json"), args.texte)
    print(f"{len(trouvees)} page(s) contiennent exactement « {args.texte} » :")
    for page_id in trouvees:
        print(f"  {page_id}")


def commande_idf(args):
    index = Index(charger("runbooks.json"))
    print(f"Mots retenus : {mots(args.texte)}")
    for mot in dict.fromkeys(mots(args.texte)):
        n = index.nb_pages_avec(mot)
        valeur = f"{idf(index.N, n):.2f}" if n else "(absent du corpus)"
        print(f"  {mot:<14} dans {n} page(s) sur {index.N}   idf = {valeur}")


def commande_bm25(args):
    index = Index(charger("runbooks.json"), racines=args.racines)
    print(f"Mots retenus : {list(dict.fromkeys(mots(args.texte, args.racines)))}")
    print(f"k1 = {args.k1}, b = {args.b}, longueur moyenne = {index.longueur_moyenne:.0f} mots")
    question = list(dict.fromkeys(mots(args.texte, args.racines)))
    classement = index.classement_bm25(args.texte, args.k1, args.b)
    if not classement:
        print("Aucune page.")
    for rang, (page_id, score) in enumerate(classement, start=1):
        points = index.points_par_mot(page_id, question, args.k1, args.b)
        detail = " + ".join(f"{mot} {valeur:.2f}" for mot, valeur in points.items())
        longueur = len(index.mots_par_page[page_id])
        print(f"  {rang}. {page_id:<24} {score:5.2f} = {detail}   ({longueur} mots)")


def commande_hybride(args):
    vectoriel = charger("classement_vectoriel.json")
    if vectoriel["question"] != args.texte:
        raise SystemExit(f"Le classement vectoriel fourni porte sur « {vectoriel['question']} ».")
    bm25 = [page_id for page_id, _ in Index(charger("runbooks.json")).classement_bm25(args.texte)]
    print("Vectoriel :")
    for rang, page_id in enumerate(vectoriel["classement"], start=1):
        print(f"  {rang}. {page_id}")
    print("BM25 :")
    for rang, page_id in enumerate(bm25, start=1):
        print(f"  {rang}. {page_id}")
    print("Fusion RRF :")
    for rang, (page_id, score) in enumerate(rrf([vectoriel["classement"], bm25]), start=1):
        print(f"  {rang}. {page_id:<24} {score:.4f}")


def main():
    parseur = argparse.ArgumentParser(description="Chercher dans les runbooks.")
    sous = parseur.add_subparsers(dest="commande", required=True)
    for nom in ("naive", "idf", "bm25", "hybride"):
        sous_parseur = sous.add_parser(nom)
        sous_parseur.add_argument("texte")
        if nom == "bm25":
            sous_parseur.add_argument("--k1", type=float, default=1.2)
            sous_parseur.add_argument("--b", type=float, default=0.75)
            sous_parseur.add_argument("--racines", action="store_true")
    args = parseur.parse_args()
    commandes = {
        "naive": commande_naive,
        "idf": commande_idf,
        "bm25": commande_bm25,
        "hybride": commande_hybride,
    }
    try:
        commandes[args.commande](args)
    except NotImplementedError as erreur:
        raise SystemExit(f"À compléter : {erreur}")


if __name__ == "__main__":
    main()
