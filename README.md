# relate

I2 — **Le faux mouvement spontané** : détecter la coordination cachée en ligne.

Un agent d'investigation qui modélise un réseau social en graphe dans
Relate (Neo4j) et révèle les campagnes d'amplification artificielles :
des centaines de comptes qui ont l'air indépendants, mais qui poussent
le même contenu, en même temps, de la même manière.

> En tableau, ce sont 300 comptes normaux ; en graphe, c'est une seule main.

## Comment on utilise Relate, et pourquoi

Relate est une base graphe **embarquée** : elle tourne comme une bibliothèque
dans l'application, sans serveur. Le graphe entier tient dans un seul
fichier persistant, `data/faux-mouvement.rl`, commité dans ce repo — les
juges l'ouvrent et enquêtent eux-mêmes, sans rien installer d'autre que
Python. On ne livre jamais en `:memory:` : les données disparaîtraient
à l'arrêt.

La coordination n'existe que dans les relations : cibles communes,
synchronisation, appareils partagés, communauté fermée. C'est exactement
ce qu'une base graphe est faite pour révéler — 5 requêtes Cypher, une
par signal, traversées de 2 à 4 sauts.

## Lancer en une commande

```bash
pip install -r requirements.txt
python ingest.py --corpus data/corpus --out data/faux-mouvement.rl --verify
```

`ingest.py` lit le corpus JSON (`data/corpus/`, un fichier par type
d'entité, graine fixe `20261212`) et crée le store. Le corpus complet
(673 comptes : 600 organiques + 45 cluster A + 28 cluster B) est gelé
le 9 déc. au soir ; le mini-corpus actuel (5 comptes) sert juste à
tester l'ingestion.

## Modèle de données

```
(:Account {id, handle, created_at})
(:Post {id, ts, text})
(:Link {url})
(:Hashtag {name})
(:Device {id})

(Account)-[:POSTED]->(Post)
(Account)-[:SHARED {ts}]->(Post)
(Account)-[:FOLLOWS]->(Account)
(Account)-[:USES_DEVICE]->(Device)
(Post)-[:CONTAINS]->(Link)
(Post)-[:USES]->(Hashtag)
```

La vérité terrain (`is_planted` / `cluster`) vit uniquement dans
`data/corpus/ground_truth.json`, jamais dans le graphe.

## Équipe

- Madix — générateur
- DMK — ingestion, repo, visualisation
- mamann — moteur de détection (5 requêtes Cypher)
- Bathily — agent enquêteur, benchmark, soumission

Relate by Neo4j Hackathon — clôture 11 déc. 18h PST / 12 déc. 02h Dakar.
