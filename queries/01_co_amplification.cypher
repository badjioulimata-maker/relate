// 1. Co-amplification — comptes liés par une cible commune.
// Retourne (compte, lien, co_partageurs). Seuil : >= 20 (config/seuils.json).
// Rôle mamann — testé le 8 déc. contre le mini-corpus (c0004/c0005 = 1).
//
// ATTENTION : la forme naïve
//   (a)-[:SHARED]->(:Post)-[:CONTAINS]->(l)<-[:CONTAINS]-(:Post)<-[:SHARED]-(b)
// ne marche PAS ici : quand les comptes partagent la MÊME publication-mère,
// les deux côtés emprunteraient la même relation CONTAINS, ce que Cypher
// interdit (une relation ne se traverse qu'une fois par motif). On groupe
// donc par lien d'abord, puis on éclate les partageurs.
MATCH (a:Account)-[:SHARED]->(:Post)-[:CONTAINS]->(l:Link)
WITH l, collect(DISTINCT a) AS sharers
UNWIND sharers AS a
RETURN a.id AS compte, a.handle AS handle, l.url AS lien,
       size(sharers) - 1 AS co_partageurs
ORDER BY co_partageurs DESC
