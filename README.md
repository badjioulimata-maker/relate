# relate

**Le faux mouvement spontané** : détecter la coordination cachée en ligne.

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

## Agent enquêteur (`agent/`)

L'agent ([agent/investigate.py](agent/investigate.py)) consomme `verdicts.json`, `signaux.jsonl` et `config/seuils.json` via un adaptateur unique ([agent/adapter.py](agent/adapter.py), contrat détaillé dans [agent/CONTRAT_ENTREES.md](agent/CONTRAT_ENTREES.md)) et interroge directement la base Relate en lecture seule via 4 outils Cypher bornés ([agent/tools.py](agent/tools.py)) :

1. `inspect_cluster_propagation` — sources `POSTED` vs amplificateurs `SHARED`, écarts en secondes, `Link` et `Hashtag`.
2. `inspect_follow_structure` — ratio et densité `FOLLOWS` internes vs externes.
3. `inspect_shared_devices` — pivot `USES_DEVICE` et détection de co-utilisateurs hors cluster.
4. `inspect_creation_timeline` — chronologie `created_at` et pic de créations sur 24 h.

Chaque preuve rendue dans `rapport.md` suit un format structuré en **3 volets** (chemin Relate pointable, mesure chiffrée + exemples exacts, justification par rapport aux seuils de `config/seuils.json`).

- **Mode déterministe (par défaut hors-ligne, zéro clé API)** : exécute les 4 outils Relate et génère un rapport 100 % reproductible.
- **Mode agent LLM (optionnel, zéro dépendance pip ajoutée)** : boucle de *tool-calling* bornée (max 6 appels par cluster) compatible OpenAI (`agent/llm_client.py`), avec repli automatique sur le mode déterministe en cas d'erreur :
  - **LFM local (Ollama / `llama-server`)** : `LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=lfm3 python -m agent.investigate ... --mode llm`
  - **Gemini** : `GEMINI_API_KEY=... python -m agent.investigate ... --mode llm`
  - **OpenAI / Groq** : `OPENAI_API_KEY=...` ou `GROQ_API_KEY=...`

## Benchmark (`agent/benchmark.py`)

Évalue de façon 100 % déterministe les verdicts multi-signaux (`score >= score_alerte`) face à un détecteur naïf mono-signal (`co_amplification` seule) contre `ground_truth.json` (jamais chargé dans Relate ni exposé à l'agent). Métriques : **taux de faux positifs sur les leurres innocents (Decoy FPR)** (repli sur le FPR global si aucun label `leurre`), Précision, Rappel, F1, TP/FP/FN.

## Démonstration rapide et tests

```bash
# Exécuter l'agent enquêteur et le benchmark sur le jeu d'exemple autonome (12 comptes)
./run.sh --example

# Lancer la suite de tests unitaires
python -m unittest discover -s tests -v
```

Relate by Neo4j Hackathon — clôture 11 déc. 18h PST / 12 déc. 02h Dakar.
