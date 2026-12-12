---
slug: replication
title: Replication — Leader-Follower, Multi-Leader & Leaderless
topic: databases
bloom-level: some
created: 2026-09-14
updated: 2026-09-16
published: null
related: [cap-theorem, write-ahead-log, replication-lag, sharding, consensus-algorithms]
tags: [replication, leader-follower, primary-replica, streaming-replication, multi-leader, leaderless, quorum, synchronous-replication, asynchronous-replication, replication-lag, cassandra, dynamodb, postgres, distributed-systems, interview-priority]
sources:
  - title: "PostgreSQL Docs — Chapter 26. High Availability, Load Balancing, and Replication"
    url: "https://www.postgresql.org/docs/current/high-availability.html"
  - title: "Arpit Bhayani — Leaderless Replication"
    url: "https://arpitbhayani.me/blogs/leaderless-replication/"
---

## Answer

### Why replicate at all

A database on one node has two problems. If that node fails, the data is gone or unreachable. And every read and write must go through that one node, so it is also the ceiling on throughput.

Replication copies the same data onto more than one node. This fixes both problems, but it creates a new one: every write must reach every copy. Different replication topologies are different answers to *who accepts writes, and how do the copies agree?*

### Leader-follower (primary-replica) replication

One node is the leader. Only the leader accepts writes. Followers receive a stream of changes from the leader and apply them in order.

Postgres calls this **streaming replication**: the leader (primary) ships its write-ahead log to standby servers, which replay it — see [[write-ahead-log]]. Because followers replay the same log in the same order, they end up in the same state as the leader, just slightly behind.

**Synchronous vs asynchronous** — the leader has a choice about when to confirm a write to the client:

- **Synchronous**: the leader waits for at least one follower to confirm the write before it tells the client "committed." No data loss on failover, but every write pays the round-trip to that follower.
- **Asynchronous**: the leader confirms the write immediately and ships it to followers in the background. Fast, but if the leader crashes before a follower catches up, that write is lost. The gap between leader and follower state is called **replication lag**.

**What this buys you:**
- **Read scaling** — send read queries to followers, keep writes on the leader. Common pattern: app writes to the primary, read-heavy dashboards read from a replica.
- **Failover** — if the leader dies, promote a follower to be the new leader.

**What it costs:** followers can serve stale data (replication lag), and every write still funnels through one node — write throughput does not scale this way, only read throughput does.

### Multi-leader replication

More than one node accepts writes. Each leader replicates its writes to the others. A common use case: one leader per data center, so users in each region write to a nearby node instead of crossing an ocean for every write.

The problem this creates: two leaders can accept conflicting writes to the same record before either has heard from the other. Someone must resolve the conflict — common strategies are last-write-wins (by timestamp, simplest, can silently drop a write), or a merge function specific to the data (e.g., CRDTs that guarantee the same result regardless of arrival order).

Multi-leader trades correctness simplicity for write availability across regions: no single node can block your write, but conflicts are now a fact of life you must design for.

### Leaderless replication

No node is special. A client (or a coordinator node) sends a write to all `N` replicas directly and waits for acknowledgment from `W` of them before calling the write successful. A read goes to some `R` replicas, and the client returns the value with the highest version number.

If `W + R > N`, the set of nodes that acknowledged the write and the set of nodes queried for the read must overlap by at least one node — so the read is guaranteed to see the latest write. This is called a **quorum read/write**. Cassandra and DynamoDB use this model.

Because replicas can miss writes (a node was down, a message was dropped), leaderless systems need repair mechanisms: **read repair** (fix a stale replica the moment a read notices it is behind) and **anti-entropy / gossip** (background sync between replicas that catches drift a read never happened to notice).

**What this buys you:** no single point of failure for writes — even if 2 of 5 nodes are down, writes and reads keep working as long as a quorum is reachable. **What it costs:** more coordination logic in the client or coordinator, and quorum consistency is weaker than what a synchronous leader gives you — it guarantees you see *a* latest write, not full serializability.

### How this connects to CAP

See [[cap-theorem]] — replication topology is where the CP/AP choice actually gets implemented, not just theorized:

| Topology | Leans toward |
|---|---|
| Leader-follower, synchronous | **CP** — a write blocks (or fails) rather than risk losing it if the follower is unreachable |
| Leader-follower, asynchronous | Practically AP for reads (stale-but-available replicas), CP-ish for writes (only the leader accepts them) |
| Multi-leader | **AP** — every leader keeps accepting writes during a partition; conflicts are resolved later |
| Leaderless with quorum | Tunable — a strict quorum (`W + R > N`) leans CP; a relaxed one (`W=1, R=1`) leans AP |

### Backend application

If you run Postgres, you are already using leader-follower replication the moment you add a read replica. `synchronous_commit` (Postgres) is the practical toggle between the sync and async trade-off, and replication lag is a real number you can query (`pg_stat_replication`). If your app reads its own write from a replica right after writing to the primary, that read can miss the write — that's the read-your-writes problem, and it is a direct, practical consequence of asynchronous replication lag, not a bug.

## Clarifications

**"Synchronous" does not mean "every follower is caught up."** It means the leader waited for confirmation from its configured synchronous standby (or standbys) before it told the client "committed" — Postgres calls this quorum `synchronous_standby_names`. Any other follower can still be behind. So a read routed to a non-designated follower can miss a write even under synchronous replication. The same failure mode as async lag, caused by routing rather than by the sync setting itself.

## Recall (self-check, no answers given)

1. A client writes to the leader, then immediately reads from a follower and does not see its own write. Which replication mode is running, and which specific mechanism causes this?
2. In a leaderless system with `N=5`, `W=3`, `R=2`: is this configuration guaranteed to return the latest write on every read? Why or why not, and what would you change to fix it if not?
3. You are designing a multi-region app where users in Tokyo and São Paulo both need low-latency writes. Which topology fits, and what new problem does that choice force you to solve that a single-leader design never has?
