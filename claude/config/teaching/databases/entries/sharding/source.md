---
slug: sharding
title: Sharding & Partitioning — Range vs Hash, and Hotspots
topic: databases
bloom-level: some
created: 2026-09-15
updated: 2026-09-16
published: null
related: [replication, replication-lag, cap-theorem, consistent-hashing, consensus-algorithms]
tags: [sharding, partitioning, shard-key, range-sharding, hash-sharding, consistent-hashing, hotspot, celebrity-problem, cross-shard-query, distributed-transactions, cassandra, dynamodb, mongodb, postgres, distributed-systems, interview-priority]
sources:
  - title: "Hello Interview — Sharding"
    url: "https://www.hellointerview.com/learn/system-design/core-concepts/sharding"
  - title: "YugabyteDB — Four Data Sharding Strategies We Analyzed in Building a Distributed SQL Database"
    url: "https://www.yugabyte.com/blog/four-data-sharding-strategies-we-analyzed-in-building-a-distributed-sql-database/"
---

## Answer

### Why split the data across machines at all

[[replication]] solves availability and read throughput by copying the same data onto more nodes — but every node still holds the *full* dataset. That caps you at what one node can store and how fast one node can accept writes. Eventually a single Postgres instance running out of disk, or a write path that maxes out one CPU, is a wall no number of read replicas removes.

Sharding (also called partitioning) answers a different question: instead of copying all the data everywhere, split it so each node holds only a slice. Ten shards means roughly ten times the storage and, for well-distributed writes, roughly ten times the write throughput — because no single machine sees all the writes.

Strictly: **partitioning** splits a table into smaller pieces, usually within one database instance (Postgres table partitioning, for example — the data never leaves the machine). **Sharding** is horizontal partitioning across multiple *machines*. In practice, and in most interviews, people use the two words interchangeably. What matters is whether the data lives on one node or many.

### The two decisions: shard key and distribution strategy

Sharding forces two choices that work together:
- **Shard key** — which column determines where a row lives.
- **Distribution strategy** — the rule that maps shard-key values to shards.

**What makes a good shard key:**
- **High cardinality** — many unique values. A boolean shard key caps you at two shards, ever.
- **Even distribution** — values spread roughly evenly. `country` fails if 90% of users are American; `user_id` usually distributes well.
- **Aligned with queries** — your hottest queries should hit one shard. Shard users by `user_id` and "get this user's orders" touches a single shard; a query that ignores the shard key has to fan out to all of them.

### Range-based sharding

Assign contiguous ranges of the shard key to shards: users 1–1M on shard 1, 1M–2M on shard 2, and so on.

**Buys you:** efficient range scans — "all orders between id 500K and 600K" hits exactly one shard.

**Costs you:** most real access patterns are not evenly spread across ranges. Shard by `created_at` and almost all traffic lands on the newest shard, because everyone queries recent data; older shards sit idle. Range sharding fits best when different *users* naturally own different ranges — a multi-tenant SaaS where each company owns a contiguous block of IDs is the classic case, because company A's queries never cross into company B's range.

### Hash-based sharding

Hash the shard key and route by the result: `shard = hash(user_id) % N`. This is the default choice in most systems (Cassandra, DynamoDB) because a hash scrambles the input, so writes land roughly evenly across shards regardless of access pattern.

**Costs you:** naive `% N` breaks badly when `N` changes. Go from 4 shards to 5 and the modulo output changes for almost every key, so almost every row has to move. This is exactly the problem **consistent hashing** exists to fix — the next topic in your plan — by remapping only a small fraction of keys when a node joins or leaves, instead of nearly all of them.

You also lose efficient range scans: "all orders between id 500K and 600K" now means checking every shard, because hashing destroys the ordering a range query needs.

### Hotspots — when a good shard key still isn't enough

Even a well-chosen shard key can produce a hotspot: one shard doing far more work than the others, which erases the whole benefit of sharding.

**The celebrity problem.** Shard users by `user_id`, and a high-follower account's shard now absorbs every view, like, and comment aimed at that one row. The distribution strategy did its job — the problem is that some *keys* are inherently far more active than others, and no hash function fixes unequal real-world demand.

**Time-based hotspots.** Shard by `created_at` (or any monotonically increasing key), and every new write lands on the newest shard. Old shards handle only historical reads while the newest one absorbs 100% of writes.

**Mitigations:**
- **Isolate the hot key** onto a dedicated shard sized for its load.
- **Compound shard keys** — `hash(user_id + date)` spreads one user's data across shards over time, trading "single-shard queries for this user" for "no single-key hotspot."
- **Dynamic shard splitting** — some systems (MongoDB) automatically split and rebalance an overloaded shard's key range; others (Vitess) support resharding but require an operator to trigger it.

### The cost sharding always adds back

Two problems a single database solves for free come back once data is split:

**Cross-shard queries.** "Get user 42's profile" hits one shard — cheap. "Top 10 most popular posts globally" has to query *every* shard, wait for all of them, and merge results. Fixes: cache the aggregate result when eventual consistency is acceptable (leaderboards, trending lists), denormalize related data onto the same shard, or accept the cost for genuinely rare queries (an admin dashboard).

**Cross-shard transactions.** A single-node database gives you a transaction for free. Once the account lives on shard 1 and the order lives on shard 2, an atomic update across both needs real coordination — two-phase commit (a coordinator waits for every shard to confirm before committing; slow, and a stuck coordinator can wedge the whole system) or the saga pattern (a sequence of steps, each with a compensating undo action, giving eventual rather than atomic consistency). The best fix is usually to design the shard key so data that must be transactional together lives on the same shard, and treat true cross-shard transactions as the exception, not the norm.

### How this connects to CAP and replication

[[cap-theorem]] and [[replication]] are about *how many copies* of the same data exist and how they agree. Sharding is a different, orthogonal axis: *how much of the data* any one node holds. A real distributed database combines both — each shard is itself typically replicated (shard 3 might be a 3-node leader-follower group on its own), giving you scale from sharding and durability/availability from replication on top of it.

### Backend application

Postgres table partitioning splits one big table into partitions on a single machine — useful once a table like `orders` hits hundreds of millions of rows, so routine maintenance and `WHERE created_at > ...` queries only touch the relevant partition. True sharding needs a layer on top: Citus or Vitess in front of Postgres/MySQL, or a database that shards natively (Cassandra, DynamoDB, MongoDB, CockroachDB). The interview sequence that shows you understand the trade-off: identify the bottleneck (storage or throughput a single node can't hit) → propose a shard key aligned to your dominant query → name the distribution strategy → call out what breaks (cross-shard queries and transactions) → say how you'd mitigate it.

## Recall (self-check, no answers given)

1. You shard a social app by `user_id` using `hash(user_id) % N`. A handful of accounts get 1000x normal traffic, and separately, you're planning to grow from 8 shards to 12 next quarter. Which problem does hashing already solve, which does it not, and what would you change for each?
2. A table is range-sharded by `created_at` for an analytics workload that mostly queries "the last 7 days." Why does this shard key look reasonable at first, and what specifically goes wrong once the table has been running for a year?
3. Two shards need to be updated atomically — deduct from one user's balance on shard 1, credit another's on shard 2 — and you've been told two-phase commit is too fragile for this system. Walk through how a saga would implement this transfer, and what happens if the credit step fails after the deduct step already succeeded.
