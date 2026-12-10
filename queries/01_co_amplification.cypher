// ============================================================
// I2 - Role 3 (mamann / Oulimata) - Signal 1: co_amplification
// English renaming update - 10 Dec 2026
// ============================================================
// Idea: many accounts push the SAME LINK by sharing posts
// that contain it. One account sharing a link is normal;
// a crowd of accounts sharing the same link is a campaign.
//
// Team decision (10 Dec): the official measure is LINK
// CO-SHARERS, threshold 3 (config/thresholds.json:
// co_amplification = 3). Measured by the team on the frozen
// corpus: flags 93 accounts (45/45 cluster A, 23/28 cluster
// B, 25 fan decoys), precision 0.73, recall 0.93. The
// common-posts measure is kept as diagnostic 01b only.
//
// Output: ONE row per flagged account.
//   account_id, handle, signal, value, links, co_sharer_ids
//   value = largest number of co-sharers (distinct OTHER
//           accounts sharing the same link) over all links
//           this account shared.
//   Threshold: value >= 3.
//
// DECOY: fans. Innocent fans all share the same link, so
// they trigger this signal alone. That is expected: one
// signal never accuses anyone, the score decides.
// ============================================================

MATCH (a:Account)-[:SHARED]->(:Post)-[:CONTAINS]->(l:Link)
WITH l, collect(DISTINCT a) AS sharers
WITH l, sharers, size(sharers) - 1 AS co_sharers
WHERE co_sharers >= 3
UNWIND sharers AS a
WITH a,
     max(co_sharers) AS value,
     collect(DISTINCT l.url) AS links,
     collect(DISTINCT [s IN sharers WHERE s.id <> a.id | s.id])
       AS co_sharer_ids
RETURN
  a.id              AS account_id,
  a.handle          AS handle,
  'co_amplification' AS signal,
  value,
  links,
  co_sharer_ids
ORDER BY value DESC, account_id;
