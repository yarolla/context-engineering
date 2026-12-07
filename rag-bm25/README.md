# Classer des pages avec BM25 — Python

Python 3.10+. Aucune dépendance externe.

## L'idée

Avant de répondre, un RAG choisit les quelques passages qu'il donnera au LLM : il lui faut un score pour classer les pages.
Nous cherchons dans huit pages fictives de documentation d'une équipe plateforme (`runbooks.json`) :
d'abord avec une recherche naïve, puis avec BM25, enfin avec une recherche hybride (BM25 et vectorielle, fusionnées par RRF).

Les consignes, les indices et les solutions sont dans la page de l'exercice, que le formateur vous communique.

## Lancer

Depuis ce dossier :

```sh
python3 recherche.py naive "redémarrer"
```

Les autres commandes (`idf`, `bm25`, `hybride`) demandent de compléter d'abord une fonction de `recherche.py`,
au fil de l'exercice : `idf()`, `poids()`, puis `rrf()`.

## Les fichiers

- **`recherche.py`** : le programme, avec trois fonctions à compléter.
- **`runbooks.json`** : les huit pages.
- **`classement_vectoriel.json`** : un classement vectoriel fourni tout fait, construit pour l'exercice, utilisé à la dernière étape.
