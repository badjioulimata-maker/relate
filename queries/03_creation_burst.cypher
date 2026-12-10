// ============================================================
// I2 - Role 3 (mamann / Oulimata) - Signal 3: creation_burst
// English renaming update - 10 Dec 2026 (logic unchanged)
// ============================================================
// Idea: a manufactured group is BORN on the same day: many
// accounts created almost at the same time. Real users
// arrive spread out over time.
//
// Notes:
// - Timestamps are compared as epochSeconds (plain numbers):
//   24 h = 86400 seconds. Duration functions return a
//   Duration in Relate and abs() on them crashes.
// - The threshold counts ACCOUNTS created in a 24 h window,
//   not pairs. No "they follow each other" condition: that
//   belongs to signal 5.
//
// Output: ONE row per flagged account.
//   account_id, handle, signal, value, window_accounts,
//   window_start, window_end
//   value = number of accounts created within 24 h around
//           this account's creation, ITSELF INCLUDED
//           (so 10 = itself + 9 others).
//   Threshold (thresholds.json: creation_burst = 10):
//   value >= 10.
//
// DECOY: accounts created the same day by chance, e.g. the
// day an app becomes popular. They were born together but
// share nothing and do not follow each other: one signal
// is never enough, the score decides.
// ============================================================

MATCH (a:Account), (b:Account)
WHERE abs(a.created_at.epochSeconds - b.created_at.epochSeconds) <= 86400
WITH a,
     count(DISTINCT b)      AS value,
     collect(DISTINCT b.id) AS window_accounts,
     min(b.created_at)      AS window_start,
     max(b.created_at)      AS window_end
WHERE value >= 10
RETURN
  a.id             AS account_id,
  a.handle         AS handle,
  'creation_burst' AS signal,
  value,
  window_accounts,
  window_start,
  window_end
ORDER BY value DESC, account_id;
