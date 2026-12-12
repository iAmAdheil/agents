---
slug: replication-lag
title: Replication Lag — Practical Implications for Reads
topic: databases
bloom-level: some
created: 2026-09-14
updated: 2026-09-15
published: null
related: [replication, cap-theorem, sharding]
tags: [replication-lag, read-your-writes, monotonic-reads, consistent-prefix-reads, session-consistency, sticky-sessions, eventual-consistency, cosmos-db, interview-priority]
sources:
  - title: "Arpit Bhayani — Read-Your-Writes Consistency"
    url: "https://arpitbhayani.me/blogs/read-your-write-consistency/"
  - title: "Microsoft Learn — Consistency levels in Azure Cosmos DB"
    url: "https://learn.microsoft.com/en-us/azure/cosmos-db/consistency-levels"
---

## Answer

### Why this is its own topic

[[replication]] explained that asynchronous replication trades consistency for speed and availability. Replication lag is the size of that trade. But "the replica can be stale" is not one bug — it produces three distinct, nameable anomalies. Each shows up as a different, specific complaint from a user, and each needs a different fix. Naming them precisely is what turns "reads are sometimes weird" into an actual design decision.

### Anomaly 1 — Read-your-writes violation

A user writes, then rereads the same data, and does not see their own write.

Concrete cases: you post on a social feed, refresh, and get a 404. You fix a typo, refresh, and the typo is still there. You add an item to a cart, and it looks empty when you go to checkout. In every case, the write landed on the leader; the read got routed to a follower that has not caught up yet.

**Fixes:**
- **Synchronous replication** — no lag exists to expose, but you pay for it in write latency and availability, as covered in [[replication]].
- **Pin the user to the leader** for a short window after their write, so their own reads see their own writes. Costs leader capacity on write-heavy traffic.
- **Fragmented pinning** — pin only the specific read that just got written (e.g., "fetch this post") to the leader, and leave all other reads on followers. Cheaper than pinning the whole user.
- **Leader fallback** — read from a follower first; if the record is missing (404), retry against the leader before answering. Works well only when misses are rare.

### Anomaly 2 — Monotonic reads violation

One user issues two reads in sequence, and the second read shows an *older* state than the first — time appears to run backward for that one user.

Concrete case: you refresh a comment thread and see a new reply. You refresh again a second later, routed to a different, more-lagged follower, and the reply is gone. Nothing was deleted — you just talked to a replica that has not caught up to the one you talked to a moment ago.

**Fix:** route a given client's reads to the *same* replica for the life of their session (session affinity / sticky routing), or track a version number the client has already seen and refuse to answer from a replica that is behind that version. Azure Cosmos DB's **session consistency** implements exactly this: after every write, the client gets a session token; on the next read, the server only answers from a replica that has caught up to that token, retrying against other replicas if needed.

### Anomaly 3 — Consistent prefix violation

An observer sees a set of causally related writes out of order — an effect before its cause.

Classic example: user A asks "how far to the finish line?", user B answers "not far." A third person watching the conversation reads from a database where A's question and B's answer live on different partitions, replicating independently. If B's partition happens to replicate faster, the observer can see the answer appear before the question — a conversation that makes no sense.

**Fix:** ensure causally related writes are replicated as a unit, not independently. Two common approaches: keep causally connected data (a conversation, an order and its line items) on the same partition, so they replicate together in one stream; or, for systems that support it, group related writes into one transaction and only expose the whole transaction's effects at once, as Cosmos DB's **consistent prefix** level does for multi-document transactions.

### How real systems package these together

Notice these three fixes are not independent knobs most systems expose one at a time — they get bundled into named consistency levels. Cosmos DB's spectrum makes the pattern explicit:

| Level | Read-your-writes? | Monotonic reads? | Consistent prefix? | Cost |
|---|---|---|---|---|
| Strong | Yes | Yes | Yes | Highest write latency, lowest availability during a partition |
| Session | Yes (within a session) | Yes (within a session) | Yes | Comparable to eventual — the practical default for most apps |
| Consistent prefix | No | No | Yes | Cheap, orders writes correctly but no freshness guarantee |
| Eventual | No | No | No | Cheapest, fastest, weakest |

**Session consistency is the one to remember.** It is the sweet spot most production systems reach for: it fixes read-your-writes and monotonic reads — the two anomalies a single user actually notices — for close to the cost of eventual consistency, by scoping the guarantee to one client's session instead of paying for global strong consistency.

### Connection back to CAP and replication topology

This is what choosing AP over CP in [[cap-theorem]] actually costs a real user, spelled out as three specific, reproducible bugs rather than an abstract "less consistent." When you pick asynchronous [[replication]] for its availability and throughput, these three anomalies are not edge cases to hope you avoid — they are the guaranteed price, and the question is only which of them you bother to fix.

## Recall (self-check, no answers given)

1. A user edits their profile bio, then immediately views their own profile page and still sees the old bio. Name the anomaly, and give one fix that doesn't require synchronous replication for every write in the system.
2. A user pulls-to-refresh a feed twice in two seconds and the second refresh shows fewer items than the first. Which anomaly is this, and why does "just add more replicas" make it worse, not better, without an additional fix?
3. Cosmos DB's session consistency uses a token the client hands back on every read. What specific failure would you expect if a client lost that token between requests (e.g., a new device, or a cleared cache) — would it error, or silently downgrade to a weaker guarantee?
