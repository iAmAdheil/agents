---
slug: consistent-hashing
title: Consistent Hashing — the Ring, Virtual Nodes & Hot Spots
topic: databases
bloom-level: some
created: 2026-09-15
updated: 2026-09-15
published: null
related: [sharding, replication]
tags: [consistent-hashing, hash-ring, virtual-nodes, modulo-hashing, rebalancing, hot-spot, key-salting, cassandra, dynamodb, redis-cluster, distributed-systems, interview-priority]
sources:
  - title: "Hello Interview — Consistent Hashing"
    url: "https://www.hellointerview.com/learn/system-design/core-concepts/consistent-hashing"
---

## Answer

### The problem it fixes

[[sharding]] left one gap: naive `hash(key) % N` breaks whenever `N` changes. Go from 3 shards to 4, and the modulo output flips for almost every key, not just the ones that genuinely need to move — one config change and nearly your whole dataset gets shuffled across the network at once.

The same thing happens if a node just dies. Removing one shard from `% 3` to `% 2` triggers the identical mass-redistribution, right when the cluster is already down a node and least able to absorb the load spike.

Consistent hashing exists to make adding or removing one node move only *that node's share* of the keys — nothing else.

### The ring

Arrange the output of a hash function as points on a circle instead of a flat number line — conventionally 0 to 2³²−1, wrapping back to 0. Two things get hashed onto this same ring:

- **Nodes** — hash each node's ID (e.g. `"DB1"`) to get its position on the ring.
- **Keys** — hash each key the same way.

To find which node owns a key: hash the key, then walk clockwise around the ring until you hit a node. That node owns it.

**Why this bounds the damage.** Add a new node at some position, and only the keys between that new position and the previous node clockwise now belong to it — everything else on the ring is untouched, because "walk clockwise to the next node" for those keys still lands on the same node it always did. Remove a node, and only the keys that were between *it* and its clockwise neighbor move — to that neighbor. Every other node, and the keys that map to it, is unaffected. Compare that to modulo hashing, where changing `N` recomputes the destination for essentially every key at once.

### Virtual nodes

One flaw remains: a single point per node on the ring means all of a failed node's keys land on exactly one neighbor, and a new node only ever relieves the load of its one clockwise neighbor — both of which produce lopsided load right when you can least afford it.

The fix: hash each node at *many* points on the ring, not one — e.g. `"DB1-vn1"`, `"DB1-vn2"`, `"DB1-vn3"`, each landing at a different, effectively random position. These are **virtual nodes**. With virtual nodes scattered across the ring, a failed node's keys are now spread across many different physical neighbors instead of dumping onto one, and a newly added node absorbs a small slice from many existing nodes instead of stealing from just one. More virtual nodes per physical node → smaller, more even slices, at the cost of more ring bookkeeping.

**This is the load-balancing knob, not the failover mechanism.** Consistent hashing (with or without virtual nodes) only answers *where a key belongs*. It says nothing about *how the data gets there* — that is a separate replication problem. In practice, systems pair the two: Cassandra and DynamoDB replicate each key to several consecutive nodes on the ring, so when one node fails, a replica already holds the data and can serve it immediately — no emergency data transfer required. Data movement in consistent hashing only happens for *planned* changes (adding capacity, permanently replacing a dead node), and even then it's bounded to a fraction of the keyspace, never the whole dataset.

### Hot spots — a separate problem consistent hashing does not solve

Consistent hashing balances *key distribution* — how many keys each node holds. It says nothing about *traffic distribution* — how often each key gets hit. A viral event (a Taylor Swift concert on a ticketing platform) can still overload one node even with perfectly even key placement, because that one key gets 100x the reads or writes of any other, and hashing a popular key still sends every request for it to the same place.

**Mitigations, and they are different tools than the ring:**
- **Read replicas for hot keys** — replicate the specific popular key across multiple nodes and load-balance reads across the copies. The most common fix.
- **Key-space salting** — append a random suffix to a known hot key (`taylor-swift-0` … `taylor-swift-9`) so it hashes to multiple different nodes. Writes scatter across the salted variants; reads query all variants and aggregate. This trades single-node write contention for aggregation cost on read, and works best when exact global ordering isn't required (e.g. a counter you sum across shards, not a single authoritative queue).
- **Adaptive rebalancing** — monitor traffic live and shift specific key ranges off an overloaded node. Operationally the most complex; DynamoDB does a version of this automatically.

The interview-ready distinction: **virtual nodes fix structural imbalance** (uneven key *counts* per node from having too few ring positions). **Replication and salting fix workload imbalance** (uneven *traffic* to specific keys). They solve different problems and you generally need both.

### Real systems, and a caveat on the term

Cassandra and DynamoDB use consistent hashing (or a close variant) for partition placement; CDNs use it to pick which edge node caches a piece of content. Not universal, though — Redis Cluster instead divides the keyspace into a fixed 16,384 hash slots (`CRC16(key) mod 16384`) and assigns slot ranges to nodes, which is simpler to reason about but needs explicit slot migration on rebalance rather than the ring's automatic clockwise reassignment. Martin Kleppmann's observation in *Designing Data-Intensive Applications* is worth keeping in mind: some systems that advertise "consistent hashing" actually run a variant like fixed-slot hash partitioning — the property that matters is *bounded data movement on rebalance*, not literal adherence to the ring algorithm.

### Backend application

You will rarely implement a hash ring yourself — DynamoDB, Cassandra, and CDNs already do it under the hood, and in most interviews it's enough to say "consistent hashing handles partition placement here." It becomes something you reason about explicitly only when you're designing infrastructure from scratch: a custom distributed cache, a sharded service registry, a homegrown load balancer choosing which backend serves which client. In those cases, the sequence to reach for is: place nodes and keys on a ring → add virtual nodes so failure/growth load spreads evenly → recognize that the ring alone doesn't survive a node failure without replication sitting on top of it → separately handle hot keys with replicas or salting, since the ring was never trying to solve that problem.

## Recall (self-check, no answers given)

1. A 5-node cluster loses one node to a hardware failure. With plain (non-virtual-node) consistent hashing, which node(s) absorb the failed node's keys, and why is that specific outcome a problem at scale?
2. You're told "we use consistent hashing, so we don't need replication." What's wrong with that claim — what does the ring actually guarantee, and what does it leave completely unhandled?
3. A key-salted hot key (`event-42-{0..9}`) is being used for a ticketing system's seat-inventory counter, where two people must never be sold the same seat. Would you recommend salting here? What does salting trade away that this specific use case needs?
