# SECTION 4 | Transactions and Concurrency
board: 04 - Transactions and Concurrency
subtitle: What a transaction promises, what each isolation level lets through, how locks queue and deadlock, and how to pick between locking, version checks and atomic updates.
- transaction = statements that commit or roll back as one unit. Without BEGIN, every statement is its own transaction (autocommit).
- xid = the transaction ID a writing transaction gets (3.1).
- xmax = a hidden field in each row version: the xid that deleted or locked it (3.1).
- MVCC = keep old row versions, so a reader sees its snapshot and never waits for writers (3.2).
- snapshot = the set of committed transactions a query can see (3.2).
- commit log (clog) = one status per xid: IN PROGRESS, COMMITTED or ABORTED (3.4).
- WAL = write-ahead log: every change goes here first; COMMIT flushes it to disk (3.4).
- VACUUM = the cleanup that removes dead row versions later (3.3).
- dirty read = you see another transaction's UNCOMMITTED change.
- non-repeatable read = you read one row twice in one transaction and get two values.
- phantom = the same WHERE run twice returns a new row the second time.
- serial order = transactions run one after another, no overlap. Serializable = the result equals SOME serial order.
- row lock = a mark in the row (its xmax), written by UPDATE, DELETE, SELECT ... FOR UPDATE / FOR SHARE and foreign-key checks. Several sharers = a MultiXact ID. Held until COMMIT or ROLLBACK.
- table lock = one of 8 modes on a whole table, from ACCESS SHARE (SELECT, weakest) to ACCESS EXCLUSIVE (most ALTER TABLE, blocks everything). pg_locks shows them as AccessShareLock, RowExclusiveLock, and so on.
- DDL = statements that change the schema: CREATE, ALTER, DROP.
- idle in transaction = a session that ran BEGIN and now does nothing. Its transaction stays open and keeps all its locks.
- pg_stat_activity = one row per session: its state, its query, and what it waits for.
- invariant = a rule the data must always obey, e.g. "at least one doctor on call".
- backoff with jitter = wait a random, growing time before each retry, so two retries do not collide again.
- idempotent = safe to run twice. An idempotency key lets an API ignore a repeated request.
- PgBouncer (transaction mode) = a connection pooler that lends a server connection for ONE transaction, then gives it to another client.
- SQLSTATE = the 5-character error code a driver gives your app.
- 40001 = serialization_failure. 40P01 = deadlock_detected. Both: retry the whole transaction.
- 55P03 = lock_not_available (NOWAIT, lock_timeout). 57014 = query_canceled (statement_timeout).
- 25P02 = in_failed_sql_transaction: an earlier error aborted this transaction.
- 23505 = unique_violation. 23P01 = exclusion_violation. 23503 = foreign_key_violation.
- SSI = Serializable Snapshot Isolation: how Postgres implements SERIALIZABLE.
- sessions A, B, C = in the labs, A is your psql; B and C are extra connections opened with dblink (labs/4.0-helpers.sql).

# TOPIC 4.1 | acid-properties | ACID: What a Transaction Promises | PRACTICAL
why_label: Every transaction block in your code (BEGIN, @Transactional, db.transaction) is buying A, I and D. C is your job.
hook: A transfer debits alice, then the app crashes before it credits bob. Without a transaction, where did the money go? And inside a transaction?
lab: 4.1-acid.sql

## MYTH
myth: The C in ACID means the database keeps my data correct.
reality: C only means "every rule you DECLARED holds after COMMIT" (CHECK, UNIQUE, FK, NOT NULL, triggers). In the lab a transfer debited 30 and credited nothing: COMMIT succeeded and 30 vanished, because "the total stays the same" was never declared.
myth: Postgres undoes a failed transaction with an undo log.
reality: There is no undo log (3.4). ROLLBACK marks the xid ABORTED in the commit log; its row versions simply become invisible, and VACUUM removes them later. That is why ROLLBACK is instant.

## EXPLAIN
==A = Atomicity: all statements take effect, or none. One statement is atomic too.== In the lab, an UPDATE debited carol first, then failed on alice's row, and carol's debit was undone too.

==Without BEGIN, every statement commits on its own (autocommit).== Two related writes without a transaction = a crash between them leaves half the change (in the lab: debit committed, credit never ran, 50 gone).

==After an error, every command fails with 25P02 until ROLLBACK. Even COMMIT only rolls back.== The message is "current transaction is aborted". ROLLBACK TO SAVEPOINT undoes back to a savepoint, and the transaction goes on. MySQL, Oracle and SQL Server undo only the failed statement: code ported from them breaks here.

==Sequences are the exception: nextval() (serial, identity) is never rolled back. Gaps in IDs are normal; never use them as gap-free invoice numbers.==

==C = Consistency: the database enforces only the constraints you declared.== A rule across rows (a total, "at least one on call") needs a constraint, a trigger, or SERIALIZABLE (4.3). ACID's C is not CAP's C (6.1).

==I = Isolation: others never see your uncommitted work.== How much of each other's COMMITTED work they see is the isolation level (4.2).

==D = Durability: after COMMIT returns, the change survives a crash, because its WAL was flushed first (3.4).== Only as strong as the disk honouring the flush. It is local: with async replication a failover can still lose it (6.2).

DDL is transactional in Postgres: CREATE, ALTER and DROP can be rolled back (not CREATE INDEX CONCURRENTLY). MySQL and Oracle commit before every DDL statement. Every SAVEPOINT is a subtransaction: hundreds per transaction (ORM nested blocks) slow down all sessions.

## CONTRAST
title: Statement vs transaction
A statement is always atomic, even without BEGIN. A transaction makes SEVERAL statements atomic, and gives them one isolation context. Your ORM's transaction decorator opens exactly this BEGIN ... COMMIT.

## REAL WORK
- Wrap related writes (debit + credit, order + order lines) in one transaction. Keep it short: no external API calls inside, and no giant batch in one transaction (it holds locks and holds back VACUUM).
- After an error, roll back before you reuse the connection; pools usually do this for you.
- Put your invariants into the schema (CHECK, UNIQUE, FK, exclusion constraints): only declared rules are "consistency".
- psql tip: \set ON_ERROR_ROLLBACK interactive, so one typo does not abort your whole manual transaction.

## PREDICT
q: UPDATE bank SET balance = balance - 150 over carol (1000, stored first), alice (100), bob (100), with CHECK (balance >= 0). Who pays?
a: Nobody. Carol's row was debited first, then the UPDATE failed on alice's row, and carol is back at 1000.
q: Debit alice 50 in autocommit, then the app crashes before the credit. Total money?
a: 1150 instead of 1200. Inside BEGIN ... COMMIT: 1200, and COMMIT answered ROLLBACK.
q: BEGIN; nextval() returns 1; ROLLBACK; nextval() again?
a: 2. The number is not given back.
q: A transaction debits 30 and never credits. Does COMMIT succeed?
a: Yes. 1200 -> 1170. No declared rule was broken.
q: A inserts a row but has not committed. How many rows does session B count?
a: 3. After A's COMMIT: 4.

## DIAGRAM
Four lanes, one per letter, each with its Postgres mechanism: A -> commit log; C -> your constraints; I -> snapshots and locks; D -> WAL flushed at COMMIT. Below, the aborted-transaction state machine with the SAVEPOINT way back.

## MEME
template: thanos
top: Transfer: alice -30, bob +0. Total 1200 -> 1170. Every CHECK, FK and NOT NULL passes. COMMIT.
who: Postgres:

## RECALL
- What do A, C, I and D each promise, and which Postgres mechanism delivers each?
- Why is C "the application's job"? Give the lab's example.
- What happens to the rest of a transaction after one statement fails? What does COMMIT return then?
- After one statement fails, how do you undo only that step and keep the rest?
- What is autocommit, and what bug does it cause with two related writes?
- Which part of a transaction is never rolled back? What does that mean for IDs?
- Why is ROLLBACK instant in Postgres?
- The Thanos meme: why is the database right to call this "perfectly balanced"?

# TOPIC 4.2 | isolation-levels | Isolation Levels in Postgres | PRACTICAL
why_label: The level decides which bugs your concurrent code can have, and whether your app must retry on 40001.
hook: Postgres accepts four isolation level names. How many different behaviours does it really have, and which one are you using right now?
lab: 4.2-isolation-levels.sql

## MYTH
myth: READ UNCOMMITTED lets you see other transactions' uncommitted changes.
reality: Not in Postgres. MVCC only ever shows committed versions, so READ UNCOMMITTED runs as READ COMMITTED: 4 names, 3 behaviours. In the lab B's uncommitted "balance = 0" stayed invisible.
myth: REPEATABLE READ allows phantom rows, as the SQL standard says.
reality: The standard ALLOWS them; Postgres prevents them anyway (one snapshot for the whole transaction). In the lab the count stayed 4 while B inserted a row.

## EXPLAIN
==The default is READ COMMITTED: a new snapshot for EVERY statement. Two identical SELECTs in one transaction can return different rows.== In the lab: 100, then 150.

==REPEATABLE READ: one snapshot for the whole transaction, taken at the FIRST query, not at BEGIN.== In the lab A said BEGIN, B committed, and A's first SELECT still saw B's change.

==You UPDATE a row that another transaction changed: READ COMMITTED waits for it to commit, re-reads the NEW version and goes on. REPEATABLE READ and SERIALIZABLE fail with 40001.== READ COMMITTED also re-checks its WHERE on the new version. In the lab: 100 + 7 + 1 = 108, nothing lost.

==SERIALIZABLE = REPEATABLE READ + SSI. SSI records what each transaction read (SIRead locks) and cancels one transaction with 40001 when the read/write pattern MIGHT not match any serial order.== The records never block anyone: Postgres only checks them for a dangerous pattern. The check is conservative, so false positives happen, more often after sequential scans (one SIRead lock on the whole table).

==SERIALIZABLE protects only against other SERIALIZABLE transactions. One writer at a lower level (a cron job, an admin script) can still break the invariant.== Set it for everyone: ALTER DATABASE ... SET default_transaction_isolation = 'serializable'.

==An app that uses REPEATABLE READ or SERIALIZABLE MUST catch 40001 and retry the whole transaction from BEGIN.== Read-only REPEATABLE READ transactions never get 40001; read-only SERIALIZABLE ones can, unless declared READ ONLY DEFERRABLE.

The level must be set before the first query (BEGIN ISOLATION LEVEL ..., or per role or database). MySQL InnoDB defaults to REPEATABLE READ, and there a lost update gives NO error. A hot standby has no SERIALIZABLE.

## CONTRAST
title: The standard table vs Postgres
SQL standard: READ UNCOMMITTED allows dirty reads; REPEATABLE READ allows phantoms. Postgres: no dirty reads at any level, no phantoms from REPEATABLE READ up. What REPEATABLE READ still allows is write skew (4.3); only SERIALIZABLE stops it.

## REAL WORK
- Most apps run READ COMMITTED and protect the few read-then-write paths with FOR UPDATE, version checks or atomic updates (4.6, 4.8).
- Reports and exports: REPEATABLE READ (or pg_dump's own snapshot) so all queries see one moment. A long report holds back VACUUM while it runs (3.3).
- SERIALIZABLE is the simplest correct choice for complex invariants, if EVERY writer uses it, you have a retry loop, and transactions stay short.
- Every retry loop needs a cap and random backoff, and no external side effects (emails, payments) inside the retried block.

## PREDICT
q: READ COMMITTED: A reads alice (100) twice; between the reads B adds 50 and commits. A's two answers?
a: 100, then 150.
q: The same at REPEATABLE READ (alice starts at 150 now)?
a: 150 and 150 inside the transaction; 200 after COMMIT.
q: alice has 200. A: BEGIN REPEATABLE READ. B then commits +50. A runs its first SELECT. Old or new value?
a: New (250). The snapshot starts at the first query.
q: B adds 7 to bob (100) and has not committed. C (READ COMMITTED) adds 1. Then B commits. Result? And at REPEATABLE READ, if A read bob before B's change?
a: READ COMMITTED: C waits, then adds 1 to B's version: 108. REPEATABLE READ: "could not serialize access due to concurrent update".

## DIAGRAM
A time line of one transaction with three statements. READ COMMITTED: a new snapshot (S) at each statement. REPEATABLE READ: one S at the first statement (not at BEGIN). SERIALIZABLE: the same S plus read tracking that can cancel. Beside it, the table: which anomaly can still happen at each level in Postgres.

## MEME
template: bernie
top: Postgres, to every app that uses REPEATABLE READ or SERIALIZABLE:
bottom: I am once again asking you to catch 40001 and retry the whole transaction

## RECALL
- What is the default isolation level, and what does "a snapshot per statement" allow?
- When does REPEATABLE READ take its snapshot? What did the lab prove?
- Why can Postgres not give you a dirty read, even at READ UNCOMMITTED?
- Where is Postgres stronger than the SQL standard's table?
- You UPDATE a row that another transaction changed. What happens at each level?
- What does SERIALIZABLE add, why do its SIRead locks never block, and why can it cancel a transaction that was actually fine?
- Why does SERIALIZABLE not help if one writer uses READ COMMITTED?
- What must every app that uses REPEATABLE READ or SERIALIZABLE do?
- The Bernie meme: which error code is he talking about, and what exactly must be retried?

# TOPIC 4.3 | read-anomalies | The Anomaly Villains: Lost Update, Read Skew, Write Skew | PRACTICAL
why_label: These are real production bugs (double-spends, double bookings, wrong reports), and each one has a specific fix.
hook: Two requests withdraw 30 and 50 from a balance of 100 at the same moment. Both succeed. What is the balance, and at which isolation level is that a bug?
lab: 4.3-anomalies.sql

## MYTH
myth: Row locks on UPDATE protect a read-modify-write.
reality: B's UPDATE did wait for A's lock, but B had already decided "100 - 50" in the app. In the lab the balance ended at 50 instead of 20. The race is lost at the READ.
myth: REPEATABLE READ is enough for any invariant.
reality: Write skew: two transactions read the same rows, write DIFFERENT rows, and together break a rule. In the lab both doctors left and 0 were on call, with no error.

## EXPLAIN
==Dirty read: impossible in Postgres at any level, because MVCC shows only committed versions.== Non-repeatable read and phantom: only at READ COMMITTED (4.2).

==Lost update: two transactions read the same value, compute in the app, and write back. The second write erases the first.== READ COMMITTED allows it; REPEATABLE READ turns it into 40001. ==Three fixes: FOR UPDATE (4.6), a version check (4.8), or no read at all: SET balance = balance - 50.==

==Read skew: a transaction reads two related rows at two moments and sees a state that never existed.== In the lab a report read alice (100), a transfer committed, then it read bob (150): total 250 instead of 200. Fix: REPEATABLE READ for reports, or one statement.

==Write skew: both check a rule on their snapshots, then each changes a DIFFERENT row. Both commit, and the rule is broken.== REPEATABLE READ detects only two writes to the SAME row, so it sees no conflict. ==Only SERIALIZABLE, or a lock on one row that stands for the whole set, stops it.== In the lab SERIALIZABLE cancelled the second COMMIT. At READ COMMITTED: SELECT ... FOR UPDATE the rows you checked (all on-call doctors).

==A rule about rows that do not exist yet (double booking): there is no row to lock or version, unless you lock a parent row (the room). A UNIQUE or exclusion constraint holds at every isolation level.== In the lab: 2 bookings for one slot, then 23505 after ADD UNIQUE (room, slot). For time ranges: EXCLUDE USING gist (needs the btree_gist extension), error 23P01.

==Never "SELECT, then INSERT if missing": INSERT and catch 23505, or use INSERT ... ON CONFLICT DO NOTHING / DO UPDATE.== This is the everyday form of the double booking (usernames, idempotency keys).

## CONTRAST
title: Villain -> the weakest Postgres level that stops it
Dirty read: every level. Non-repeatable read, phantom: REPEATABLE READ. Lost update: REPEATABLE READ (as 40001), or FOR UPDATE at READ COMMITTED. Read skew: REPEATABLE READ. Write skew and insert-based double booking: SERIALIZABLE, or a constraint / explicit lock.

## REAL WORK
- Search your code for "SELECT, then compute, then UPDATE" paths: each one is a lost-update candidate.
- Money totals, dashboards, exports: one statement or REPEATABLE READ, never a series of READ COMMITTED queries.
- Bookings, unique usernames, "only one active X": a constraint first (UNIQUE, partial UNIQUE, EXCLUDE USING gist with btree_gist).
- Rules across rows (on-call, budgets): SERIALIZABLE with retries, or lock one parent row that stands for the whole set.

## PREDICT
q: READ COMMITTED, alice has 100. A reads, computes 70, writes 70. B read 100 before, computes 50, writes 50. Final?
a: 50. It should be 20. B waited for A's lock, then overwrote A's result.
q: The same at REPEATABLE READ?
a: B: "could not serialize access due to concurrent update". Final 70; B retries and writes 20.
q: A report reads alice, a transfer of 50 from alice to bob commits, the report reads bob. Report's total?
a: 250 (100 + 150). The real total was always 200.
q: Two doctors on call; both check "2 on call" and leave, at REPEATABLE READ. At SERIALIZABLE?
a: REPEATABLE READ: 0 on call, no error. SERIALIZABLE: the second COMMIT fails with 40001; 1 stays on call.

## DIAGRAM
A gallery of four villain cards, each with a two-lane story (A and B), the wrong result in red, and what stops it in green: Lost Update, Read Skew, Write Skew, Double Booking.

## MEME
template: handshake
left: Alice's transaction: 2 on call, so I can leave
right: Bob's transaction: 2 on call, so I can leave
hands: The other doctor stays on call

## RECALL
- Why can Postgres never produce a dirty read?
- Explain a lost update step by step. Why did B's row lock not prevent it?
- Name three fixes for the lost update.
- What is read skew? Give the lab's numbers and the fix.
- What is write skew, and why can REPEATABLE READ not detect it?
- Why can a lock on the booking rows not stop a double booking? Name three things that do.
- Why is "SELECT, then INSERT if missing" a bug? What do you write instead?
- For each villain, the weakest level (or tool) that stops it.
- The handshake meme: what do the two arms agree on, and why is that the problem?

# TOPIC 4.4 | two-phase-locking | Locks, Two-Phase Locking and the Lock Queue | PRACTICAL
why_label: The theory is 2PL. The part you meet at work: locks last until COMMIT, and one ALTER TABLE can queue every query on a table.
hook: A migration runs ALTER TABLE orders ADD COLUMN, a fast change. Suddenly every SELECT on orders hangs. Nobody is writing to orders. What is going on?
lab: 4.4-two-phase-locking.sql

## MYTH
myth: Postgres uses two-phase locking for everything, so readers block writers.
reality: Postgres is a hybrid: plain SELECTs read a snapshot and take no row locks (MVCC); writes and FOR UPDATE take row locks and keep them until COMMIT. In the lab B's UPDATE waited only for A's UPDATE.
myth: A lock is released when my statement finishes.
reality: Row and table locks are held until COMMIT or ROLLBACK. In the lab B still waited while A ran other statements.

## EXPLAIN
==2PL: first only ACQUIRE locks (growing), then only RELEASE them (shrinking). Never acquire after the first release.== The last acquire is the lock point. Two conflicting transactions cannot both hold their locks, so they run in the order of their lock points: ==a serializable order, if the locks also cover RANGES (predicate or index-range locks). Row locks alone let phantoms through.==

Strict 2PL holds write locks until COMMIT (no cascading aborts: nobody reads uncommitted data). Rigorous 2PL holds ALL locks until COMMIT. Conservative 2PL takes every lock at the start: no deadlocks, but you must know them in advance. ==Postgres keeps every lock it takes until COMMIT, but plain SELECTs take no row locks. So locks alone do not make it serializable: that is why SERIALIZABLE needs SSI (4.2).==

==Two-phase LOCKING is not two-phase COMMIT (PREPARE TRANSACTION, for distributed commits). A forgotten prepared transaction keeps its locks and blocks VACUUM.==

==A row lock lives in the row (xmax), not in pg_locks. The first waiter waits for the holder's whole transaction ("Lock: transactionid"); later waiters queue behind it on a "tuple" lock.== So Postgres can lock millions of rows with no memory limit.

==Table locks: SELECT = ACCESS SHARE. INSERT, UPDATE, DELETE = ROW EXCLUSIVE. These two never block each other. Most ALTER TABLE, DROP, TRUNCATE, VACUUM FULL = ACCESS EXCLUSIVE: it blocks everything, even SELECT.== CREATE INDEX takes SHARE (blocks writes); CREATE INDEX CONCURRENTLY does not, but cannot run inside BEGIN.

==The lock queue: a waiting ACCESS EXCLUSIVE request blocks every NEW request behind it, even a plain SELECT. One idle transaction that once read the table + one ALTER TABLE = the table stops.==

==Fix: SET lock_timeout = '2s' before DDL, and retry. The ALTER gives up (55P03) instead of blocking everyone.== Set lock_timeout lower than statement_timeout, or it never fires. idle_in_transaction_session_timeout and transaction_timeout (PG 17+) end forgotten transactions.

## CONTRAST
title: 2PL vs MVCC reads
2PL (textbook, and SQL Server when snapshot isolation is off): a read takes a shared lock, so readers and writers block each other. Postgres (and MySQL InnoDB for plain SELECT): a read takes only ACCESS SHARE on the table and no row lock, so readers and writers never block each other; only writer vs writer (and DDL) wait.

## REAL WORK
- Before every migration: SET lock_timeout = '2s', with a retry loop in the migration tool. Never run DDL while long transactions are open.
- Find blockers: SELECT pid, pg_blocking_pids(pid), wait_event_type, query FROM pg_stat_activity WHERE wait_event_type = 'Lock'.
- Safe schema changes: CREATE INDEX CONCURRENTLY; ADD FOREIGN KEY ... NOT VALID, then VALIDATE CONSTRAINT. ALTER COLUMN TYPE rewrites the table under ACCESS EXCLUSIVE.
- Short transactions = short lock time. Do not hold a transaction open across user think time or network calls.

## PREDICT
q: A: BEGIN; UPDATE row 1. Which locks appear in pg_locks for A? Is there one for the row?
a: RowExclusiveLock on bank and bank_pkey, ExclusiveLock on A's transaction ID (plus a virtualxid, and an AccessShareLock on pg_locks from the query itself). No row lock: B sees xmax = A's xid in the row.
q: B and then C update row 1 and wait. A then runs another SELECT. What do B and C wait on? Is B released?
a: B: "Lock: transactionid" (A's). C: "Lock: tuple", behind B. Nobody is released until A's COMMIT.
q: A read bank in an open transaction. B: ALTER TABLE bank ADD COLUMN. C: SELECT count(*) FROM bank. Who runs?
a: Neither B nor C. B waits for A (AccessExclusiveLock not granted), and C waits for B (its AccessShareLock waits behind B's queued request).
q: The same, but B first runs SET lock_timeout = '1s'.
a: After 1 s B fails ("canceling statement due to lock timeout", 55P03). C's SELECT count(*) then runs and returns 2 (the table has 2 rows).

## DIAGRAM
Left: the 2PL lock-count curve (growing, lock point, shrinking) for basic and strict/rigorous 2PL. Right: the lock queue on table bank in arrival order: 1. A holds ACCESS SHARE (idle); 2. B's ACCESS EXCLUSIVE waits; 3. C's ACCESS SHARE waits behind B. Then the lock_timeout fix.

## MEME
template: skeleton
above: SELECT * FROM orders, waiting behind an ALTER TABLE, which waits behind one "idle in transaction" session

## RECALL
- State the two phases of 2PL. Why does it give a serializable order, and what else does it need to stop phantoms?
- Basic vs strict vs rigorous vs conservative 2PL: what does each change, and which one avoids deadlocks?
- Postgres keeps its locks until COMMIT. Why is it still not serializable without SSI?
- Two-phase locking vs two-phase commit: what is each one?
- Where does Postgres store a row lock, and what do the first and the later waiters wait on?
- Which table lock does SELECT take? UPDATE? ALTER TABLE? CREATE INDEX?
- Explain how one ALTER TABLE can stop every SELECT on a table. What is the fix?
- The skeleton meme: who is the skeleton waiting for, exactly?

# TOPIC 4.5 | deadlocks | Deadlocks | PRACTICAL
why_label: "ERROR: deadlock detected" appears in real logs. The cause is almost always two code paths that lock rows in different orders.
hook: Two plain UPDATE statements, no explicit locks, no bugs in either one. Can they deadlock?
lab: 4.5-deadlocks.sql

## MYTH
myth: Deadlocks need explicit LOCK statements.
reality: Two transfers in opposite directions (A: row 1 then 2; B: row 2 then 1) deadlocked in the lab with plain UPDATEs.
myth: A deadlock freezes the database until someone intervenes.
reality: Postgres checks for a cycle after deadlock_timeout (1 s) and aborts one transaction with 40P01. In the lab A's UPDATE returned after 0.7 s, and B got "deadlock detected".

## EXPLAIN
==A deadlock needs all four Coffman conditions: mutual exclusion, hold and wait, no preemption, and circular wait. Break any one and no deadlock can form.==

==Postgres detects, it does not prevent. After 1 s of waiting (deadlock_timeout), the waiter searches the wait-for graph. If it finds a cycle, it aborts its OWN transaction with 40P01; the others continue.== Usually that is the one that waited longest (in the lab, B). Postgres does not choose by cost, so do not rely on which side loses. The 1 s delay exists because most waits end on their own and the search is expensive.

==The victim's whole transaction is rolled back. The app must catch 40P01 and retry the transaction, like 40001.==

==The main fix is one lock order for everyone: SELECT ... WHERE id IN (...) ORDER BY id FOR UPDATE at the start of the transaction.== An UPDATE has no ORDER BY: it locks rows in scan order, not in your IN order, so lock with a SELECT first. In the lab the ordered version simply waited, with no deadlock.

Other fixes: keep transactions short; lock the parent row first; NOWAIT, SKIP LOCKED and pg_try_advisory_lock never wait for that row or key, so they cannot close a cycle there (they can still wait for a table lock). Retrying instantly can cause a livelock (both retry, collide again, forever): wait a random time first.

Postgres sees only cycles between its own locks. A request that holds a row lock and then waits for a second pool connection, or for an HTTP call to a service that needs the same row, is an app-level deadlock: nothing detects it. Only timeouts break it.

## CONTRAST
title: Deadlock vs lock wait
Lock wait: B waits for A; A will finish; B continues. In pg_stat_activity: a chain in pg_blocking_pids, as long as the holder runs. Deadlock: A waits for B AND B waits for A; neither can finish. It ends by itself after about 1 s with 40P01, and the server log has both queries. Fix the ORDER of locking.

## REAL WORK
- Lock multiple rows in one statement with ORDER BY (the primary key) FOR UPDATE.
- Retry 40P01 and 40001 in the same retry wrapper, with a cap and jitter.
- Monitor pg_stat_database.deadlocks; turn on log_lock_waits (off by default) to see long lock waits in the log.
- The client error says "See server log for query details": only the server log has the other side's query.

## PREDICT
q: A updates row 1, B updates row 2, B then updates row 1, A then updates row 2. What happens?
a: B: "deadlock detected" (40P01), with DETAIL "Process X waits for ShareLock on transaction T; blocked by process Y" for both (a row-lock waiter waits on the holder's transaction ID, 4.4). A continues: alice 90, bob 110.
q: How long did A's second UPDATE wait?
a: 0.7 s: B started waiting 0.3 s earlier, so B's 1 s timer ran the check first.
q: Both transactions first run SELECT ... WHERE id IN (1, 2) ORDER BY id FOR UPDATE. Deadlock?
a: No. B waits for A, then continues. Both transfers run, one after the other: alice 90 - 10 + 20 = 100, bob 110 + 10 - 20 = 100.

## DIAGRAM
The wait-for graph: A -> (waits for) -> B -> A, a red cycle; the 1 s deadlock_timeout; "the checker aborts itself: 40P01". Beside it, the same two transactions with ordered locking: no cycle. Below, the four Coffman conditions as four pillars, each with what breaks it.

## MEME
template: spiderman
left: A (holds row 1): YOU release row 2 first!
right: B (holds row 2): no, YOU release row 1 first!

## RECALL
- Name the four Coffman conditions. Which one does "lock in a consistent order" break?
- How does Postgres detect a deadlock, which transaction gets aborted, and why does it wait 1 s first?
- What does the victim's application receive, and what must it do?
- Show how two plain UPDATEs can deadlock. Why is the fix a SELECT ... FOR UPDATE and not an UPDATE?
- Why can SKIP LOCKED and pg_try_advisory_lock not close a deadlock cycle on a row or key?
- Deadlock vs a plain lock wait: how do you tell them apart in practice?
- What kind of deadlock can Postgres NOT detect?
- The Spider-Man meme: which arrow in the wait-for graph is each pointing finger?

# TOPIC 4.6 | select-for-update-skip-locked | SELECT FOR UPDATE, NOWAIT and SKIP LOCKED | PRACTICAL
why_label: FOR UPDATE fixes the lost update, and FOR UPDATE SKIP LOCKED turns a plain table into a job queue: both are everyday backend patterns.
hook: Ten workers poll a jobs table for "the oldest queued job" with SELECT ... FOR UPDATE. How many of them work at the same time?
lab: 4.6-select-for-update-skip-locked.sql

## MYTH
myth: SKIP LOCKED is a free speed-up for any locking query.
reality: It returns an INCOMPLETE result. In the lab a count with SKIP LOCKED said 16 queued jobs while 17 existed: no error, just a wrong number.
myth: A plain SELECT inside BEGIN reserves the rows it read.
reality: A plain SELECT locks nothing (MVCC). Only FOR UPDATE / FOR SHARE turns a read into "read and reserve".

## EXPLAIN
==SELECT ... FOR UPDATE locks every returned row until COMMIT. Rule: if the value you write depends on a value you read, lock the read.== In the lab B waited at its READ, then read 70 (not 100); final balance 20, correct. At REPEATABLE READ, FOR UPDATE on a row changed after your snapshot fails with 40001: it is a READ COMMITTED tool.

==Three contention policies: wait (default: you need THIS row), NOWAIT (fail at once, 55P03), SKIP LOCKED (take the next free row: you need A row).== NOWAIT and SKIP LOCKED apply to row locks only; the table lock is still waited for (e.g. behind an ALTER TABLE).

==Job queue: SELECT ... WHERE status = 'queued' ORDER BY id LIMIT n FOR UPDATE SKIP LOCKED. Each worker skips jobs others hold, so workers never wait for each other's jobs.== In the lab, without SKIP LOCKED B waited for job 1; with it, B got job 2 at once. For the hook: without SKIP LOCKED, 1 of 10 workers works at a time; with it, all 10.

==Claim in one statement: WITH c AS (SELECT ... FOR UPDATE SKIP LOCKED) UPDATE ... SET status = 'running' ... RETURNING. The lock gives mutual exclusion; the status column keeps the claim after COMMIT.== The lock clause must be INSIDE the WITH query: that SELECT is where the rows are chosen, and an outer FOR UPDATE never reaches into a WITH. A crashed worker leaves 'running' rows: add started_at and a job that resets old claims.

==Row locks, weakest to strongest: KEY SHARE < SHARE < NO KEY UPDATE < UPDATE. FK check = KEY SHARE. An UPDATE of non-key columns = NO KEY UPDATE; these two do not conflict. DELETE and an UPDATE of a key column (one an FK can use) = FOR UPDATE, which conflicts with all four.== In the lab, while A updated the parent's name, B's child insert took 0.8 ms; while A deleted the parent or changed its id, B's insert waited.

A queue table churns: every claim and finish is an UPDATE. Add a partial index WHERE status = 'queued', tune autovacuum on it, and delete finished jobs. FOR UPDATE writes the lock into the row (xmax): it dirties the page and writes WAL, with no limit on locked rows. It is not allowed with GROUP BY, DISTINCT, aggregates or UNION.

## CONTRAST
title: Wait vs NOWAIT vs SKIP LOCKED
Wait: correct for "this account", "this seat"; can queue and deadlock. NOWAIT: correct for "this row, but fail fast" (tell the user "try again"). SKIP LOCKED: correct only when ANY row will do (queues, work distribution); wrong for totals, checks and "this row" lookups.

## REAL WORK
- Read-modify-write on money, stock or seats: SELECT ... FOR UPDATE, or better an atomic UPDATE (4.8).
- Background jobs in Postgres (as Solid Queue, Oban, pg-boss, graphile-worker do): FOR UPDATE SKIP LOCKED with a status column, a batch LIMIT, and LISTEN/NOTIFY to wake workers instead of tight polling.
- Lock several rows with ORDER BY to avoid deadlocks (4.5).
- Never hold FOR UPDATE across a slow network call (payment API): the row stays locked for the call's full time.

## PREDICT
q: The 4.3 lost-update race, but both read with FOR UPDATE. Where does B wait, and what does it read?
a: B waits at its SELECT ... FOR UPDATE, then reads 70. Final balance 20: nothing lost.
q: A holds row 1. B runs SELECT ... FOR UPDATE NOWAIT on it.
a: ERROR at once: "could not obtain lock on row in relation bank" (55P03).
q: A holds job 1. B asks for the oldest queued job with FOR UPDATE; then with FOR UPDATE SKIP LOCKED.
a: FOR UPDATE: B waits for A. SKIP LOCKED: B gets job 2 at once.
q: A changes parent 1's NAME. B inserts a child of parent 1. Does B wait? And if A deletes parent 2, or changes parent 3's id?
a: Name change: no wait (0.8 ms). Delete or id change: B waits until A ends. After A's ROLLBACK the insert succeeds; after a COMMIT of the delete it would fail with 23503.

## DIAGRAM
A jobs table with rows 1..6: worker A holds 1, worker B bounces off 1 and takes 2, worker C bounces off 1 and 2 and takes 3; without SKIP LOCKED all three stack behind job 1. Below, the 4 x 4 row-lock conflict staircase (FOR KEY SHARE .. FOR UPDATE) with "FK check", "UPDATE of non-key columns" and "DELETE, key UPDATE" marked.

## MEME
template: batman
robin: All 10 workers: SELECT the oldest job FOR UPDATE!
batman: FOR UPDATE SKIP LOCKED

## RECALL
- When must a read be locked? Give the rule in one sentence.
- Wait vs NOWAIT vs SKIP LOCKED: when is each correct?
- Write the one-statement job-claim query. Why must the lock clause be inside the WITH?
- Why does a queue need a status column when it already has row locks?
- Why is SKIP LOCKED wrong for a count or a balance check?
- Why does inserting a child row not block on a parent whose name is updated, but block on a parent being deleted or re-keyed?
- Why do SKIP LOCKED workers never wait for each other's jobs? What CAN they still wait for?
- The Batman meme: what is wrong with Robin's plan?

# TOPIC 4.7 | advisory-locks | Advisory Locks | PRACTICAL
why_label: A cron job on three servers, a one-at-a-time migration, a per-user critical section: mutual exclusion when there is no row to lock.
hook: A nightly invoice job runs on 3 app servers for redundancy. Every customer gets 3 invoices. There is no "invoice run" row to lock. What do you lock?
lab: 4.7-advisory-locks.sql

## MYTH
myth: An advisory lock protects the data it is named after.
reality: It protects NOTHING by itself. Postgres only answers "does anyone hold key 9001?". Code that never asks (or asks for 9002) runs freely: in the lab B got 9002 while A held 9001. The bug is in the code that does not ask.
myth: ROLLBACK releases every lock.
reality: Not a SESSION-level advisory lock. In the lab it was still held after ROLLBACK; only pg_advisory_unlock or disconnecting releases it.

## EXPLAIN
==An advisory lock is a lock on a number that your application chooses. The database enforces nothing: it only coordinates code that asks for the same number.==

==Cron singleton: BEGIN; SELECT pg_try_advisory_xact_lock(9001); run the job; COMMIT. true = run it, false = another server has it: skip.== In the lab: A true, B false; after A's COMMIT, B true.

==The trap: in autocommit (most drivers and ORMs by default), a _xact_ lock ends with that one statement. In the lab B got true, and a moment later nobody held the lock. The job must run inside the same transaction.==

==Mutual exclusion is not "run once": if server 1 finishes at 02:00:03 and server 3 starts at 02:00:05, server 3 gets the lock and runs the job again. Record each run in a table with UNIQUE (job, run_date).==

==_xact_ lock: ends at COMMIT or ROLLBACK (the safe default). Session lock: survives ROLLBACK, stacks (lock twice = unlock twice), ends only with pg_advisory_unlock or disconnect. Behind PgBouncer in transaction mode a session lock leaks to the next client.== An _xact_ lock makes the whole job one transaction: for an hour-long job use a session lock on a direct connection, and unlock in a finally block.

pg_try_... never waits: use it when the others should SKIP. pg_advisory_lock waits like a row lock and CAN deadlock. Keys: one bigint, or two ints (classifier, id), e.g. (1, user_id); the two key spaces never collide. Prefer fixed constants in one file (hashtext() is internal and can collide). Never call a lock function in a query with LIMIT: it may lock more keys than it returns. The only debugging view is pg_locks WHERE locktype = 'advisory'.

## CONTRAST
title: Advisory lock vs a "locks" table with FOR UPDATE
A locks table: real rows with readable names, but every lock writes a row version (bloat), and a crashed holder can leave a stale row. Advisory lock: no table, no bloat, released automatically when the connection dies; but it is only a number, invisible in the schema.

## REAL WORK
- One-at-a-time jobs (cron on many servers): BEGIN, pg_try_advisory_xact_lock, skip if false, run the job, COMMIT; plus a "runs" table with a UNIQUE key, so a late server does not run it twice.
- Rails and Flyway use advisory locks for their schema migrations.
- A per-entity critical section across several tables: pg_advisory_xact_lock(<classifier>, <entity id>).
- Debug: SELECT pid, classid, objid, objsubid, granted FROM pg_locks WHERE locktype = 'advisory'.

## PREDICT
q: A holds pg_try_advisory_xact_lock(9001) inside BEGIN. B tries 9001, then 9002 (autocommit). Does B still hold 9002 afterwards?
a: 9001: false. 9002: true, but pg_locks then shows 0 holders: B's autocommit transaction already ended. After A's COMMIT, B gets 9001.
q: BEGIN; SELECT pg_advisory_lock(42); ROLLBACK. Still held? Then unlock twice.
a: Still held. First unlock: true. Second: false, with "WARNING: you don't own a lock of type ExclusiveLock".
q: A locks key 7 twice (session) and unlocks once. Can B get key 7?
a: No (false). After the second unlock: yes.
q: A holds the two-int key (1, 1). B tries the single bigint key with the same bits. Does B get it?
a: Yes (true). Two-int keys and bigint keys are separate key spaces.

## DIAGRAM
Three app servers at 02:00 calling pg_try_advisory_xact_lock(9001): one gets true (runs), two get false (skip); a fourth script that never asks runs anyway. Below, a timeline for session vs xact scope: BEGIN, lock, ROLLBACK: the xact lock ends, the session lock stays until disconnect.

## MEME
template: dwsign
sign: advisory lock 9001 held: nightly invoice run in progress
who: a new cron script (never asks for 9001)

## RECALL
- What exactly does an advisory lock protect?
- Write the cron-singleton pattern. Why pg_try_ and not pg_advisory_lock?
- Why does pg_try_advisory_xact_lock in autocommit protect nothing?
- Why is "only one server at a time" not "the job runs once"? What fixes that?
- Session vs transaction scope: which survives ROLLBACK, which stacks, and which is safe behind PgBouncer?
- How should you choose keys, and how do you see who holds them?
- The DW meme: why does the sign not stop her, and whose bug is that?

# TOPIC 4.8 | optimistic-vs-pessimistic-locking | Optimistic vs Pessimistic Locking | PRACTICAL
why_label: Every "edit form", checkout and counter in an app picks one of these, often by accident. The right choice depends on conflict rate and how long the read-to-write gap is.
hook: A user opens an edit form, goes for coffee, and clicks Save 11 minutes later. Someone else saved in between. How do you stop the first user from silently overwriting the second?
lab: 4.8-optimistic-vs-pessimistic.sql

## MYTH
myth: Optimistic locking takes no locks, so it costs nothing.
reality: Under contention it throws work away. In the lab benchmark (16 clients, one hot row) the version-column version made 43,574 attempts and only 2,851 writes succeeded (6.5%). The other 93% were UPDATE 0: no error anywhere.
myth: Pessimistic locking is slow.
reality: What is slow is holding the lock while you do something slow. With 1 ms of "think time" under the lock: 477 tps. The same FOR UPDATE with nothing slow inside: 9,810 tps.

## EXPLAIN
==Pessimistic: lock first (SELECT ... FOR UPDATE), then read, compute, write. Conflicts become a queue. Costs: waiting, held connections, deadlocks. Keep the time between the lock and COMMIT near zero.==

==Optimistic: read the row and its version. Write only if the version did not change: UPDATE ... SET ..., version = version + 1 WHERE id = $1 AND version = $2. UPDATE 1 = success. UPDATE 0 = someone else won: re-read and retry.== The rowcount check IS the concurrency control. JPA @Version and SQLAlchemy version_id_col do this for you. Every write path must check the version: one admin script that does not, silently overwrites.

==Under READ COMMITTED the loser is SILENT ("UPDATE 0", after waiting for the winner and re-checking its WHERE). Under REPEATABLE READ the loser gets 40001 and must restart from BEGIN.== Both happened in the lab.

==Best of all: no read. UPDATE ... SET balance = balance - 30 WHERE id = 2 AND balance >= 30. Check and write are one statement: no race and no retry (at READ COMMITTED). 0 rows = "insufficient funds".== In the benchmark: 14,452 tps.

==Choosing: a human in the gap -> optimistic. Fits one statement -> atomic UPDATE. Hot row or costly redo -> pessimistic. Otherwise (rare conflicts, cheap retries, most CRUD) -> optimistic.== If users must not lose their edits, use an app-level lease instead (locked_by, locked_until: "Alice is editing").

Pitfalls: a timestamp is a bad version (now() is the transaction start time, clocks go back, and JSON round trips lose microseconds); a version column protects one ROW, not a rule across rows (write skew, 4.3); retries need a cap, jitter and idempotent side effects. UPDATE ... RETURNING gives you the new version in the same round trip.

## CONTRAST
title: Pessimistic vs optimistic
Pessimistic: assumes a conflict, pays the lock on every access, nothing to redo; fails by blocking, deadlocks and pool exhaustion. Optimistic: assumes no conflict, pays nothing on success, redoes the work on conflict; fails by retry storms and starvation. No slow-query log shows it: each attempt is fast, and UPDATE 0 is not an error (pg_stat_statements: rows far below calls).

## REAL WORK
- Edit forms and REST PUTs: a version column (or an ETag with If-Match), and "someone else changed this" on 0 rows.
- Counters, stock, balances: an atomic UPDATE with the condition in the WHERE. Django F(), SQLAlchemy column expressions.
- Hot rows under contention (flash sale): atomic, or pessimistic with nothing slow inside the lock; count optimistic misses in your metrics.
- Never hold FOR UPDATE across a network call; never put a payment call inside a retried block without an idempotency key.

## PREDICT
q: A and B both read alice at version 1. B saves first (WHERE version = 1). Then A saves with the same WHERE.
a: B: UPDATE 1. A: UPDATE 0. Row now balance 50, version 2. A must re-read and retry.
q: A and B send the same version-checked UPDATE at the same moment, READ COMMITTED. And at REPEATABLE READ?
a: READ COMMITTED: B waits, then "UPDATE 0", no error. REPEATABLE READ: "could not serialize access due to concurrent update".
q: Four times: UPDATE bank SET balance = balance - 30 WHERE id = 2 AND balance >= 30 (bob has 100).
a: UPDATE 1, 1, 1, then UPDATE 0. Bob has 10.
q: 16 clients, one row, 5 s: read, think 1 ms, write. Transactions per second for each style?
a: Pessimistic 477 (9,810 without the think time). Optimistic at REPEATABLE READ 547, with 38,010 retries (each an ERROR in the log). Version column: 2,851 real writes out of 43,574 attempts. Atomic UPDATE 14,452.

## DIAGRAM
Side by side time lines. Pessimistic: A locks, B queues behind the lock, then reads the new value. Optimistic: A and B both read version 7; A writes version 8; B's "WHERE version = 7" matches 0 rows -> retry. Below, the benchmark bars (1 ms think time). Then the decision list.

## MEME
template: bellcurve
low: SET n = n - 1\nWHERE n > 0
mid: version column + retry loop with jitter + FOR UPDATE + SERIALIZABLE + idempotency keys
high: SET n = n - 1\nWHERE n > 0

## RECALL
- Describe pessimistic and optimistic locking in one sentence each. What does each cost on success and on conflict?
- Write the optimistic UPDATE. What must the app check afterwards?
- Why is the READ COMMITTED loser silent, and why does the REPEATABLE READ loser get 40001?
- When is an atomic UPDATE better than both? Write one with a condition.
- Human in the loop, hot row, rare conflicts: which technique for each?
- What made the pessimistic benchmark slow: the lock, or what happened while it was held?
- Why would no slow-query log show the optimistic problem, and where would you see it?
- The bell curve meme: why do the two ends agree?
