---
slug: cap-theorem
title: CAP Theorem — The CP vs AP Choice During a Network Partition
topic: databases
bloom-level: some
created: 2026-09-07
updated: 2026-09-16
published: 2026-09-07
related: [isolation-levels, replication, replication-lag, sharding, consensus-algorithms]
tags: [cap-theorem, distributed-systems, consistency, availability, partition-tolerance, network-partition, cp-vs-ap, eric-brewer, gilbert-lynch, replication, interview-priority]
sources:
  - title: "Wikipedia — CAP theorem"
    url: "https://en.wikipedia.org/wiki/CAP_theorem"
  - title: "Eric Brewer — CAP Twelve Years Later: How the 'Rules' Have Changed (IEEE Computer / InfoQ republication)"
    url: "https://www.infoq.com/articles/cap-twelve-years-later-how-the-rules-have-changed/"
---

## Answer

CAP theorem only matters once data is replicated across two or more nodes. A single-node database has nothing to say about it — there is only one copy, so there is nothing to disagree with.

Three properties are in play:

- **Consistency** — every read gets the most recent write, or an error. This is **not** the same "C" as ACID's Consistency; CAP's C is about all clients seeing the same data at the same time.
- **Availability** — every request gets a response, success or failure, never a hang.
- **Partition tolerance** — the system keeps working despite dropped or delayed messages between nodes.

### The claim, stated correctly

The theorem is commonly misstated as "pick any 2 of 3, always." That is wrong. Partition tolerance is not really optional — real networks partition eventually, so a system that claims to give it up is only pretending. The actual forced choice is **CP vs AP, and only during a partition.**

> "the '2 of 3' formulation was always misleading because it tended to oversimplify the tensions among properties." — Eric Brewer, *CAP Twelve Years Later*, fetched 2026-09-07

Outside a partition — healthy network — a system gets both C and A. CAP is silent about the normal case. It only bites during the partition window.

### Worked example

Nodes A and B replicate one row. A partition happens — A and B can no longer talk to each other. A client writes to A. A different client reads from B. B has exactly two options:

1. Answer with its stale last-known value — **available, but not consistent (AP)**.
2. Refuse, or block until it can confirm with the now-unreachable A — **consistent, but not available (CP)**.

There is no third option. B cannot both answer immediately and guarantee the answer reflects A's write, because it cannot reach A to ask.

### Real systems

| Choice | Systems | Used for |
|---|---|---|
| **CP** | etcd, ZooKeeper, Raft-based clusters | Leader election, distributed locks, config state — refuse writes/reads without a majority quorum |
| **AP** | Cassandra, DynamoDB (default mode), DNS | Shopping carts, feeds, sessions — any reachable node answers with what it has |

Traditional single-leader relational databases (Postgres, MySQL) with read replicas usually lean CP in practice: a bounded staleness window on replicas, rather than silently wrong data served from the primary.

### The common misconception

"My app isn't distributed, so CAP doesn't apply." False the moment a read replica, a cache (Redis) in front of the database, or a multi-region deployment enters the picture. Any two nodes holding the same data that can lose contact with each other are subject to CAP — a cache and its source-of-truth database qualify just as much as a multi-region cluster does.

### Connection to isolation levels

Same trade-off shape one level up. `SERIALIZABLE` isolation trades throughput and concurrency for correctness within one database — see [[isolation-levels]]. CAP trades availability for consistency across machines during a partition. Same tension — pay for correctness with some other resource — different axis: one is concurrency inside a box, the other is availability across boxes.

## Q: Where does the "pick 2 of 3, always" version come from, and why did Brewer walk it back?

Brewer's original 2000 PODC keynote presented the tension as a conjecture; Gilbert and Lynch formalized it as a proof in 2002. The simplified "2 of 3" slogan spread from there and hardened into folklore, but it overstates the trade-off: it implies a system permanently gives up one property, when the real forced choice is scoped to the partition window only, and only between C and A — P is not a knob you can turn off in a real network.

In his 2012 retrospective, Brewer clarified this and pointed out a second source of confusion: CAP's "C" is routinely conflated with ACID's "C," even though they measure different things — ACID consistency is about a transaction preserving database rules like unique keys, while CAP consistency is about every node agreeing on the latest value. Reading "CAP" as shorthand for "you can't have a consistent AND available database" without the partition qualifier is the single most common way this theorem gets misapplied in system design discussions.
