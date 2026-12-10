// ============================================================
// I2 - Role 3 (mamann / Oulimata) - Signal 2: sync_windows_24h
// English renaming update - 10 Dec 2026 (logic unchanged)
// ============================================================
// Idea: an account shares THE SAME post ALMOST AT THE SAME
// MOMENT as another account, several times. A normal human
// does not share in the same minute as someone else, again
// and again.
//
// Notes:
// - The signal name must be exactly 'sync_windows_24h', as
//   in config/thresholds.json and the agent code, or the
//   agent ignores the signal.
// - Timestamps are compared as epochSeconds (plain numbers):
//   duration functions return a Duration in Relate and
//   abs() on them crashes.
//
// Output: ONE row per flagged account.
//   account_id, handle, signal, value, post_ids, partners
//   value = number of distinct posts shared within
//           3 minutes of another account.
//   Threshold (thresholds.json: sync_windows_24h = 3):
//   value >= 3.
//
// DECOY: the event. When a big event happens, everyone
// reacts at the same time - but once, not 3 times on the
// same posts.
// ============================================================

MATCH (a:Account)-[s1:SHARED]->(p:Post)<-[s2:SHARED]-(b:Account)
WHERE a.id <> b.id
  AND abs(s1.ts.epochSeconds - s2.ts.epochSeconds) <= 180
WITH a,
     count(DISTINCT p)      AS value,
     collect(DISTINCT p.id) AS post_ids,
     collect(DISTINCT b.id) AS partners
WHERE value >= 3
RETURN
  a.id                AS account_id,
  a.handle            AS handle,
  'sync_windows_24h'  AS signal,
  value,
  post_ids,
  partners
ORDER BY value DESC, account_id;
