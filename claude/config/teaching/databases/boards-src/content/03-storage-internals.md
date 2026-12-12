# SECTION 3 | Storage Internals
board: 03 - Storage Internals
subtitle: What a table physically is, why a row never changes in place, who cleans up, how a commit survives a crash, and where pages live in memory.
- tuple = one physical version of a row on a page. One logical row can have several tuples (3.2).
- TID / ctid / t_ctid = TID is an address (page, slot). ctid is the hidden column that shows a row's TID. t_ctid is a TID inside a tuple header that points to the newer version.
- fork = an extra file next to the table: _fsm (free space map), _vm (visibility map).
- xid = a 32-bit transaction ID. Every transaction that writes gets the next one.
- snapshot = a picture of which transactions had finished when it was taken. Written xmin:xmax:list, e.g. 100:104:100,102 (3.2).
- xmin / xmax (two meanings!) = on a TUPLE: the xid that created / deleted it. On a SNAPSHOT: the oldest xid still running / the first xid not yet assigned.
- dead tuple = a version that a committed transaction deleted or replaced. VACUUM may remove it only when no open snapshot can still see it.
- commit log (clog) = a small array (folder pg_xact): for each xid, IN PROGRESS, COMMITTED or ABORTED.
- relfilenode = the file name of a table on disk. It changes when the table is rewritten.
- fillfactor = how full INSERT may fill a page (default 100%). Less leaves room for updates.
- WAL = write-ahead log: every change is appended here before the data file changes (3.4).
- VACUUM = the cleanup that removes dead tuples so their space can be reused (3.3).
- ACCESS EXCLUSIVE lock = the strongest table lock: it blocks even SELECT.
- dirty page = a page changed in memory but not yet written to its data file.
- fsync = ask the OS to push written data all the way to the disk. The slow, safe step.
- LSN = Log Sequence Number: a byte position in the WAL stream. Only goes up.
- checkpoint = a background pass that writes every page that was dirty at its start. Recovery can then start from its start point (the redo point).
- backend = the server process that serves one client connection.

# TOPIC 3.1 | heap-storage-layout | How a Table Is Stored: Heap Files, Pages, Slots | PRACTICAL
why_label: It decides TRUNCATE vs DELETE, why SELECT * on wide columns is slow, and why ctid is not an ID.
hook: A table has 1M rows. Where is row 500000 physically? Give an answer that a program could follow.
lab: 3.1-heap-storage-layout.sql

## MYTH
myth: A row has a fixed place, so ctid can serve as a row ID.
reality: ctid = (page, slot) is where the CURRENT version sits. An UPDATE writes a new version with a new ctid ((0,2) -> (0,4) in the lab), and VACUUM FULL or CLUSTER move every row. Use it only inside one statement.
myth: TRUNCATE is a fast DELETE.
reality: TRUNCATE does not touch rows at all: it creates an empty new file and switches the table to it. O(1) in rows, no dead rows, and ROLLBACK works (the old file is deleted only at COMMIT). But it is not MVCC-safe: an older snapshot sees the table empty after it commits.

## EXPLAIN
==A table (the heap) is a file cut into 8 KB pages. Postgres always reads and writes whole pages.== The file lives at base/<database oid>/<relfilenode>, split into 1 GB segments, with two forks: _fsm (which pages have room) and _vm (visibility map, 2.5).

A page = a 24-byte header, then an array of 4-byte slots (line pointers) growing forward, and the tuples growing backward from the end. Free space is the gap. In the lab, 3 small rows: slots end at byte 24 + 3 x 4 = 36, tuples start at byte 8072, free space = 8,036 bytes.

==A row's address is TID = (page, slot). An index points at the SLOT, the slot points at the tuple's bytes.== This lets Postgres move tuples inside a page (to compact free space) without touching any index.

==Every tuple header carries xmin (the transaction that created it), xmax (the one that deleted it, or only locked it with FOR UPDATE) and t_ctid (a pointer to its newer version).== That is why row versions (3.2) live physically in the table.

Rewrite operations (TRUNCATE, VACUUM FULL, CLUSTER, some ALTER TABLE) build a new file and switch the table's relfilenode to it. That is why TRUNCATE is instant and why VACUUM FULL needs space for a second copy.

==TOAST: when a row is bigger than about 2 KB, Postgres compresses its widest values and, if the row is still too big, moves them out of line into the table's TOAST table.== A row never spans two pages. A moved value is read only when that column is selected: SELECT * pays for it, SELECT id does not.

A page is 8 KB but a disk sector is 512 B or 4 KB, so a crash can leave a page half-written (a torn page). Full-page writes in the WAL (3.4) repair it.

## CONTRAST
title: TRUNCATE vs DELETE
TRUNCATE: new empty file, O(1), no dead rows, takes an ACCESS EXCLUSIVE lock (waits for every running query on the table and blocks all new ones), no row triggers, no WHERE. DELETE: marks each row dead (O(n)), WAL for every row, dead rows until VACUUM, fires row triggers, can have a WHERE.

## REAL WORK
- Emptying a big table (staging, test data): TRUNCATE, not DELETE. On a live table, remember its ACCESS EXCLUSIVE lock: it can queue every query behind it.
- On tables with big text/jsonb columns, list the columns you need: SELECT * reads the TOAST table too.
- Never store or send ctid as a row ID. Inside one statement it is fine (the dedup trick in 1.6).
- Rows per page decides how many pages a scan reads: narrow rows = fewer pages. Column order matters too: (bigint, int, bigint) wastes 4 bytes of alignment padding per row that (bigint, bigint, int) does not.

## PREDICT
q: Find row txn_id = 500000 in the 1M-row transactions table. Which bytes does Postgres read?
a: You cannot compute the place from 500000. The primary-key index gives TID (5194, 10). Page 5194 starts at byte 5194 x 8192 = 42,549,248 of file base/26524/26911. Slot 10 says: the tuple starts at byte 7384 of the page and is 80 bytes long.
q: How big is the transactions file, and how many pages is that?
a: 81 MB = 10,389 pages of 8 KB (plus a 40 kB free space map and an 8 kB visibility map). Page 0 holds 97 rows.
q: Update row 2 of a 3-row table. How many tuples are on the page afterwards, and what is row 2's ctid?
a: 4 tuples. The old one (slot 2) got t_xmax set and t_ctid -> (0,4); row 2's ctid changed from (0,2) to (0,4).
q: TRUNCATE a table. Is it the same file afterwards?
a: No: the file name changed (a new relfilenode).
q: Two 12,800-character values: one repetitive, one random. Where are they stored?
a: The repetitive one compresses to 156 bytes inside the row. The random one is moved out of line: the TOAST table grows to 16 kB.

## DIAGRAM
One 8 KB page: header, slot array growing forward, tuples growing backward, the free-space hole between; an index entry pointing at slot 2; slot 2 pointing at the bytes. Then UPDATE: the old tuple with xmax and a t_ctid arrow to the new tuple in slot 4.

## MEME
template: buffdoge
buff: TRUNCATE: swap in an empty file. O(1). Done.
cheems: DELETE FROM big_table: 10M rows marked dead one by one, 10M WAL records, file still the same size. pls VACUUM me

## RECALL
- What is a heap file made of, and what is the unit Postgres reads and writes?
- Draw one page: where do the slots grow, where do the tuples grow, where is the free space?
- What is a TID? Does an index point at the tuple's bytes or at the slot, and why?
- Walk it: from "txn_id = 500000" to the exact bytes on disk.
- Why is ctid not a stable row ID? Give two things that change it.
- Why is TRUNCATE O(1) while DELETE is O(n)? What does TRUNCATE cost instead?
- What is TOAST, and why does SELECT * cost more on a table with big text columns?
- What is a torn page?
- The doge meme: what exactly does DELETE leave behind that TRUNCATE does not?

# TOPIC 3.2 | mvcc | MVCC: Row Versions, Snapshots, Hint Bits, HOT | PRACTICAL
why_label: It explains why readers never wait for writers, why UPDATE is expensive, and why one idle transaction hurts the whole database.
hook: Session A is reading account 1 inside a transaction. Session B updates account 1 and commits. Does B wait? What does A's next SELECT show?
lab: 3.2-mvcc.sql

## MYTH
myth: UPDATE changes the row in place.
reality: UPDATE = mark the old version dead (xmax) + insert a new version. In the lab, row 7 moved from (0,7) to (0,51), and the old version stayed on the page.
myth: A SELECT never writes anything.
reality: The first read after a bulk insert sets "hint bits" in each tuple header, which dirties the page. In the lab the first SELECT dirtied 1,667 of 1,728 pages and wrote 13.7 MB of WAL; the second dirtied none.

## EXPLAIN
MVCC = keep several versions of each row, each stamped xmin (created by) and xmax (deleted by). ==A reader sees the version its snapshot allows: readers never block writers, writers never block readers. Two writers on the SAME row still wait.==

==UPDATE = DELETE + INSERT: the old version gets xmax = my xid and t_ctid -> the new version; the new version gets xmin = my xid.== DELETE only writes xmax: the bytes stay.

==Snapshot xmin:xmax:list. Below xmin: finished. xmax and above: not yet started. In the list: running. A listed transaction stays invisible for the WHOLE snapshot, even if it commits a microsecond later.== "Finished" means committed OR aborted: the clog says which.

==Visible = xmin committed before my snapshot AND (xmax empty OR xmax not committed before my snapshot).==

READ COMMITTED takes a new snapshot for every statement. REPEATABLE READ and SERIALIZABLE take one snapshot at the first statement and keep it. So when a row changes under you, READ COMMITTED re-checks it and continues, but REPEATABLE READ fails with 40001. SERIALIZABLE adds conflict checks on top (Section 4).

Hint bits: the first reader looks each xid up in the clog and caches "committed" in the tuple header. That dirties the page, so it is written later. ==Postgres 18 turns data checksums ON by default: then the first hint-bit change to a page after a checkpoint also writes a full-page image to the WAL. A plain SELECT can write megabytes of WAL.==

==HOT update (Heap-Only Tuple): if no column used by any index changes AND the new version fits on the same page, no index gets a new entry; the old slot leads to the new version.== Expression-index and partial-index columns count; BRIN columns do not. Lower fillfactor leaves room. A bonus: any query (even a SELECT) can prune old HOT versions inside the page without VACUUM.

==VACUUM may remove a dead version only if it is older than the OLDEST snapshot still open in the database (the xmin horizon). One transaction left open for hours blocks cleanup in every table of that database.== (3.3.)

## CONTRAST
title: MVCC vs locking (2PL)
MVCC: readers see an older version instead of waiting; old versions pile up and need VACUUM. Classic two-phase locking: a reader locks the row and a writer waits (or the other way round); no old versions, but more waiting. Postgres uses MVCC for reads and row locks only between writers.

## REAL WORK
- Long reports never block the app's row writes, and the app never blocks the report. But the report holds back VACUUM for as long as it runs.
- Every UPDATE creates a dead version: update-heavy tables need VACUUM; indexing a frequently updated column kills HOT.
- After a big data load, run VACUUM (ANALYZE): it sets hint bits, the visibility map and statistics in one pass, before your users' queries have to.
- Watch for "idle in transaction" sessions: they stop cleanup in their whole database.

## PREDICT
q: A reads account 1 inside a transaction. B updates it to 1 and commits. Did B wait? What does A's next SELECT show?
a: B did not wait (0.6 ms). READ COMMITTED: A now sees 1 (a new snapshot per statement). REPEATABLE READ: A still sees 10000.
q: Snapshot 100:104:100,102. Which of xids 99, 100, 101, 102, 103, 104 can you see?
a: 99, 101, 103, if they committed (the clog decides). 100 and 102: never, they were running. 104: never, it had not started.
q: Update row 7. What are the new version's xmin and ctid, and what happened to the old one?
a: New: xmin = the updating transaction (72958), ctid (0,51). Old at (0,7): t_xmax = 72958, t_ctid -> (0,51), still on the page.
q: CHECKPOINT, then a plain SELECT count(*) over 200k freshly inserted rows. Does it write anything? And the second one?
a: First: dirtied 1,667 of 1,728 pages, and 1,667 full-page images = 13.7 MB of WAL (112 ms). Second: nothing (7 ms).
q: 10 updates of the unindexed balance, then 10 updates of the indexed id. How many HOT?
a: 10 of 10, then 0 of 10.

## DIAGRAM
A timeline of two transactions: B's UPDATE creates version 2 while A's snapshot keeps reading version 1; both versions on the page with xmin/xmax stamps and the t_ctid arrow. A snapshot on a number line. Below, a HOT chain: index -> slot -> new version on the same page, no new index entry.

## MEME
template: changemymind
sign: In Postgres, UPDATE is just DELETE + INSERT

## RECALL
- What do xmin and xmax on a tuple mean? And on a snapshot?
- Under MVCC, who waits for whom: reader vs writer, writer vs writer on the same row?
- What physically happens on UPDATE? Name the header fields that change on the old and new versions.
- Read snapshot 100:104:100,102. Which transactions are visible?
- A transaction in the in-progress list commits one microsecond later. Does your snapshot see it now?
- When does each isolation level take its snapshot, and what happens when you UPDATE a row that another transaction changed and committed?
- Why can a plain SELECT write to disk, and in Postgres 18 also to the WAL?
- What are the two conditions for a HOT update, and what does it save?
- Why does one transaction left open for hours stop cleanup in unrelated tables?
- The Change My Mind meme: why is the sign (almost) right?

# TOPIC 3.3 | table-bloat-and-autovacuum | Bloat, VACUUM and Autovacuum | PRACTICAL
why_label: Bloat, a blocked VACUUM and transaction-ID wraparound are among the most common Postgres production incidents.
hook: You delete 90% of a 25 MB table and run VACUUM. How big is the file now?
lab: 3.3-bloat-and-vacuum.sql

## MYTH
myth: VACUUM gives disk space back to the operating system.
reality: Plain VACUUM makes dead space REUSABLE for new rows. The file stays the same size (25 MB -> 25 MB in the lab). Only VACUUM FULL (or the pg_repack extension) shrinks it (2,496 kB).
myth: Autovacuum is running, so the table cannot bloat.
reality: VACUUM cannot remove any version that the oldest open snapshot might still need. One open transaction keeps every newer dead row alive: "30000 are dead but not yet removable".

## EXPLAIN
Bloat = dead tuples and empty space that a table carries around. Every UPDATE and DELETE creates dead tuples (3.2). A full scan still reads every page: 30,000 live rows cost 3,136 page reads in the lab, 312 after VACUUM FULL.

==Plain VACUUM: dead space becomes reusable, the file does NOT shrink, reads and writes continue.== It records the free space in the free space map and updates the visibility map. Only empty pages at the very end are cut off.

==VACUUM FULL: rewrites the table into a new, compact file. Needs an ACCESS EXCLUSIVE lock (no reads, no writes) and room for a second copy.== In production use pg_repack (only a brief lock).

==A dead tuple is removable only if the transaction that deleted it is older than the xmin horizon (the oldest snapshot still open in this database). Culprits: long queries and sessions idle in transaction, forgotten replication slots, replicas with hot_standby_feedback, old prepared transactions.== Slots and replicas hold back every database.

==xids are 32-bit on a circle: 2^32 = 4.3 billion, so each xid sees 2.1 billion behind it as past and 2.1 billion ahead as future. An unfrozen row older than 2.1 billion xids would flip to "future" and vanish. VACUUM freezes old rows: frozen = always in the past.==

At age 200 million (autovacuum_freeze_max_age) a routine anti-wraparound vacuum starts, even with autovacuum off. 40 million xids before the limit Postgres logs warnings; ==3 million before the limit it refuses every write until a plain VACUUM runs (not VACUUM FULL, no single-user mode).==

==An anti-wraparound autovacuum does NOT cancel itself for DDL. An ALTER TABLE then waits behind it, and every query on the table waits behind the ALTER.== A normal autovacuum steps aside.

==Autovacuum starts at 50 + 20% of the rows dead: 200,050 for a 1M-row table.== Postgres 18 caps this at 100 million. ==Insert-only tables are vacuumed too (1000 + 20% new rows), to set visibility-map bits and freeze.== Postgres 18 counts only the part of the table not frozen yet. Workers: 3; it checks every 60 s; it is throttled (autovacuum_vacuum_cost_limit), so on big tables raise the cost limit, not only the scale factor. Per table: ALTER TABLE t SET (autovacuum_vacuum_scale_factor = 0.02).

## CONTRAST
title: VACUUM vs VACUUM FULL
VACUUM: space becomes reusable inside the file; SHARE UPDATE EXCLUSIVE lock (blocks only other VACUUMs and DDL, SELECT/INSERT/UPDATE continue); run often. VACUUM FULL: file rewritten and shrunk; ACCESS EXCLUSIVE lock (an outage for that table); needs 2x space; emergency only, or pg_repack instead.

## REAL WORK
- Monitor n_dead_tup and last_autovacuum in pg_stat_user_tables; tune autovacuum per table for big, write-heavy tables.
- Set idle_in_transaction_session_timeout (default 0 = off) so forgotten sessions cannot block cleanup.
- Find the blocker: pg_stat_activity (age(backend_xmin), state = 'idle in transaction'), pg_replication_slots, pg_stat_replication.backend_xmin, pg_prepared_xacts. End a stuck session: SELECT pg_terminate_backend(pid).
- Watch age(datfrozenxid): 200 million only starts a routine vacuum. Alert at about 500 million; treat 1 billion as an incident.
- Real outages: Sentry (2015) and Mailchimp's Mandrill (2019) hit xid wraparound: Postgres refused all writes until a very long VACUUM finished.

## PREDICT
q: 25 MB table, DELETE 90% of the rows. Size after the DELETE, and after VACUUM?
a: 25 MB and 25 MB. After DELETE: n_dead_tup = 270,000. After VACUUM: 0 dead tuples, same size.
q: A full scan of the 30,000 remaining rows: how many pages?
a: 3,136 pages. After VACUUM FULL: a new 2,496 kB file and 312 pages.
q: Another session holds a REPEATABLE READ snapshot. You update all 30,000 rows and VACUUM. How many dead tuples are removed?
a: "0 removed, 60000 remain, 30000 are dead but not yet removable" (60,000 = 30,000 new versions + 30,000 old ones the snapshot might need). After that session commits: 30,000 removed.
q: When does autovacuum first vacuum a 1M-row table?
a: After 50 + 0.2 x 1,000,000 = 200,050 dead tuples.

## DIAGRAM
A file of pages: after the DELETE most rows are grey (dead); after VACUUM the same file with white holes (reusable, recorded in the free space map); after VACUUM FULL a small new file. Below, the xmin horizon: a timeline where one old open snapshot pins everything newer as "not yet removable". Beside it, the xid circle with the "frozen" zone.

## MEME
template: thisisfine
left: pg_stat_activity: idle in transaction since Monday. VACUUM: 30000 dead but not yet removable
right: autovacuum: runs every 60 s. This is fine.

## RECALL
- What is bloat, and which statements create it?
- You delete 90% of a table and run VACUUM. Why is the file the same size? What would shrink it, and at what cost?
- What is the xmin horizon, and why does one idle transaction block VACUUM in every table of its database?
- Where do you look to find what is holding the horizon back, and how do you end it?
- What is transaction ID wraparound, why 2.1 billion, and what does freezing do?
- What happens at 200 million, 40 million before the limit, and 3 million before the limit? What is the fix?
- Why can an ALTER TABLE hang behind autovacuum?
- When does autovacuum trigger on a 1M-row table by default? How do you make it trigger sooner on one table?
- Why does autovacuum also visit an insert-only table that has no dead tuples?
- VACUUM vs VACUUM FULL: which one can your app run through, and why?
- This Is Fine: what should the dog do instead of drinking coffee?

# TOPIC 3.4 | write-ahead-log | Write-Ahead Log (WAL): Durability and Crash Recovery | PRACTICAL
why_label: synchronous_commit, checkpoints, WAL volume, backups and replication are all WAL settings you meet in real systems.
hook: A commit returns "OK" and the power fails one millisecond later. The changed data pages were never written to disk. Is the data lost?
lab: 3.4-write-ahead-log.sql

## MYTH
myth: Writing everything twice (WAL + data) must make commits slow.
reality: At COMMIT only the WAL is flushed: one sequential write. The scattered data pages are written later by the checkpointer. Logging first is what makes commits fast.
myth: synchronous_commit = off can corrupt the database.
reality: It can lose the last ~0.6 s of COMMITTED transactions after a crash (up to 3 x wal_writer_delay). It never corrupts: the WAL order still holds, so recovery ends at a consistent earlier point.

## EXPLAIN
==The write-ahead rule: a change is described in the WAL, and the WAL is flushed to disk, BEFORE the changed data page may be written. A COMMIT waits only for its WAL to be flushed.==

Why that is fast: the WAL is one append-only file (sequential writes), data pages are flushed later in bulk, and one flush can commit many transactions at once (group commit).

Every WAL record has an LSN (its byte position). Every page stores pd_lsn, the LSN of the last change applied to it. ==Replay a record only if record LSN > page LSN: so replay can run twice safely.==

==A checkpoint flushes all dirty pages. Recovery starts at the last checkpoint's redo point (where it began), and older WAL can be recycled.== Triggers: every 5 min (checkpoint_timeout) or when WAL approaches max_wal_size (1 GB, a soft limit); the writes are spread over 90% of the interval. WAL is kept longer for replication slots, wal_keep_size and failed archiving.

==Full-page writes: the FIRST change to a page after a checkpoint writes the whole page into the WAL, so a torn page can be restored. That is why WAL volume jumps right after every checkpoint.== In the lab: 19,281 bytes for the first 1-row update after a CHECKPOINT, 127 bytes for the next one.

==Postgres WAL is redo-only: there is no undo log. ROLLBACK just marks the transaction ABORTED in the clog (instant); its row versions become dead and VACUUM removes them later.== MySQL InnoDB and Oracle undo instead: there a huge ROLLBACK can run for hours.

==synchronous_commit = off can lose recent commits but never corrupts. fsync = off or full_page_writes = off CAN corrupt the whole cluster after a crash.==

The same WAL feeds point-in-time recovery (archive WAL + base backup = restore to any second) and streaming replication (Section 6).

## CONTRAST
title: Checkpoint fsync vs commit fsync
Commit: flushes only the WAL, up to its own commit record; the client waits for it. Checkpoint: flushes all dirty DATA pages in the background; nobody waits for it, but it sets where recovery starts and which WAL can be deleted.

## REAL WORK
- synchronous_commit = off per session or per transaction for many small commits you can afford to lose (metrics, events): big speedup, no corruption risk. A bulk import in one transaction gains almost nothing (one commit).
- Frequent checkpoints = more full-page writes = more WAL. The log line "checkpoints are occurring too frequently" means max_wal_size is too small.
- A replication slot that nobody reads keeps WAL forever (unless max_slot_wal_keep_size is set), and so does a failing archive_command: pg_wal fills the disk.
- Backups: base backup + archived WAL = point-in-time recovery. A replica is not a backup (it replays your DROP TABLE too).

## PREDICT
q: One INSERT of 10,000 small rows (table with a primary key). How much WAL?
a: 1,352 kB, about 138 bytes per row.
q: CHECKPOINT, then the same 1-row UPDATE twice. WAL for each?
a: First: 3 full-page images, 19,281 bytes: the old heap page, the new heap page (the old one was full) and the index leaf page. Less than 3 x 8,192, because the empty hole in each page is not logged. Second: 127 bytes.
q: A page has pd_lsn 0/1500. Recovery meets WAL records 0/1400 and 0/1600 for it. Which does it apply?
a: Skip 0/1400 (already on the page), apply 0/1600. Now pd_lsn = 0/1600, so a second replay skips both.
q: 2,000 single-row transactions with synchronous_commit on vs off?
a: 62 ms vs 6.3 ms. But macOS does not truly flush the drive cache by default, so 31 us per commit is not a real flush. On a Linux server a real flush costs about 0.1 to 2 ms per commit: the gap is much bigger.
q: INSERT 200,000 rows (428 ms), then ROLLBACK. How long does the ROLLBACK take?
a: 0.05 ms. Only the clog changed; the 200k versions are now dead rows for VACUUM.

## DIAGRAM
Timeline: UPDATE -> WAL record appended in memory -> COMMIT flushes WAL to disk -> "OK" to the client; the dirty data page is written much later at a checkpoint. A crash between the two: recovery replays the WAL from the last checkpoint, comparing record LSN with page LSN. A full-page image stamped over a torn page.

## MEME
template: twobuttons
left: synchronous_commit = on: 62 ms per 2,000 commits
right: off: 6.3 ms, a crash may lose the last ~0.6 s, never corrupts
man: me, writing 10M metric rows, one commit each

## RECALL
- State the write-ahead rule. What exactly does a COMMIT wait for?
- Give three reasons why logging first makes commits faster.
- How does recovery decide whether to replay a WAL record? Why is replay safe to repeat?
- What does a checkpoint do, and what two problems does it solve?
- Why does WAL volume jump after a checkpoint? Give the lab's numbers.
- synchronous_commit = off vs fsync = off: which one can corrupt the database?
- Why is ROLLBACK instant in Postgres, and not in MySQL InnoDB?
- Two Buttons: when is the right button the correct choice?

# TOPIC 3.5 | buffer-pool | Buffer Pool (shared_buffers) | PRACTICAL
why_label: shared_buffers sizing, cache hit ratios and "one report slowed everything down" are everyday operations questions.
hook: One analyst runs SELECT * over an 81 MB table on a server with a 128 MB cache. Does it push everyone else's hot data out of the cache?
lab: 3.5-buffer-pool.sql

## MYTH
myth: Give shared_buffers 80% of the RAM and Postgres will be faster.
reality: Postgres also relies on the OS page cache, so a page is often cached twice (double buffering). A huge shared_buffers leaves too little RAM for the OS cache and work_mem, and makes checkpoints heavier. The usual start: about 25% of RAM.
myth: A big sequential scan flushes the whole cache.
reality: A scan of a table bigger than 1/4 of shared_buffers (128 MB / 4 = 32 MB < 81 MB) uses a small ring of buffers and keeps recycling it. In the lab only 282 pages (2.2 MB) stayed cached: 94 per process, 3 processes in the parallel scan.

## EXPLAIN
==shared_buffers is Postgres's cache of 8 KB pages in shared memory. Every page read or written goes through it. Default 128 MB = 16,384 buffers.==

==A lookup table maps (table, fork, block) -> buffer slot. Hit: pin the slot and use it. Miss: clock-sweep picks a victim slot, writes it first if dirty, reads the block in.== Each slot has a pin count (in use right now) and a usage count (popularity, 0 to 5).

==Clock-sweep: pinned -> skip. usage > 0 -> minus 1, move on. usage 0 -> evict.== Each access adds 1. It approximates LRU without a global lock on every access (a true LRU list must be locked and reordered on every hit).

==A dirty page may be written only after the WAL up to its pd_lsn is flushed (3.4). Dirty pages are written by the checkpointer, by the background writer ahead of time, or, in the bad case, by the query itself (a latency spike).==

==Ring buffers: a big sequential scan, VACUUM (2 MB) and bulk writes such as COPY (16 MB) reuse a small ring inside the pool, so they cannot evict the hot working set.== Postgres 18 lets the scan ring grow to about 2.3 MB for read-ahead (older versions: 256 kB). The OS page cache has no ring: the scan still pushes data out of it.

==In EXPLAIN (BUFFERS), "read" means "not in shared_buffers", not "from disk": the OS cache may have served it.== Turn on track_io_timing to see real I/O time.

==effective_cache_size allocates NOTHING: it tells the planner how much cache (Postgres + OS) to assume, which makes index scans look cheaper.== work_mem is per sort/hash (2.9); maintenance_work_mem is for VACUUM and CREATE INDEX.

Postgres 18 adds asynchronous I/O (io_method = worker by default) for sequential scans, bitmap heap scans and VACUUM: reads are issued ahead instead of one by one.

## CONTRAST
title: shared_buffers vs effective_cache_size
shared_buffers: real memory Postgres allocates at startup; a restart is needed to change it. effective_cache_size: only a number the planner uses to guess how likely a page is already cached; no memory is allocated.

## REAL WORK
- Start shared_buffers at about 25% of RAM on a dedicated server; set effective_cache_size to about 50-75% of RAM. On Linux with a big shared_buffers, use huge pages.
- Read "shared hit" vs "read" in EXPLAIN (ANALYZE, BUFFERS); with track_io_timing on, the "I/O Timings" line shows real disk time.
- If pg_stat_io shows many writes by client backends, the background writer or checkpoints are not keeping up.
- A nightly full-table report does not ruin shared_buffers, but many random index lookups on a huge table can.

## PREDICT
q: shared_buffers is 128 MB. How many buffers is that?
a: 16,384 buffers of 8 KB.
q: SELECT count(*) FROM settlements twice. Hits and reads?
a: First run: 247 hit, 195 read. Second: 442 hit, 0 read. All 442 pages of the table are cached.
q: Evict transactions from the cache, then scan all 10,389 pages. How many stay cached?
a: 282 pages (2.2 MB): 3 processes x 94 pages. With parallel workers off: 94 pages, one ring.
q: 4 slots, the hand at A. A: usage 2. B: pinned. C: usage 1. D: usage 0. Which slot is evicted?
a: D. A 2 -> 1, B skipped, C 1 -> 0, D evicted. Next time C (now 0) goes first.
q: Which process wrote the most dirty pages in this cluster?
a: The checkpointer (70,345 = 72%), then the background writer (16,239 = 17%), then client backends (11,743 = 12%). Backend writes are the bad kind: a query had to write a dirty page before it could reuse the buffer.

## DIAGRAM
The buffer pool as a ring of slots with a clock hand, each slot showing pin and usage count; a lookup arrow from (table, block) through the buffer table to a slot. A small separate ring inside the pool for the big scan. The dirty-page path: slot -> "flush WAL up to pd_lsn" -> data file, with the three writers.

## MEME
template: scroll
scroll: shared_buffers = 80% of RAM starves the OS cache and work_mem

## RECALL
- What is shared_buffers, and what is its default size?
- A backend needs block 7 of a table. How does it find the page (hit), or load it (miss)?
- Explain clock-sweep in three rules. Why not a true LRU list?
- What must happen before a dirty page is written to its data file?
- Who writes dirty pages, and which writer is a bad sign?
- Why does a full scan of a huge table not flush the cache? Which cache does it still flush?
- "shared read=195" in EXPLAIN: did those pages come from disk?
- shared_buffers vs effective_cache_size: which one allocates memory?
- Why is 25% of RAM, not 80%, the usual starting point?
- The Scroll of Truth: why does the green guy throw it away, and why is the scroll right?
