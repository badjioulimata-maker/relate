# Rapport d'investigation — Coordination cachée (Relate)

## Synthèse exécutive

- **Mode d'exécution** : `deterministic`
- **Base Relate** : `data/exemple/exemple.rl` (connectée en lecture seule)
- **Comptes évalués** : 12
- **Comptes déclarés coordonnés** : 4
- **Clusters détectés** : 1

### Seuils actifs (`config/seuils.json`)

| Paramètre | Seuil |
| --- | ---: |
| `score_alerte` | 3 |
| `co_amplification` | 20 |
| `synchronisation_fenetres_24h` | 3 |
| `appareil_partage` | 3 |
| `rafale_creation` | 10 |
| `communaute_fermee` | 0.8 |

## Dossiers par cluster

### Cluster `A` — 4 comptes

| Compte | Handle | Rôle observé | Score | Signaux déclenchés |
| --- | --- | --- | ---: | --- |
| `c0001` | @coord_alpha | `source` | 5 | co_amplification, synchronisation_fenetres_24h, appareil_partage, rafale_creation, communaute_fermee |
| `c0002` | @coord_beta | `source` | 5 | co_amplification, synchronisation_fenetres_24h, appareil_partage, rafale_creation, communaute_fermee |
| `c0003` | @coord_gamma | `amplifier` | 5 | co_amplification, synchronisation_fenetres_24h, appareil_partage, rafale_creation, communaute_fermee |
| `c0004` | @coord_delta | `amplifier` | 5 | co_amplification, synchronisation_fenetres_24h, appareil_partage, rafale_creation, communaute_fermee |

#### Preuves structurées (3 volets)

- **Signal** : `co_amplification` *(source : relate)*
  - **Volet 1 (Chemin Relate)** : `(:Account {id: "c0001"})-[:POSTED]->(:Post {id: "p0001"})<-[:SHARED {ts: "2026-12-08T10:01:25"}]-(:Account {id: "c0002"}) ; (:Post {id: "p0001"})-[:CONTAINS]->(:Link {url: "https://example.com/campagne-x"})`
  - **Volet 2 (Mesure & faits)** : 2 post(s) amplifié(s) par le cluster ; sur `p0001` (lien `https://example.com/campagne-x`, hashtag `#urgence`), 4 comptes du cluster partagent en 95 s (écart médian : 30.0 s). Exemples : `c0001` (2026-12-08T10:01:00), `c0004` (2026-12-08T10:02:35).
  - **Volet 3 (Justification)** : Mesure Relate comparée aux seuils `co_amplification`=20 et `synchronisation_fenetres_24h`=3 (config/seuils.json) ; converge avec appareil_partage, communaute_fermee, rafale_creation, synchronisation_fenetres_24h (score >= score_alerte=3).
- **Signal** : `communaute_fermee` *(source : relate)*
  - **Volet 1 (Chemin Relate)** : `(:Account {id: "c0001"})-[:FOLLOWS]->(:Account {id: "c0002"})`
  - **Volet 2 (Mesure & faits)** : 12 liens `FOLLOWS` internes / 12 sortants (ratio interne : 100.00%, densité interne : 100.00%, liens externes : 0). Exemples : `c0001` -> `c0002`, `c0001` -> `c0003`.
  - **Volet 3 (Justification)** : Dépasse le seuil `communaute_fermee`=0.8 lu dans config/seuils.json ; converge avec appareil_partage, co_amplification, rafale_creation, synchronisation_fenetres_24h (score >= score_alerte=3).
- **Signal** : `appareil_partage` *(source : relate)*
  - **Volet 1 (Chemin Relate)** : `(:Account {id: "c0001"})-[:USES_DEVICE]->(:Device {id: "dev-0001"})<-[:USES_DEVICE]-(:Account {id: "c0002"})`
  - **Volet 2 (Mesure & faits)** : 4 comptes du cluster partagent `dev-0001` (co-utilisateurs hors cluster : 0). Exemples : `c0001` (@coord_alpha), `c0002` (@coord_beta).
  - **Volet 3 (Justification)** : Dépasse le seuil `appareil_partage`=3 lu dans config/seuils.json ; converge avec co_amplification, communaute_fermee, rafale_creation, synchronisation_fenetres_24h (score >= score_alerte=3).
- **Signal** : `rafale_creation` *(source : relate)*
  - **Volet 1 (Chemin Relate)** : `(:Account {id: "c0001", created_at: "2026-12-06T02:00:00"}) .. (:Account {id: "c0004", created_at: "2026-12-06T02:45:00"})`
  - **Volet 2 (Mesure & faits)** : 4/4 comptes du cluster créés dans une fenêtre de 24 h (étendue totale : 2700 s, soit 45.0 min, du 2026-12-06T02:00:00 au 2026-12-06T02:45:00). Exemples : `c0001` (@coord_alpha), `c0004` (@coord_delta).
  - **Volet 3 (Justification)** : Pic de 4 créations en 24 h (seuil global `rafale_creation`=10) lu dans config/seuils.json ; converge avec appareil_partage, co_amplification, communaute_fermee, synchronisation_fenetres_24h (score >= score_alerte=3).

#### Détail des preuves par compte

- `c0001` (@coord_alpha) — score `5` : `co_amplification=6` (url=https://example.com/campagne-x); `synchronisation_fenetres_24h=2`; `appareil_partage=4` (device=dev-0001); `rafale_creation=4` (created_at=2026-12-06T02:00:00, span=2700s); `communaute_fermee=1.0` (follows=3/3)
- `c0002` (@coord_beta) — score `5` : `co_amplification=6` (url=https://example.com/campagne-x); `synchronisation_fenetres_24h=2`; `appareil_partage=4` (device=dev-0001); `rafale_creation=4` (created_at=2026-12-06T02:12:00, span=2700s); `communaute_fermee=1.0` (follows=3/3)
- `c0003` (@coord_gamma) — score `5` : `co_amplification=6` (url=https://example.com/campagne-x); `synchronisation_fenetres_24h=2`; `appareil_partage=4` (device=dev-0001); `rafale_creation=4` (created_at=2026-12-06T02:27:00, span=2700s); `communaute_fermee=1.0` (follows=3/3)
- `c0004` (@coord_delta) — score `5` : `co_amplification=6` (url=https://example.com/campagne-x); `synchronisation_fenetres_24h=2`; `appareil_partage=4` (device=dev-0001); `rafale_creation=4` (created_at=2026-12-06T02:45:00, span=2700s); `communaute_fermee=1.0` (follows=3/3)
