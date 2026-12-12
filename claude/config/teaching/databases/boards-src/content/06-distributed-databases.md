# SECTION 6 | Distributed Databases
board: 06 - Distributed Databases
subtitle: What changes when data lives on more than one machine: the CAP choice, copies (replication) and their lag, splits (sharding), where keys go (consistent hashing), and how nodes agree (consensus).
- node = one database server (machine or process) in a group.
- replica = a copy of the data on another node. Leader / primary = the node that accepts writes; follower / standby = a node that copies it.
- network partition = some nodes cannot talk to others, but all keep running. (Not a table partition: see below.)
- quorum = a minimum number of nodes that must answer (a majority = more than half).
- WAL = write-ahead log: the ordered list of every change; Postgres writes it before the data files (3.4).
- replay (apply) = the follower runs the WAL records it received. Only then do queries there see the change.
- async / sync replication = COMMIT returns before any follower has the change / waits until a named standby has it (6.2).
- consensus (Raft, Paxos) = a protocol that lets a majority of nodes agree on one leader and one order of writes (6.6). etcd, ZooKeeper, Consul = small stores built on it.
- CRDT = a data type whose concurrent changes always merge to the same result (a counter, a set).
- read repair = a read finds a stale replica and writes the newest value back. Anti-entropy = a background job that compares replicas and fixes them.
- cardinality = the number of distinct values in a column.
- scatter-gather = send a query to every shard, then merge the answers.
- two-phase commit (2PC) = a coordinator asks every participant "ready?", then tells all to commit. Saga = a chain of local transactions, each with an undo step.
- fencing = stop the OLD leader from writing (shut it down, or reject its writes by a token) before a new leader takes over.
- LSN = a byte position in the WAL stream (3.4). A replica's position shows how far behind it is.
- WAL streaming = the leader sends its WAL to followers, which replay it (3.4).
- replication slot = a bookmark on the leader: "this follower still needs WAL from here" (3.4).
- shard = one piece of a table that lives on one node. Shard key = the column that decides the piece.
- partition (Postgres) = one piece of a table on the SAME server. Sharding = partitions on different servers.
- failover = a follower is promoted to leader when the leader dies.
- split-brain = two nodes both believe they are the leader and both accept writes.
- linearizable = every read sees the latest completed write, as if there were only one copy (CAP's C).
- lab replica = labs/6.0-replica-setup.sh makes a real streaming replica of your dbms_lab on port 5433; 6.0-replica-teardown.sh removes it.

# TOPIC 6.1 | cap-theorem | CAP Theorem: The Choice During a Partition | THEORETICAL
why_label: It is the vocabulary of every system-design talk. What matters in practice: the choice exists only DURING a partition, and a cache or a read replica already puts you in it.
hook: Nodes A and B hold the same row. The network between them breaks. A client writes x = 2 to A. Another client reads x from B. What can B answer?

## MYTH
myth: CAP means "pick any 2 of consistency, availability and partition tolerance".
reality: Partitions are not optional: networks break. The real choice is CP or AP, and only WHILE a partition lasts. With a healthy network you get both C and A. Eric Brewer, who stated CAP, called the "2 of 3" version misleading. So a "CA" system does not exist on a real network.
myth: My app has one database, so CAP does not apply.
reality: A read replica, a cache in front of the database, or a second region is already a second copy. Any two copies that can lose contact face the CAP choice.

## EXPLAIN
==CAP: during a partition, each node must choose. AP = answer, maybe stale. CP = refuse or wait until sure.==

==C in CAP = linearizable: every read sees the latest write, as if there were one copy. It is NOT the C in ACID (your constraints hold).==

==A in CAP = EVERY working node answers (not an error, not a hang). P = the system keeps running while messages between nodes are lost.== So a Raft cluster whose minority refuses is "not available" in CAP terms, although its majority side works.

==PACELC: if Partition, choose A or C. Else, choose Latency or Consistency.== Waiting for other nodes on every write makes it slower.

CP systems: etcd, Consul, any Raft/Paxos cluster (6.6). Postgres with a synchronous standby is CP-LIKE: without its standby the primary confirms no commit (lab 6.2), but it is not consensus: a cancelled wait or a primary restart makes the unreplicated commit visible. AP: Cassandra, DynamoDB's eventually consistent reads (the default), DNS, most caches. Most real systems are neither pure CP nor pure AP: Postgres with async replicas is neither. Ask what each OPERATION does during a partition.

## CONTRAST
title: CP vs AP during a partition
CP (etcd, Raft clusters): the minority side refuses; users see errors or timeouts; no one reads stale data. Use for leader election, locks, config, balances that must never go negative. AP (Cassandra, DynamoDB default reads, DNS): every side answers; users may see stale data or conflicting writes that are merged later. Use for carts, feeds, likes, sessions.

## REAL WORK
- In a design review, ask "what does this component do when it cannot reach the others?" instead of "is it CP or AP?".
- A read replica or a cache is an AP choice for reads: decide which pages may show stale data (6.3).
- Coordination (who is the leader, who holds the lock) belongs in a CP store; user-facing reads can often be AP.

## PREDICT
q: A partition cuts A from B. A client writes x = 2 to A, another reads x from B (which has x = 1). What are B's two options?
a: Answer x = 1 (available, not consistent: AP), or return an error / wait (consistent, not available: CP). There is no third option.
q: No partition. Does a CP system have to give up availability?
a: No. CAP says nothing about the normal case; there the cost of consistency is latency (PACELC).
q: The sync standby of a Postgres primary is down (lab 6.2). An INSERT...?
a: Hangs. The primary will not confirm a commit it cannot replicate: the CP choice. statement_timeout does not stop it. Only a cancel ends the wait, with the WARNING "already committed locally": the row is on the primary, not on the standby.

## DIAGRAM
Two nodes A and B with a red cut between them. A client writes x = 2 to A; a client reads from B. From B, two roads: AP "x = 1 (stale)" and CP "error / wait". Below, a table of real systems, and the PACELC line: else (no partition) latency vs consistency.

## MEME
template: pills
pill: "CA" does not exist. Networks DO partition, and then you pick C or A.

## RECALL
- State CAP correctly, with the words "during a partition".
- What do C, A and P mean in CAP? Why is CAP's C not ACID's C?
- Why is P not optional?
- What does PACELC add?
- Name two CP and two AP systems, and one use case for each side.
- Why does a single Postgres with a read replica or a Redis cache face CAP?
- The pills meme: why does "CA" not exist?

# TOPIC 6.2 | replication | Replication: Leader-Follower, Multi-Leader, Leaderless | PRACTICAL
why_label: Every production Postgres has at least one replica. How it replicates decides what you lose on failover and where your reads may go.
hook: Your Postgres primary dies. The replica is promoted in 30 seconds. Some orders that customers saw as "confirmed" are gone. How?
lab: 6.2-replication.sql

## MYTH
myth: A replica is a backup.
reality: A replica replays EVERYTHING, including your DROP TABLE, within milliseconds. Backups (base backup + archived WAL) let you go back in time (3.4); replicas do not.
myth: Synchronous replication means every replica is always up to date.
reality: The primary waits only for the standbys named in synchronous_standby_names, and only to the level of synchronous_commit. With on (the usual level) even the sync standby may have the change on disk but not applied: reads there can be stale. Other replicas can be further behind.

## EXPLAIN
==Leader-follower: only the leader accepts writes; followers replay its change stream in the same order. Postgres streaming replication ships the WAL.== In the lab the replica had the new table and row at once, and refused a write: "cannot execute INSERT in a read-only transaction".

==Asynchronous (the default): COMMIT waits only for the local WAL flush. If the leader dies, the commits not yet on the follower are LOST at failover.== That is the hook: "confirmed" orders that never reached the replica.

==Sync: COMMIT also waits for the standby. on = flushed on its disk (no loss if you fail over to THAT standby). remote_apply = also applied (reads there see it).== Every write pays a network round trip. (remote_write: in the standby's OS, not flushed.)

==Sync standby gone = the primary confirms no commit (CP-like).== In the lab the INSERT hung, and statement_timeout did not stop it. ==A cancelled sync wait is NOT a rollback: the client gets a WARNING and "INSERT 0 1", the row is visible on the primary, and a failover loses it.== Name several standbys (ANY 1 (r1, r2)) so one failure does not stop writes.

==Replication gives read scaling and failover, not write scaling: every write still goes through one leader.==

Multi-leader: several nodes accept writes (e.g. one per region). Two leaders can change the same row at once. Resolve it by last-write-wins (loses data) or a merge (CRDT). Postgres has no built-in multi-leader.

==Leaderless (Cassandra, ScyllaDB, Riak: the 2007 Dynamo paper design): write to N replicas, wait for W; read from R. If W + R > N, every read set overlaps the latest write set.== Stale replicas are fixed by read repair and anti-entropy. W + R > N is still not linearizable (failed partial writes, last-write-wins with clock skew). Amazon DynamoDB, despite the name, has one leader per partition.

Postgres has no automatic failover: tools like Patroni (with etcd, 6.6) promote a replica, and FENCE the old primary: it must never come back as a primary (rebuild it with pg_rewind). Physical replication copies the whole cluster byte for byte; logical replication (publications / subscriptions) copies chosen tables and can cross major versions. A replication slot keeps WAL for its replica: a dead replica with a slot fills the primary's disk (cap it: max_slot_wal_keep_size, PG 18 idle_replication_slot_timeout). Logical replication does not copy DDL or sequence values. A DELAYED standby (recovery_min_apply_delay = '1h') gives you an hour to stop a DROP TABLE before it arrives.

## CONTRAST
title: Async vs sync replication
Async: fast commits, the replica can lag, a failover can lose the last commits; the primary keeps working if the replica dies. Sync: every commit waits for a standby (a network round trip), no loss on failover; if the standby dies and no other is listed, commits stop.

## REAL WORK
- Read replicas for reports and read-heavy pages; everything that must see its own write reads the primary (6.3).
- Monitor pg_stat_replication (state, sync_state, replay_lag), and alert when a replica's row is MISSING (a disconnected replica shows no row, so no lag alert fires). Watch pg_replication_slots: inactive slots keep WAL.
- Critical data with async replication: know your RPO (how many seconds you may lose) and alert on lag above it.
- Replicas are not backups: keep base backups + WAL archive (pgBackRest, WAL-G) and test a restore.

## PREDICT
q: On the replica: pg_is_in_recovery()? And what happens to an INSERT there?
a: true (it replays the primary's WAL). The INSERT fails: "cannot execute INSERT in a read-only transaction".
q: 200 commits each with synchronous_commit = local, on, remote_apply (replica on the same laptop). Times?
a: 24, 25 and 25 ms per 200 commits: almost the same on one laptop (a Unix socket, and macOS does not truly flush). Across data centres each sync commit adds a network round trip.
q: The sync standby is stopped. INSERT with statement_timeout = 3s. What happens?
a: It hangs past 3 s: statement_timeout ends before COMMIT, and the wait is inside COMMIT. The lab's background pg_cancel_backend at ~4 s gives a WARNING ("already committed locally") and "INSERT 0 1". The row IS in the table, on the primary only.
q: Leaderless, N = 5, W = 3, R = 2. Is every read guaranteed to see the latest write?
a: No: 3 + 2 = 5 is not > 5, so the read set can miss every node that has the write. W = 3, R = 3 works.

## DIAGRAM
Three topologies. Leader-follower: one leader, arrows of WAL to two followers, "writes here only". Multi-leader: two leaders with arrows both ways and a red "conflict!". Leaderless: a client writing to 3 of 5 nodes (W) and reading from 3 (R), with the overlap node marked. Below, a COMMIT timeline with the three wait points: local flush, standby flush (on), standby apply (remote_apply).

## MEME
template: clown
1: Async replication: commits are fast!
2: Replay lag? Nobody alerts on it
3: Patroni promotes a replica 2 s behind
4: 2 s of confirmed orders: gone

## RECALL
- Why is a replica not a backup?
- What does async replication risk at failover, and why?
- synchronous_commit = on vs remote_apply: what does each wait for?
- What happens to a sync primary when its only standby dies? Which side of CAP is that?
- Why does replication not scale writes?
- What problem does multi-leader add? Name two ways to resolve it.
- Explain W + R > N with an example.
- What must you monitor on a Postgres primary with replicas?
- The clown meme: which two choices made panel 4 happen, and what would have prevented it?
- A cancelled wait for a sync standby: what does the client see, and why is that dangerous?

# TOPIC 6.3 | replication-lag | Replication Lag: What Users See | PRACTICAL
why_label: "I saved it but it is not there" and "the comment disappeared" are replication-lag bugs, and each one has a known fix.
hook: A user edits their bio and clicks Save. The next page, served from a read replica, shows the old bio. Nothing is broken. What happened?
lab: 6.3-replication-lag.sql

## MYTH
myth: Replication lag is a bug that a well-configured system does not have.
reality: With async replication some lag always exists (a few ms in the lab on a quiet laptop). Under write load (replay is ONE process on the replica), long queries on the replica, or a slow network, it grows to seconds. Plan for it.
myth: Once the change is on the replica's disk, queries there can see it.
reality: The replica must also REPLAY (apply) it. In the lab the change was on the replica's disk (0 bytes missing) but not yet applied (120 bytes behind), and the replica still returned the old bio.

## EXPLAIN
==Lag = how far the replica's REPLAY is behind the primary. Measure it on the primary: replay_lag in pg_stat_replication.== It also shows write_lag, flush_lag and LSN differences in bytes. (now() - pg_last_xact_replay_timestamp() grows when the primary is idle: false alarms at night.)

==Read-your-writes violation: a user writes, then reads from a lagging replica and does not see the write.== ==Three fixes: read the primary for a few seconds after a write, read the primary for "my own" pages, or wait for the LSN token.==

==LSN token: AFTER the COMMIT, keep pg_current_wal_lsn(). A replica may answer that user only when its pg_last_wal_replay_lsn() >= token.== A token taken inside the transaction is too early. In the lab the wait took 2.0 s (the 2 s delay), then the replica returned the new bio. This is Cosmos DB's "session consistency".

==Monotonic reads violation: two reads, two different replicas, and the second shows an OLDER state (a new comment appears, then disappears). Fix: sticky routing (one user -> one replica) or the same token.==

==Consistent prefix violation: related writes appear out of order (the answer before the question), when they replicate through different shards. Fix: keep related data in one shard or one transaction. Each Postgres streaming replica shows a consistent prefix (its WAL is one ordered stream); two reads from two replicas can still disagree (monotonic reads).

Long queries on a replica can conflict with replay: the replica either pauses replay (lag grows, up to max_standby_streaming_delay = 30 s) or cancels the query. hot_standby_feedback = on avoids the cancels caused by VACUUM cleanup: the replica tells the primary which old rows its queries need, so VACUUM there cannot remove them (bloat, 3.3). DDL on the primary can still cancel replica queries. SERIALIZABLE is not available on a hot standby.

## CONTRAST
title: Three anomalies, three user complaints
Read-your-writes: "I saved it, but it is not there" -> read your own writes from the primary or wait for your LSN. Monotonic reads: "it was there, now it is gone" -> sticky replica or LSN token. Consistent prefix: "the answer came before the question" -> one shard / one transaction for related writes.

## REAL WORK
- Route by need: writes and "just wrote" reads to the primary; reports, search and anonymous pages to replicas.
- Alert on replay_lag (and on bytes behind) in pg_stat_replication; show "data as of N seconds ago" on dashboards that use replicas.
- ORMs and proxies can do this for you (Rails automatic role switching with a delay after writes; pgpool-II delay_threshold).
- A replica that runs long reports: expect lag or cancelled queries; tune max_standby_streaming_delay or use a dedicated reporting replica.

## PREDICT
q: A quiet laptop. How far behind is the replica?
a: bytes_behind 0, replay_lag a few ms (0.7 ms in my run). On an idle primary it becomes NULL.
q: The replica applies changes 2 s late. Save a new bio on the primary, read it right away on the replica. What do you see, and what does pg_stat_replication say?
a: "old bio". 0 bytes missing from the replica's disk, 120 bytes not yet applied. After 2.5 s: "NEW bio", replay_lag 2.0 s.
q: After the next save, the app keeps the LSN token 0/93163AC8 and waits until the replica has replayed it. How long, and what does it read?
a: About 2.0 s (2,009 ms), then "NEWER bio".

## DIAGRAM
Two timelines, primary and replica. On the primary: "UPDATE bio" at t0, LSN 0/...AC8. On the replica: the same change arrives (flushed) at once but is applied at t0 + 2 s. A read at t0 + 0.1 s on the replica returns the old bio (red). Below, the token check: "replay_lsn >= token?" no -> wait / primary; yes -> read. Then three small cards: read-your-writes, monotonic reads, consistent prefix, each with its fix.

## MEME
template: samepic
left: Your profile before you clicked Save
right: Your profile after you clicked Save (read from the replica)

## RECALL
- What is replication lag, and where do you measure it in Postgres?
- The change is on the replica's disk. Why can a query there still not see it?
- Name the three lag anomalies and the user complaint for each.
- Give three fixes for read-your-writes. How does the LSN token work?
- How do you fix monotonic reads?
- Why can a single Postgres primary with streaming replicas not show a consistent-prefix violation?
- What can happen to long queries on a replica, what does hot_standby_feedback trade, and which conflicts does it NOT prevent?
- Why must the LSN token be taken after COMMIT?
- The Pam meme: why are the two pictures the same?

# TOPIC 6.4 | sharding | Sharding and Partitioning: Range vs Hash, Hotspots | PRACTICAL
why_label: When one server is not enough, the shard key decides whether queries stay cheap. Postgres partitioning uses the same ideas on one server.
hook: You split 1M transactions across 4 shards by hash(merchant_id). Each shard gets the same number of merchants, but one shard does far more work. Why?
lab: 6.4-sharding-partitioning.sql

## MYTH
myth: Hashing the key spreads the LOAD evenly.
reality: Hashing spreads KEYS evenly, not traffic. In the lab merchant 1 alone had 7.9% of all transactions, so its partition held 30.3% of the rows while the smallest held 21.2% (without merchant 1: 22.4%). One hot key always lands in one place.
myth: Read replicas solve "the database is too big".
reality: Replicas copy ALL the data to every node and still send every write to one leader. Only splitting the data (sharding) adds storage and write capacity.

## EXPLAIN
==Sharding splits a table across nodes, each holding a slice. Two choices: the shard key (which column) and the rule (range or hash).==

==Good shard key: many distinct values, even spread, and your hottest query filters by it. With the key: ONE shard. Without it: ALL shards.== In the lab customer_id = 42 read 1 partition; a date filter read all 4.

==Range: each shard holds one key range. Range scans stay on one shard. A time key sends ALL new writes to the CURRENT shard (a hotspot).== In the lab all 1,000 new rows landed in the September partition.

==Hash: hash(key) picks the shard. Keys spread evenly, but range scans hit every shard, and hash % N moves most keys when N changes (6.5).== Lab: 238,023 / 237,558 / 237,856 / 236,153 rows. A NULL or default key (guest user, tenant 0) is a celebrity too: all NULLs land in one partition.

==Hotspots (the celebrity problem): one key gets far more traffic than others. Fixes: give the hot key its own shard, split it (key + suffix, "salting"), or cache it.==

==What sharding takes away: cross-shard queries (scatter-gather) and cross-shard transactions (2PC or sagas). Design the key so data that changes together lives together.== ==A PRIMARY KEY or UNIQUE constraint on a partitioned table must include the partition key: there is no global unique index.== Global IDs: UUIDs (PG 18 has uuidv7()) instead of one sequence.

In Postgres, declarative partitioning (RANGE, LIST, HASH) splits a table on ONE server: partition pruning skips pieces (only if the WHERE compares the key directly: date_trunc(created_at) prunes nothing), and old ranges can be removed without a DELETE (DETACH PARTITION ... CONCURRENTLY, then DROP: a plain DROP takes ACCESS EXCLUSIVE on the parent). Create future partitions in advance (pg_partman) or an INSERT for next month fails. The lab pruned 12 of 14 monthly partitions. Real sharding needs Citus (Postgres), Vitess (MySQL), or a database that shards natively (CockroachDB, Cassandra, DynamoDB, MongoDB).

## CONTRAST
title: Range vs hash
Range: cheap range scans, easy to split and drop old ranges; hot newest shard for time-like keys. Hash: even key spread and no time hotspot; every range query hits all shards, and plain hash % N makes resharding move almost everything.

## REAL WORK
- Before sharding: bigger machine, read replicas, partitioning, caching. Sharding is a one-way door.
- Partition big time-series tables by month: queries prune, and removing a month needs no DELETE (DETACH ... CONCURRENTLY, then DROP). Pre-create next month's partition and alert if it is missing.
- Pick the shard key from the top queries (e.g. tenant_id for SaaS): every hot query should name it.
- Watch the hottest key, not only the average: per-shard load dashboards find celebrities early.

## PREDICT
q: 14 monthly partitions. EXPLAIN a query for the last 7 days (no upper bound). How many partitions are scanned?
a: 2 (September and October): "Subplans Removed: 12".
q: Insert 1,000 new rows with today's timestamps. Where do they go?
a: All 1,000 into txn_m_2026_09: the current month takes 100% of new writes (txn_m_2026_10 exists but stays empty until October).
q: Hash by customer_id into 4 partitions. Sizes? Which partitions does customer_id = 42 read? And created_at >= a date?
a: 238,023 / 237,558 / 237,856 / 236,153 (~950k: the 50,410 rows with no customer_id were left out; in the table they would all go to one partition). customer_id = 42: only txn_c_2. The date filter: all 4.
q: Hash by merchant_id into 4 partitions. Sizes?
a: 30.3% / 24.3% / 24.1% / 21.2%. The biggest holds merchant 1 (7.9% of all rows by itself).

## DIAGRAM
Three bar groups from the lab. Range by month: 13 small bars and the newest one taking all new writes (red). Hash by customer_id: 4 equal bars; a query arrow to ONE bar (with the key) and a fan-out to all 4 (without). Hash by merchant_id: 4 bars, one taller (merchant 1 inside it).

## MEME
template: disaster
house: txn_mr_0: merchant 1 lives here (30.3% of all rows)
girl: hash(merchant_id): every shard got the same number of merchants

## RECALL
- Sharding vs partitioning vs replication: what does each one split or copy?
- What makes a good shard key? What happens to a query that does not use it?
- Range vs hash: one strength and one weakness each.
- Why does a time-based range key create a hotspot?
- Why does hashing not fix a celebrity key? Name two fixes.
- Which two things does sharding take away that one database gives you for free?
- What does Postgres partition pruning do? Give the lab's numbers.
- The Disaster Girl meme: why is she so calm?
- Why can txn_id alone not be the primary key of a table partitioned by created_at?

# TOPIC 6.5 | consistent-hashing | Consistent Hashing and Virtual Nodes | THEORETICAL
why_label: You rarely build a hash ring, but Cassandra, the Dynamo paper, memcached clients and CDNs are built on it (Redis Cluster reaches the same goal with fixed slots): adding a node must not move all the data.
hook: A 4-node cache uses hash(key) % 4. You add a 5th node for Black Friday. What fraction of the keys now lives on a different node?
lab: 6.5-consistent-hashing.sql

## MYTH
myth: With hash % N, adding one node moves about 1/N of the keys.
reality: It moves almost ALL of them. In the lab 4 -> 5 nodes moved 80.2% of 100,000 keys: a key stays only if hash % 4 = hash % 5, true for 4 of every 20 values (hash % 20 = 0, 1, 2, 3). So 16 of 20 = 80% move.
myth: Consistent hashing alone gives even load.
reality: With one ring point per node the arcs are random. In the lab the 4 nodes held 29.5 / 59.0 / 3.3 / 8.1 % of the keys, and the new node took 50.7% of all keys from one neighbour. Virtual nodes fix this.

## EXPLAIN
==The ring: hash nodes AND keys onto one circle (0 .. 2^32 - 1). A key belongs to the first node clockwise from it.==

==Adding a node moves only the keys in its new arc, all from its one clockwise neighbour; removing a node moves only its keys, to that neighbour. Everything else stays.==

==Virtual nodes: each node sits at many ring points (e.g. 100). Result: even shares, and a new node takes small slices from ALL nodes.== In the lab (a SQL simulation): shares 21-28%, and node 5 took 15.7% from all four; its fair share is 1/5 = 20%, and more virtual nodes bring it closer. More points also cost more (Cassandra 4.0 lowered its default from 256 to 16).

==Consistent hashing decides WHERE a key lives. It does not copy data: surviving a dead node needs replication (e.g. store each key on its owner and the next 2 DISTINCT physical nodes clockwise, as Cassandra does).==

==It balances KEYS, not TRAFFIC: a hot key (a viral item) still lands on one node. Fixes: replicate the hot key for reads, or salt it (key-0 .. key-9) and add up the parts.==

The main alternative is FIXED SLOTS: many more slots than nodes, and a table slot -> node. Redis Cluster uses 16,384 slots (CRC16(key) mod 16384) and says it does NOT use consistent hashing; Citus shards and Kafka partitions work the same way. Adding a node moves whole slots. Every client must use the SAME ring or slot table, or they send one key to different nodes.

## CONTRAST
title: hash % N vs ring vs ring + virtual nodes
hash % N: simplest; adding a node moves ~80% (4 -> 5). Ring, 1 point per node: moves only the new arc, all from one neighbour, and shares are random (3% to 59% in the lab). Ring + virtual nodes: even shares, and a new node takes ~1/N in small slices from everyone.

## REAL WORK
- Choosing a sharded store or cache client: check how it rebalances (ring, slots, or % N). A client-side % N over cache servers will empty most of the cache when you add one.
- Plan capacity changes: even with a ring, the moved keys cost network and cold-cache misses.
- Hot keys need their own plan (replicated reads, salting, a local cache); the ring will not spread them.

## PREDICT
q: 100,000 keys, hash % 4 -> hash % 5. How many keys move?
a: 80.2%.
q: A ring with ONE point per node for 4 nodes. Key shares? Then add node 5: how many keys move, and from where?
a: 29.5 / 59.0 / 3.3 / 8.1 %. Node 5 took 50.7% of all keys, all from node-2 (it landed inside node-2's huge arc).
q: The same with 100 virtual nodes per node?
a: Shares 27.5 / 21.2 / 24.2 / 27.0 %. Node 5 took 15.7%, from all four nodes.

## DIAGRAM
A ring with 4 node points and coloured arcs (one arc much larger), keys as dots walking clockwise to their node. Node 5 lands inside the big arc and takes part of it. Beside it, the moved-keys bars: 80.2% (hash % N), 50.7% (ring, 1 point), 15.7% (ring, 100 virtual nodes).

## MEME
template: bus
sad: hash % N: add 1 node, 80% of the keys move
happy: ring + 100 virtual nodes: add 1 node, 15.7% of the keys move

## RECALL
- Why does hash % N move most keys when N changes? Do the 4 -> 5 arithmetic.
- How does a ring decide which node owns a key?
- What moves when a node joins or leaves the ring?
- What two problems do virtual nodes fix?
- What does consistent hashing NOT do? (two things)
- How does Redis Cluster do it instead?
- The bus meme: why is the left side's view so bad?

# TOPIC 6.6 | consensus-algorithms | Consensus: Raft and Paxos (Conceptual) | THEORETICAL
why_label: You will not write Raft, but etcd (Kubernetes), Patroni failover, CockroachDB and Kafka KRaft run on it. It explains why clusters have 3 or 5 nodes and why a minority stops.
hook: A 5-node cluster splits into a group of 3 and a group of 2. Both groups can still talk inside. Can both elect a leader?

## MYTH
myth: If the leader dies, the node with the highest ID simply takes over.
reality: During a partition both sides can think they are the survivors: two leaders (split-brain) accept conflicting writes. Consensus needs a MAJORITY vote, and two majorities of the same cluster always share a node.
myth: More nodes = more fault tolerance, so use 4 instead of 3.
reality: A 4-node cluster needs 3 votes and survives 1 failure, the same as 3 nodes, with more network traffic. Use odd sizes: 3 nodes survive 1 failure, 5 survive 2.

## EXPLAIN
==Consensus: a group of nodes agrees on one value (who is leader, the next log entry) such that a decided value is final, even when nodes crash or messages are lost.==

==Majority: more than half of the nodes (3 of 5). Two majorities always share a node: 3 + 3 = 6 > 5. That node votes once per term, so two leaders can never win the SAME term.== A cluster of N nodes survives (N - 1) / 2 failures, rounded down. An old leader cut off in the minority can still BELIEVE it leads: it commits nothing, but a read it answers alone can be stale (etcd checks with a majority first: ReadIndex).

==A side without a majority STOPS (no leader, no writes) rather than risk split-brain: consensus chooses consistency over availability (CAP: CP).==

==Raft election: no heartbeat before a random timeout -> the follower becomes a candidate, starts a new term and asks for votes. One vote per node per term. Majority = leader.== The random timeout stops everyone from standing at once.

The leader appends each write to its log and sends it to the followers. ==An entry is COMMITTED when a majority has stored it. Only then is it applied and confirmed to the client.== A voter refuses a candidate whose log is behind its own. A winner needs a majority of votes, and at least one of those voters has every committed entry, so the new leader has it too: a committed entry is never lost.

==Two-phase commit is NOT consensus: 2PC needs ALL participants and blocks if the coordinator dies after PREPARE. Raft needs only a majority and elects a new leader.== Paxos solves the same problem (proposers, acceptors, learners; prepare/promise, then accept) with the same majority idea. Real systems run Multi-Paxos with a stable leader, which looks much like Raft; Raft was designed to be easier to understand.

## CONTRAST
title: Consensus vs replication
Replication copies data from a leader; it does not decide WHO the leader is. Consensus decides it safely (and can also replicate a log). Postgres streaming replication has no consensus: Patroni + etcd adds safe automatic failover.

## REAL WORK
- Kubernetes stores its whole cluster state in etcd (Raft): run 3 or 5 etcd members, never 2 or 4.
- Postgres high availability: Patroni (or similar) uses etcd/Consul for leader election and fencing; never run two primaries by hand.
- A majority must be reachable: place 3 members in 3 zones, so one zone outage leaves 2 of 3.
- CockroachDB, TiDB, YugabyteDB and Spanner run one consensus group per shard; Kafka KRaft replaced ZooKeeper with Raft.

## PREDICT
q: 5 nodes split into 3 and 2. Which side can elect a leader and accept writes?
a: Only the 3-node side (3 of 5 is a majority). The 2-node side cannot win any election; if the old leader is there, it keeps trying, but no write commits. That is the neat part.
q: A leader appends an entry but crashes before any follower has it. Was the entry committed? What does the client see?
a: No: it was never on a majority. The client got no confirmation; the new leader does not have the entry, and it is discarded.
q: 3 nodes vs 4 nodes: how many failures does each survive?
a: Both survive 1 (a majority of 3 is 2; of 4 is 3). 5 nodes survive 2.

## DIAGRAM
Five nodes split by a red line into 3 and 2. The 3-node side: a crown (leader, term 5) and votes 3/5. The 2-node side: "2/5: no leader, no writes". Below, the Raft role cycle: follower -> (timeout) -> candidate -> (majority votes) -> leader -> (sees a higher term) -> follower. And a log: an entry is committed when 3 of 5 have it.

## MEME
template: neatpart
q: How does the 2-node side of a 5-node Raft cluster elect its leader?
a: That's the neat part: it doesn't.

## RECALL
- What problem does consensus solve? What is split-brain?
- Why do two majorities always overlap, and why does that prevent two leaders?
- How many failures do 3, 4 and 5 nodes survive? Why use odd sizes?
- Walk through a Raft election. Why is the timeout random?
- When is a Raft log entry committed? Why can a committed entry never be lost?
- Raft vs Paxos in one sentence each. Why is two-phase commit not consensus?
- Why does a Postgres HA setup use etcd?
- The "neat part" meme: why is not electing a leader a feature?
