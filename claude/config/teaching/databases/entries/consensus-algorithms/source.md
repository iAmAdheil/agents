---
slug: consensus-algorithms
title: Consensus Algorithms — Raft & Paxos (Conceptual)
topic: databases
bloom-level: some
created: 2026-09-16
updated: 2026-09-16
published: null
related: [replication, cap-theorem, sharding]
tags: [consensus, raft, paxos, leader-election, quorum, majority-vote, split-brain, etcd, zookeeper, raft-term, log-replication, distributed-systems, interview-priority]
sources:
  - title: "The Raft Consensus Algorithm — raft.github.io"
    url: "https://raft.github.io/"
---

## Answer

### The problem: agreeing without a single point of failure

[[replication]] covered leader-follower replication as if picking the leader were a given. It isn't. When the leader dies, *something* has to decide who the next leader is — and every node in the cluster has to agree on the same answer, or you end up with two nodes both believing they're the leader at once. That's called **split-brain**, and it's dangerous: two "leaders" can accept conflicting writes simultaneously, and no follower can tell which one is authoritative.

Consensus is the general problem this is one instance of: get a group of unreliable, possibly-partitioned nodes to agree on a single value (who's the leader, what the next log entry is) such that the agreed answer, once decided, is final and every non-failed node eventually sees the same thing. A naive "highest node ID wins" rule breaks the moment a network partition lets two sides of the cluster both think they're isolated-but-correct. Consensus algorithms exist to make that agreement safe even when nodes crash or messages get lost or delayed.

### The core trick: majority quorum

Both Raft and Paxos solve this the same fundamental way: **decisions require a majority (N/2 + 1) of nodes to agree**, not all of them.

This single rule buys two things at once:
- **Fault tolerance** — a 5-node cluster keeps working with 2 nodes down, because 3 is still a majority.
- **Split-brain prevention** — two disjoint majorities can never both exist at the same time in the same cluster. Any two majorities out of N nodes must overlap by at least one node (this is the same `W + R > N` quorum-overlap logic from [[replication]]'s leaderless section, applied to leadership itself instead of to reads/writes). That overlapping node has seen both "elections" and can only have voted for one, which is what prevents two leaders from both being legitimately elected in the same term.

The cost is the mirror image of the benefit: a cluster that loses its majority (3 nodes down out of 5) doesn't fail unsafely — it stops making progress entirely rather than risk two disagreeing halves both proceeding. Consensus systems choose consistency and safety over availability during a bad-enough partition, which is a direct, concrete instance of the CP side of [[cap-theorem]].

### Raft — the practical, teachable version

Raft was explicitly designed to be *easier to understand* than Paxos while providing the same fault-tolerance guarantees, by splitting the problem into independent pieces.

**Leader election.** Every node is a follower, candidate, or leader. Time is divided into **terms**, each with at most one leader. A follower that hears nothing from a leader within a randomized timeout becomes a candidate, increments the term number, and requests votes from every other node. Each node votes for at most one candidate per term, first-come-first-served. A candidate that wins a majority becomes leader for that term. The randomized timeout is what keeps two followers from both becoming candidates simultaneously and splitting the vote every single time.

**Log replication.** Once elected, the leader is the only node that accepts client writes. Each write becomes a log entry the leader appends locally, then sends to every follower in parallel. The entry is only **committed** — safe to apply to the state machine and safe to report back to the client — once a *majority* of nodes (leader included) have persisted it. A follower lagging behind simply catches up on subsequent heartbeats; it doesn't block the majority from committing.

**Why this is safe under leader failure.** A new leader is only electable if its log is at least as up-to-date as a majority of the cluster's — a candidate with a stale log literally cannot win an election. Combined with "committed = on a majority," this guarantees that any entry the old leader reported as committed is already present on whichever node wins the next election, so a new leader can never silently erase confirmed writes.

### Paxos — the older, more general version

Paxos solves the identical problem with a different vocabulary: **proposers** suggest values, **acceptors** vote, **learners** find out the result. A proposer picks a number, asks acceptors to *promise* not to accept any earlier-numbered proposal (the "prepare" phase), and once a majority promises, sends the actual value for acceptors to *accept*. A value is chosen once a majority has accepted it — the same majority-quorum core as Raft.

The practical difference the field has settled on: Paxos is more general (it doesn't assume a stable leader the way Raft's log-replication phase does) but that generality makes "Basic Paxos" awkward for real systems — production consensus almost always runs **Multi-Paxos**, an optimization that elects a stable leader to avoid re-running the full proposal protocol for every value, at which point it looks structurally close to Raft. Raft's explicit design goal was to make that leader-based structure the starting point rather than something you arrive at through optimization, which is why it's the one most engineers implement from scratch today, while Paxos remains the theoretical reference point most consensus literature builds on.

### Backend application

You will almost never implement Raft or Paxos yourself. What you actually touch:

- **etcd and ZooKeeper** — both are Raft-family (etcd) or Paxos-family (ZooKeeper's Zab) coordination services. Kubernetes uses etcd to store cluster state precisely because it needs a consistent, crash-safe source of truth about which pod is scheduled where.
- **Distributed databases** — CockroachDB and Google Spanner run Raft (or a Paxos variant) *per shard* to decide that shard's leader and keep its replicas agreed on the log, layering [[sharding]] on top of per-shard consensus.
- **Kafka's KRaft mode** replaced Kafka's older ZooKeeper dependency with a built-in Raft implementation for exactly this job: agreeing on cluster metadata (which broker leads which partition) without a separate coordination service.
- **Postgres** has no built-in consensus — a vanilla primary/standby pair has no automatic, safe leader election. Tools like Patroni bolt etcd (Raft) onto Postgres specifically to get safe automatic failover, which is the direct, practical reason this topic matters even if you never write Raft code yourself.

## Recall (self-check, no answers given)

1. A 7-node Raft cluster has a network partition that splits it into a 4-node group and a 3-node group, both still internally connected. What happens in each group, and why can only one of them ever elect a leader?
2. A Raft leader crashes right after appending a log entry locally but before any follower received it. Is that entry "committed"? What does the client see, and what happens to that entry once a new leader is elected?
3. Someone argues "Raft and Paxos aren't really that different — they both just need a majority to agree." What's true about that statement, and what's the one thing it glosses over that explains why almost nobody hand-rolls Basic Paxos in production?
