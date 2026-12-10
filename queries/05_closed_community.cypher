// ============================================================
// I2 - Role 3 (mamann / Oulimata) - Signal 5: closed_community
// English renaming update - 10 Dec 2026 (logic unchanged)
// ============================================================
// Idea: a coordinated group follows EACH OTHER, in a closed
// circle, and talks almost only to itself. Normal accounts
// follow varied people all over the network.
//
// The threshold is a RATIO, not a count of common follows:
// for each account, the share of its follows that are
// reciprocal (the other account follows back). An account
// living in a closed circle has almost all its follows
// returned.
//
// Output: ONE row per flagged account.
//   account_id, handle, signal, value, total_follows,
//   mutual_follows, mutual_partners
//   value = mutual_follows / total_follows (between 0 and 1).
//   Threshold (thresholds.json: closed_community = 0.3):
//   value >= 0.3 AND total_follows >= 3.
//   The ">= 3 follows" rule avoids accusing an account that
//   follows a single person (1 mutual out of 1 = ratio 1,
//   but that is just a pair of friends).
//
// If this version returns almost nothing on the real corpus
// while the pairs version (file 05b, diagnostic) returns
// rows, the groups may not follow each other back: decide
// with both measures in hand.
// ============================================================

MATCH (a:Account)
OPTIONAL MATCH (a)-[:FOLLOWS]->(b:Account)
WITH a, count(DISTINCT b) AS total_follows
OPTIONAL MATCH (a)-[:FOLLOWS]->(m:Account)-[:FOLLOWS]->(a)
WITH a, total_follows,
     count(DISTINCT m) AS mutual_follows,
     collect(DISTINCT m.id) AS mutual_partners
WITH a, total_follows, mutual_follows, mutual_partners,
     CASE WHEN total_follows = 0 THEN 0.0
          ELSE toFloat(mutual_follows) / total_follows END AS value
WHERE total_follows >= 3 AND value >= 0.3
RETURN
  a.id               AS account_id,
  a.handle           AS handle,
  'closed_community' AS signal,
  value,
  total_follows,
  mutual_follows,
  mutual_partners
ORDER BY value DESC, account_id;
