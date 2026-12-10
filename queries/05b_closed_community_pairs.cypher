// ============================================================
// DIAGNOSTIC (not a signal) - closed community, pairs version
// ============================================================
// The older pairs measure: two accounts that follow each
// other AND follow at least 2 accounts in common. Compare
// with the ratio version (05) if the ratio version returns
// almost nothing. Must NOT count in the score.
// ============================================================

MATCH (a:Account)-[:FOLLOWS]->(b:Account)-[:FOLLOWS]->(a),
      (a)-[:FOLLOWS]->(c:Account)<-[:FOLLOWS]-(b)
WHERE a.id < b.id
  AND c <> a
  AND c <> b
WITH a, b,
     count(DISTINCT c)      AS common_follows,
     collect(DISTINCT c.id) AS evidence_accounts
WHERE common_follows >= 2
RETURN
  a.id                                AS account_id,
  a.handle                            AS handle,
  'closed_community_pairs_DIAGNOSTIC' AS signal,
  b.id                                AS partner,
  b.handle                            AS partner_handle,
  common_follows,
  evidence_accounts
ORDER BY common_follows DESC;
