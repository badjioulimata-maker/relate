// ============================================================
// DIAGNOSTIC (not a signal) - co-amplification by common posts
// ============================================================
// The other measure of the same idea: two accounts that
// SHARED the same posts, at least 3 times. Kept for
// comparison only since the team chose the link co-sharers
// measure as the official signal 1 (see 01). This file
// must NOT count in the score.
//
// Output: one row per flagged account.
//   account_id, handle, signal, value, partners, post_ids
//   value = largest number of common posts with one partner.
//   Threshold: value >= 3.
// ============================================================

MATCH (a:Account)-[:SHARED]->(p:Post)<-[:SHARED]-(b:Account)
WHERE a.id <> b.id
WITH a, b,
     count(DISTINCT p)      AS common_posts,
     collect(DISTINCT p.id) AS evidence_posts
WHERE common_posts >= 3
WITH a,
     max(common_posts)           AS value,
     collect(DISTINCT b.id)      AS partners,
     collect(DISTINCT evidence_posts) AS evidence_by_partner
RETURN
  a.id                              AS account_id,
  a.handle                          AS handle,
  'co_amplification_posts_DIAGNOSTIC' AS signal,
  value,
  partners,
  evidence_by_partner               AS post_ids
ORDER BY value DESC, account_id;
