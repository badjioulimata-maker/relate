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

## Investigative Agent (`agent/`)

The agent ([agent/investigate.py](agent/investigate.py)) reads `verdicts.json`, `signaux.jsonl`, and `config/seuils.json` through a single adapter layer ([agent/adapter.py](agent/adapter.py), see [agent/CONTRAT_ENTREES.md](agent/CONTRAT_ENTREES.md)) and queries the Relate store in read-only mode via 4 bounded Cypher tools ([agent/tools.py](agent/tools.py)):

1. `inspect_cluster_propagation` — `POSTED` sources vs `SHARED` amplifiers, timing deltas in seconds, `Link` and `Hashtag` targets.
2. `inspect_follow_structure` — internal vs external `FOLLOWS` ratio and density.
3. `inspect_shared_devices` — `USES_DEVICE` pivot and detection of co-users outside the cluster.
4. `inspect_creation_timeline` — `created_at` timeline and peak 24-hour creation burst.

Every proof rendered in `rapport.md` follows a **3-part format** (pointable Relate graph path, quantified metrics + exact examples, normative justification against `config/seuils.json`).

- **Deterministic mode (default offline, zero API key)**: runs all 4 Relate tools and generates a 100% reproducible report.
- **LLM Agent mode (optional, zero extra pip dependencies)**: bounded OpenAI-compatible tool-calling loop (max 6 tool calls per cluster, `agent/llm_client.py`) with automatic fallback to deterministic mode on any API error:
  - **Local LFM (Ollama / `llama-server`)**: `LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=lfm3 python -m agent.investigate ... --mode llm`
  - **Gemini**: `GEMINI_API_KEY=... python -m agent.investigate ... --mode llm`
  - **OpenAI / Groq**: `OPENAI_API_KEY=...` or `GROQ_API_KEY=...`

## Benchmark (`agent/benchmark.py`)

Deterministically evaluates multi-signal verdicts (`score >= score_alerte`) against a naive single-signal baseline (`co_amplification` only) on `ground_truth.json` (never loaded into Relate or exposed to the agent). Metrics: **Innocent Decoys Falsely Flagged (Decoy FPR)** (with explicit fallback to global FPR when no decoy labels are present), Precision, Recall, F1, TP/FP/FN.

## Quick Demo and Tests

```bash
# Run the investigative agent and benchmark on the standalone 12-account example dataset
./run.sh --example

# Run the unit test suite
python -m unittest discover -s tests -v
```

Relate by Neo4j Hackathon — clôture 11 déc. 18h PST / 12 déc. 02h Dakar.
