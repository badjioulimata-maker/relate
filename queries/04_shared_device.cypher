// ============================================================
// I2 - Role 3 (mamann / Oulimata) - Signal 4: shared_device
// English renaming update - 10 Dec 2026
// Fix after first run on the 733-account corpus (10 Dec):
// aggregate to ONE row per account. The first version
// unwound accounts per device, so an account using several
// shared devices returned several rows (57 rows for fewer
// distinct accounts). signals.jsonl must hold exactly one
// object per account x signal.
// ============================================================
// Idea: one person = one phone, normally. If 3 or more
// accounts connect from THE SAME device, it is probably
// one hand behind several faces.
//
// Output: exactly ONE row per flagged account, even when
// the account uses several shared devices.
//   account_id, handle, signal, value, devices,
//   accounts_on_device
//   value = largest number of accounts found on any ONE
//           shared device this account uses.
//   devices = ids of those shared devices.
//   accounts_on_device = account ids found on those
//           devices (one list per device; the script
//           flattens it into the evidence).
//   Threshold (thresholds.json: shared_device = 3): a
//   device only counts when account_count >= 3, so
//   value >= 3. At 2 it could be a family or a lent phone:
//   we do not accuse for that.
//
// DECOY / limit: alone, this signal proves nothing either -
// an internet cafe or a family shares a device. The
// intersection with the other signals decides.
// ============================================================

MATCH (a:Account)-[:USES_DEVICE]->(d:Device)
WITH d,
     collect(DISTINCT a) AS accounts,
     count(DISTINCT a)   AS account_count
WHERE account_count >= 3
UNWIND accounts AS a
WITH a,
     max(account_count)                    AS value,
     collect(DISTINCT d.id)                AS devices,
     collect(DISTINCT [c IN accounts | c.id])
       AS accounts_on_device
RETURN
  a.id              AS account_id,
  a.handle          AS handle,
  'shared_device'   AS signal,
  value,
  devices,
  accounts_on_device
ORDER BY value DESC, account_id;
