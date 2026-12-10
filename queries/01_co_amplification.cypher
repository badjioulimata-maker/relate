// 1. Co-amplification — accounts linked by a shared target.
// Returns (account, link, co_sharers). Threshold: >= 3 (config/thresholds.json).
// mamann's role — tested 8 Dec against the mini-corpus (c0004/c0005 = 1).
//
// NOTE: the naive form
//   (a)-[:SHARED]->(:Post)-[:CONTAINS]->(l)<-[:CONTAINS]-(:Post)<-[:SHARED]-(b)
// does NOT work here: when accounts share the SAME parent post, both sides
// would traverse the same CONTAINS relationship, which Cypher forbids
// (a relationship is traversed only once per pattern). So group by link
// first, then expand the sharers.
MATCH (a:Account)-[:SHARED]->(:Post)-[:CONTAINS]->(l:Link)
WITH l, collect(DISTINCT a) AS sharers
UNWIND sharers AS a
RETURN a.id AS account, a.handle AS handle, l.url AS link,
       size(sharers) - 1 AS co_sharers
ORDER BY co_sharers DESC
