# SECTION 2 | Indexes and Query Execution
board: 02 - Indexes and Query Execution
subtitle: How Postgres finds rows fast, how it decides how to run a query, and how you read what it decided.
- heap = the table file. Rows sit in no particular order, wherever there was free space.
- page = an 8 KB block. Postgres reads, caches and writes whole pages, never single rows.
- TID = a row's physical address in the heap: (page number, slot), e.g. (4012, 7).
- selectivity = the share of rows a condition keeps. status = 'PENDING' keeps 0.02 of the rows.
- seek / filter = seek: jump down the tree to the first match. Filter: read an entry, check it, maybe throw it away.
- HOT update = Heap-Only Tuple: an UPDATE that changes no indexed column and fits on the same page. It writes no index entries.
- VACUUM = background cleanup that removes dead row versions and marks pages all-visible (Section 3).
- ANALYZE = samples the table and refreshes the statistics the planner uses (pg_stats, 2.10).
- work_mem = memory ONE sort or hash may use before it spills to disk. Default 4 MB, per operation, per session.
- outer / inner side = in a join, the outer side is walked row by row; the inner side is searched once per outer row.
- generic plan = one plan a prepared statement reuses for every parameter value (2.7).

# TOPIC 2.1 | btree-indexes | B-tree Indexes | PRACTICAL
why_label: You create, check and drop indexes in almost every backend change that touches a big table.
hook: Finding one customer's payments in 1M rows takes 45 ms. After one CREATE INDEX it takes 0.045 ms. What changed physically?
lab: 2.1-btree-indexes.sql

## MYTH
myth: An index always makes a query faster.
reality: When a condition matches a big share of rows (status = 'SUCCESS' is 90%), the planner correctly ignores the index: 900k rows through the index means up to 900k random page reads, while a Seq Scan reads all 10,389 pages once, in order. Selectivity decides, not the index's existence.
myth: WHERE email LIKE 'user42%' can use a normal B-tree index.
reality: Only under the C collation (plain byte order). This database uses en_US.UTF-8, whose sort order is not byte order, so 'user42...' is not guaranteed to be one contiguous range: you need an index with text_pattern_ops (or on email COLLATE "C"). LIKE '%user42' can never use a B-tree: there is no start point. For contains-search use pg_trgm with a GIN index.

## EXPLAIN
==An index is a separate sorted list: key -> TID (page, slot) of the row in the heap.== It turns a full scan into a walk down a tree.

B-tree nodes are 8 KB pages with hundreds of keys each, so ==1M rows = 3 levels: a lookup reads a few index pages + the heap page(s).== Page reads, not comparisons, are the cost.

==The leaves are sorted and linked: one descent, then walk sideways. So ranges, BETWEEN, ORDER BY ... LIMIT and MIN/MAX come free.== The walk works backwards too (Index Scan Backward).

==A B-tree helps only when the query filters on the exact expression it is sorted on: WHERE lower(email) = ... needs an index on lower(email).== It cannot help "<>" or NOT IN (not a range), or a leading wildcard.

==Selectivity decides: for a large fraction of rows a Seq Scan wins, because sequential page reads beat random ones.== In between, Postgres uses a Bitmap Heap Scan: collect the matching TIDs, sort them by page, read each page once.

==Write tax: every INSERT, and every UPDATE that is not HOT, must update every index on the table.== The lab: 100k inserts took 0.65 s with only the primary key, 0.93 s with 3 extra indexes.

==Never wrap or cast the indexed column: WHERE created_at::date = '2026-09-25' and WHERE bigint_col = 42::numeric both force a Seq Scan. Write a half-open range: created_at >= '2026-09-25' AND created_at < '2026-09-26'.==

B-trees store NULLs, so WHERE x IS NULL can use the index. WHERE x = NULL matches nothing (1.1).

## CONTRAST
title: Seq Scan vs Index Scan vs Bitmap Heap Scan
Seq Scan: read every page in order; wins for many rows or small tables. Index Scan: tree walk, then one heap fetch per row, in index order; wins for very few rows on well-correlated pages, or ORDER BY ... LIMIT. Bitmap Heap Scan: collect all matches, read their pages in physical order; wins in between, and often even for a few scattered rows (customer 42: 4 rows -> Bitmap).

## REAL WORK
- Index the columns you filter, join and sort on, from real, measured queries. Every index costs writes and space.
- On a live table use CREATE INDEX CONCURRENTLY: writes continue. It cannot run inside a transaction block (turn off your migration tool's wrapping transaction), it waits for every older transaction to finish, and if it fails it leaves an INVALID index that you must drop and build again.
- Find dead weight: pg_stat_user_indexes with idx_scan = 0 over weeks = drop candidates. But idx_scan counts only on the server you query (a replica-only index shows 0 on the primary), and never drop a PK or UNIQUE index: it enforces a rule.
- Prefix search on text under a non-C collation needs text_pattern_ops. That index serves = and LIKE 'x%' but not <, > or ORDER BY in the normal collation: you may need both.

## PREDICT
q: Customer 42's payments, without and with an index on customer_id. Time and pages?
a: 45 ms and 10,389 pages (a parallel Seq Scan that removed ~1M rows) vs 0.045 ms and about 10 pages.
q: How many levels does the B-tree on 1M customer_ids have?
a: 3 levels: root (level 2) -> internal pages (level 1) -> leaves (level 0). The index is 9,104 kB (about 9 MB); the table is 81 MB.
q: ORDER BY created_at DESC LIMIT 10 with an index on created_at. Is there a Sort node?
a: No. Index Scan Backward, 13 pages, 0.043 ms.
q: An index on status exists. WHERE status = 'SUCCESS' (90%) vs 'PENDING' (2%)?
a: SUCCESS: Seq Scan. PENDING: Bitmap Index Scan.
q: Which use the email index: email = ..., lower(email) = ..., LIKE 'user42%', LIKE '%@example.com'?
a: Only the first. LIKE 'user42%' works after CREATE INDEX ... (email text_pattern_ops): the prefix becomes the range 'user42' <= email < 'user43'.
q: 100k inserts with 3 extra indexes vs none?
a: 0.93 s vs 0.65 s (timings vary by about 20% between runs).

## DIAGRAM
Tree of 3 levels with the lookup path for 42 in color, linked leaves walked for a range, and the heap pages the TIDs point to. A selectivity strip: few rows -> Index Scan, some -> Bitmap, many -> Seq Scan.

## MEME
template: yelling
woman: THE INDEX EXISTS! WHY IS IT A SEQ SCAN?!
cat: 90% of rows match. 900k random reads? I will read 10,389 pages in order.

## RECALL
- What does a B-tree leaf store, and what is a TID?
- Why is a B-tree wide and shallow? How many levels for 1M rows?
- Why do ranges and ORDER BY ... LIMIT come free from a B-tree?
- Which can use an index on email: =, lower(email) =, LIKE 'a%', LIKE '%a'? What does the collation change?
- The index exists but the plan is a Seq Scan. Give two legitimate reasons.
- Seq Scan vs Index Scan vs Bitmap Heap Scan: when does each one win?
- What is the write tax, and how do you find indexes that nobody uses?
- How do you add an index to a busy production table without blocking writes, and what are its two catches?
- WHERE created_at::date = '2026-09-25' does not use the index on created_at. Why, and what do you write instead?
- The yelling meme: why is the cat right?

# TOPIC 2.2 | hash-indexes | Hash Indexes | PRACTICAL
why_label: It is an index-type decision you make (usually "no") when you design a lookup on long values.
hook: Your URLs are about 128 bytes each, and you only look them up by exact value. The B-tree index is 33 MB. Can you do better?
lab: 2.2-hash-indexes.sql

## MYTH
myth: Hash indexes are unsafe in Postgres.
reality: True before Postgres 10: they were not written to the WAL (the write-ahead log that crash recovery and replicas replay), so not crash-safe and not replicated. Since Postgres 10 they are fully crash-recoverable.
myth: For equality, a hash index is always faster than a B-tree.
reality: A B-tree equality lookup is only 3 or 4 page reads. The hash win is mostly SIZE on long keys. Many rows with one value pile into overflow pages and can make a hash index slower than a B-tree.

## EXPLAIN
==A hash index stores only a 4-byte hash code per row, so it supports = and nothing else.==

==No ranges, no ORDER BY, no LIKE prefix, no UNIQUE, no multi-column, no index-only scans (2.5): it keeps neither the value nor any order.== (UNIQUE needs to compare real values; a hash code cannot prove two values are different or equal on its own.)

==Its win is size on long keys: a B-tree leaf stores the whole 128-byte URL, a hash bucket stores a 4-byte code + TID. Lab: 33 MB vs 6,480 kB.== Good fits: URLs, long tokens, long file paths. (For UUIDs, first store them as the uuid type: 16 bytes instead of 36.)

Every hash scan is lossy: two values can share a hash code, so Postgres re-checks the real value in the heap.

==Best for unique or nearly unique columns. Many rows with one value fill overflow pages chained to one bucket.==

The number of buckets never goes down; only REINDEX makes the index smaller. When a bucket fills up, the INSERT that fills it also pays to split it.

The other real reason people reach for hash: a B-tree entry cannot be larger than about 2.7 kB, so indexing long text fails with "index row size ... exceeds btree version 4 maximum 2704". A hash index, or a B-tree on md5(col), avoids this.

Default answer: B-tree. Choose hash only for a measured, equality-only lookup on long keys where index size matters.

## CONTRAST
title: Hash INDEX vs hash JOIN
Different things with the same word. A hash index is a stored, on-disk structure you create. A hash join (2.9) builds a temporary hash table in memory while one query runs, and needs no index at all.

## REAL WORK
- Exact-match lookups on long strings (URL shortener, webhook signatures, file hashes) where the index no longer fits in memory.
- A hash index cannot back a PRIMARY KEY or UNIQUE. For uniqueness you still need a B-tree.
- Use it rarely, and only after measuring.

## PREDICT
q: Same 200k URLs: B-tree vs hash index size?
a: 33 MB vs 6,480 kB, about 5 times smaller.
q: With only the hash index: url > '...', ORDER BY url LIMIT 5, LIKE 'https://.../category-1%'. Which use it?
a: None. All three fall back to a Seq Scan (the ORDER BY also sorts).
q: CREATE UNIQUE INDEX ... USING hash, and a two-column hash index?
a: Both fail: "access method hash does not support unique indexes" / "... multicolumn indexes".

## DIAGRAM
The same keys in a B-tree (sorted, neighbours together) and in hash buckets (scattered, 4-byte codes), with = succeeding on both and a range succeeding only on the B-tree.

## MEME
template: drake
no: hash index for WHERE url > '...' ORDER BY url
yes: hash index for WHERE url = '...': 4 bytes per URL instead of 128

## RECALL
- What does a hash index store per row, and what does that rule out?
- When is a hash index worth it? Give the lab's sizes.
- Why is every hash index scan "lossy"?
- Can a hash index back UNIQUE or a PRIMARY KEY? What do you use instead?
- A hash index on a column where one value covers 50% of rows: what goes wrong?
- Hash index vs hash join: what is the difference?
- The Drake meme: list what a hash index cannot do.

# TOPIC 2.3 | composite-indexes | Composite Indexes: Column Order and the Leftmost Prefix | PRACTICAL
why_label: Column order is the most common indexing mistake in production code review.
hook: WHERE status = 'PENDING' AND created_at >= '2026-09-01'. Index A is (status, created_at), index B is (created_at, status). One reads 10 pages, the other 276. Which is which, and why?
lab: 2.3-composite-indexes.sql

## MYTH
myth: Put the most selective column first.
reality: Order by how queries use the columns: equality columns first, the range column last. Selectivity is only a tie-breaker between equality columns.
myth: An index on (a, b) is useless for WHERE b = ?.
reality: Before Postgres 18: true, it had to read the whole index. Postgres 18 skip scan does about one descent (one walk from root to leaf) per distinct value of a: cheap for status (3 values: 4 index searches), expensive for merchant_id (1,084 index searches).

## EXPLAIN
==A composite index sorts by the first column, then by the second inside each first-column value: a phone book sorted by (last name, first name).==

==Leftmost prefix: (a, b, c) serves a; a + b; a + b + c. Not b alone, not b + c.== With a + c it seeks on a and checks c inside the index (Postgres 18 can also skip through b when b has few values). (Seek = jump down the tree to the first match. Filter = read each entry and check it.)

==Equality first, range last: after a range column, later columns can only filter, not seek.== (created_at, status) must walk every entry since 1 September and check status along the way.

==(a, b) also serves queries on a alone, so a separate index on (a) is redundant: drop it (unless it enforces UNIQUE on a).==

ORDER BY: (a, b) serves WHERE a = ? ORDER BY b, and ORDER BY a, b. Not ORDER BY b, a, and not ORDER BY a ASC, b DESC (that needs an index on (a, b DESC)).

"Index Cond" is not proof of a seek: with (created_at, status), status appears in Index Cond and the scan still reads 276 pages. A condition after a range column is checked inside the index but does not narrow the walk. Read Buffers and Index Searches, not only the Index Cond line.

==Pagination: OFFSET 100000 reads and throws away 100,000 rows. For feeds use keyset pagination: WHERE (created_at, id) < ($1, $2) ORDER BY created_at DESC, id DESC LIMIT 20, with an index on (created_at, id).==

==Postgres 18 skip scan: WHERE b = ? on (a, b) runs about one descent per distinct a ("Index Searches: N" in EXPLAIN). Only cheap when a has few distinct values.==

The alternative to one rigid composite: two single-column indexes whose match lists Postgres intersects (BitmapAnd). Keep composites to about 3 columns.

## CONTRAST
title: One (a, b) vs two singles (a) and (b)
(a, b): one index, serves a and a + b, seeks both, can supply ORDER BY b inside a. Two singles: serve a, b, and a + b (via BitmapAnd, slower, no order), but cost two indexes on every write.

## REAL WORK
- Design from the list of real queries. Multi-tenant apps lead with tenant_id; feeds use (user_id, created_at DESC).
- In review, flag single-column indexes that are a prefix of a composite.
- A range in the middle (a = 1 AND b > 5 AND c = 9) stops c from seeking: consider (a, c, b).

## PREDICT
q: Index (merchant_id, created_at). WHERE merchant_id = 700: seek or not?
a: Seek: Index Cond, 8 pages, 0.08 ms.
q: Same index, WHERE created_at >= '2026-09-25' only?
a: Postgres 18 still uses it with skip scan, but needs 1,084 index descents and ~4,000 pages (8.4 ms).
q: (status, created_at) vs (created_at, status) for status = 'PENDING' AND created_at >= '2026-09-01'?
a: 10 pages, 0.16 ms vs 276 pages, 2.6 ms.
q: Index (status, created_at), query only on created_at. Usable?
a: Yes, skip scan: 4 index searches (about one per status value; there are 3), 27 pages, 0.27 ms.

## DIAGRAM
Phone-book leaves sorted by (status, created_at): the equality-first seek lands on one contiguous span; the same query on (created_at, status) walks a long span with status scattered inside it. Plus the leftmost-prefix table.

## MEME
template: leftexit
straight: range first: 276 pages
exit: equality first: 10 pages
car: the planner, holding WHERE status = ? AND created_at > ?

## RECALL
- Index (a, b, c): which of a / b / a + c / a + b + c / b + c can seek?
- Why can't WHERE b = 2 seek into (a, b)? Use the phone-book picture.
- Explain "equality first, range last" with the 10-page vs 276-page result.
- (a, b, c) with a = 1 AND b > 5 AND c = 9: which columns seek, which only filter?
- A teammate adds INDEX (user_id) next to INDEX (user_id, created_at). What do you say?
- What is Postgres 18 skip scan, and when is it cheap vs expensive?
- Why is OFFSET 100000 slow, and what do you use for feed pagination?
- The Left Exit meme: why does the car swerve?

# TOPIC 2.4 | clustered-vs-nonclustered-indexes | Clustered vs Non-clustered Indexes | PRACTICAL
why_label: It drives primary-key choice (bigint vs UUID) and explains range scans that read far too many pages.
hook: Two queries each fetch 2,500 to 3,000 rows through an index, on the same table. One reads 46 pages, the other 1,754. Why?
lab: 2.4-clustered-vs-nonclustered.sql

## MYTH
myth: A Postgres table is stored in primary-key order.
reality: Postgres tables are heaps: a row goes wherever there is free space. Every Postgres index is non-clustered. MySQL InnoDB is the one that stores rows in primary-key order.
myth: CLUSTER fixes the physical order for good.
reality: CLUSTER sorts the heap once, under an ACCESS EXCLUSIVE lock (no reads, no writes), and the order decays with every insert and update. In the lab: correlation 1.0 -> 0.41 after 30% more rows.

## EXPLAIN
==Clustered: the rows live inside the index leaves (InnoDB PK). Non-clustered: the leaf holds key + pointer (Postgres: a TID into the heap).==

==A table can have at most one clustered index: rows can be physically sorted only one way.==

In InnoDB, a secondary index stores the primary key, not a physical pointer (rows move when a full page is split in two). A secondary lookup is two tree walks, and a wide primary key bloats every secondary index.

==Postgres: CLUSTER rewrites the heap in one index's order ONCE, under an ACCESS EXCLUSIVE lock, and the order decays.== pg_repack (an extension that rebuilds a table online) can do it without the long lock.

==Correlation (-1..+1) = how well heap order follows column order. Near +1/-1: a range reads few pages. Near 0: about one page per row.== (1M rows / 10,389 pages = about 96 rows per page: 3,000 neighbouring rows fill a few dozen pages.)

==Random UUIDv4 keys insert on random pages of the key's B-tree: page splits, extra WAL, poor caching (in InnoDB that tree is the table itself). Prefer bigint identity or UUIDv7 (it starts with a timestamp, so new keys land at the end; uuidv7() in Postgres 18).==

Low correlation also moves the planner from Index Scan to Bitmap Heap Scan (the lab: txn_id -> Index Scan, created_at -> Bitmap).

Postgres pays for the heap design with write amplification: a non-HOT UPDATE gives the row a new TID, so EVERY index gets a new entry (a main reason for Uber's 2016 move to MySQL). HOT updates avoid it (Section 3). Postgres has no index-organized tables; for one hot query the nearest equivalent is a covering index (2.5).

In real append-only tables, created_at follows insertion order for free. (Our seed's created_at is random on purpose, so it shows correlation 0.) Very large, well-correlated tables can use a tiny BRIN index, which stores only min/max per block range.

## CONTRAST
title: Postgres vs MySQL InnoDB
Postgres: heap + separate indexes; CLUSTER is manual, one-time and decays; indexes point with a TID; a PK lookup = index + heap fetch. InnoDB: rows stored in the PK B-tree, always kept in order; secondary indexes point with the PK; a PK lookup reads the row from the leaf.

## REAL WORK
- Primary keys: bigint identity or UUIDv7, not random UUIDv4, especially on big insert-heavy tables.
- A range query that returns few rows but reads many pages: check pg_stats.correlation for that column.
- CLUSTER only in a maintenance window, or use pg_repack. Expect it to decay.

## PREDICT
q: pg_stats.correlation for txn_id, created_at and customer_id?
a: 1.000, 0.004, -0.006.
q: ~3,000 rows via index: WHERE txn_id BETWEEN ... vs a 3-day created_at range. Pages?
a: 46 pages (0.41 ms) vs 1,754 heap pages (5.1 ms): about one page per row.
q: After CLUSTER t USING t_created: correlation and pages for the created_at query?
a: created_at 1.000, 37 pages, 0.25 ms. But txn_id's correlation fell to 0.002.
q: Add 30% more rows and update 20%. Is it still clustered?
a: No: created_at correlation fell to 0.41.

## DIAGRAM
Left: InnoDB, rows inside the PK leaves, a secondary index pointing with the PK. Right: Postgres, index leaves with TIDs into a heap; a correlated range hits consecutive pages, an uncorrelated one scatters across the heap.

## MEME
template: alwayshasbeen
q: Wait, a Postgres table is not sorted by its primary key?
a: Always has been. A heap: rows go wherever there is space.

## RECALL
- What is in the leaf of a clustered vs a non-clustered index?
- Why can a table have only one clustered index? What happened to txn_id's correlation after CLUSTER on created_at?
- In InnoDB, why does a secondary index store the PK, and what does a secondary lookup cost?
- Is a Postgres table clustered on its PK? What does CLUSTER do, and what are its two catches?
- What does pg_stats.correlation measure? Explain 46 pages vs 1,754 pages for the same number of rows.
- Why are random UUIDv4 primary keys a problem, and what do you use instead?
- The astronaut meme: what has the table always been, and what does that mean for range scans?

# TOPIC 2.5 | covering-indexes | Covering Indexes and Index-Only Scans | PRACTICAL
why_label: It is the biggest single speedup for hot read queries after having an index at all.
hook: "Emails of all Pune customers" reads 1,155 pages. Add one word to the index definition and it reads 52. Which word?
lab: 2.5-covering-indexes.sql

## MYTH
myth: An Index Only Scan never touches the table.
reality: Postgres must check that each row version is visible to your transaction (an UPDATE leaves old versions in the heap, and only the heap says which one you may see). If the page changed since the last VACUUM, it reads the heap anyway. In the lab, updating 375 rows caused 3,039 heap fetches.

## EXPLAIN
==A covering index holds every column the query needs, so Postgres answers from the index alone: an Index Only Scan.==

It removes the heap fetch: the random jump from each index entry to its table page (1,147 heap pages in the lab).

==INCLUDE (col) stores a column in the leaf only: not sorted, not searchable, not part of UNIQUE. Use it for columns you only SELECT.==

==The visibility map (per heap page, an all-visible bit: "every row here is visible to everyone") decides whether the heap can be skipped. VACUUM sets the bits; any change to a page clears its bit, even a change that is later ROLLED BACK.== (A second bit per page, all-frozen, belongs to Section 3.) One update clears the bit of its WHOLE page, so every other Pune row on that page needs a heap fetch too: 375 updates -> 3,039 fetches.

==EXPLAIN shows "Heap Fetches: N": rows whose heap page it still had to visit. On write-heavy tables index-only scans degrade until VACUUM runs.== A rolled-back DELETE of 19,793 rows raised Heap Fetches from 0 to 259,197 on the next 300k-row index-only scan, until VACUUM.

==SELECT count(*) is never O(1) in Postgres (MVCC: each transaction can see a different count). Its best plan is an Index Only Scan of the smallest index, fast only while the visibility map is fresh.==

An ORM that sends SELECT * never gets an Index Only Scan: on hot paths select only the columns you need. INCLUDE exists for B-tree, GiST and SP-GiST indexes.

==One extra column in SELECT or WHERE un-covers the query.==

Cost: a bigger index (7 times bigger in the lab), more write work, and changing an INCLUDE'd column always writes a new index entry (never a HOT update). CREATE UNIQUE INDEX ON t (id) INCLUDE (x) keeps uniqueness on id only.

## CONTRAST
title: Key column vs INCLUDE column
Key column: sorted, used to search and order, stored in every level of the tree, counts for UNIQUE. INCLUDE column: unsorted payload, leaves only, just carried back to the SELECT, never part of UNIQUE.

## REAL WORK
- Hot read queries with small, stable SELECT lists: API list endpoints, dashboards, lookup tables.
- If you rely on index-only scans, tune autovacuum on that table and watch Heap Fetches.
- Re-check the plan after any change to the query's column list.

## PREDICT
q: SELECT email WHERE city = 'Pune' with a plain index on city. How many heap pages?
a: 1,147 heap pages (1,155 in total), 3.5 ms.
q: After CREATE INDEX ... (city) INCLUDE (email) and VACUUM?
a: Index Only Scan, Heap Fetches: 0, 52 pages, 0.58 ms.
q: Update 375 Pune rows, no VACUUM. Heap Fetches?
a: 3,039. After VACUUM: 0 again (54 pages).
q: Add AND created_at >= '2026-01-01'. Still index-only?
a: No: back to a Bitmap Heap Scan over 1,150 heap pages.
q: Size of (city) vs (city) INCLUDE (email)?
a: 712 kB vs 4,920 kB.

## DIAGRAM
Two lookups side by side: a plain index leaf -> TID -> heap page (a red jump per row), and a covering leaf with the email inside it. Under the heap, the visibility-map bits, one per page: set = skip, cleared = fetch.

## MEME
template: pikachu
text: Me: builds a perfect covering index\nAlso me: updates 375 rows, skips VACUUM\nEXPLAIN: Heap Fetches: 3,039

## RECALL
- What does a covering index let Postgres skip, and why is that step expensive?
- Key column vs INCLUDE column: three differences.
- Why can an Index Only Scan still read the heap? What decides it, and what fixes it?
- What does "Heap Fetches: 3039" tell you about the table? Is it pages or rows?
- Why is SELECT count(*) never instant in Postgres, and what is its best plan?
- You add AND created_at >= ... to a covered query. What happens?
- What does INCLUDE cost you?
- Pikachu: what surprised him, and which command would have prevented it?

# TOPIC 2.6 | partial-and-expression-indexes | Partial and Expression Indexes | PRACTICAL
why_label: Soft deletes, case-insensitive logins and "one active row" rules are everyday requirements.
hook: 90% of your users are soft-deleted. The email index is 3,992 kB. A deleted user tries to sign up again with the same email, and UNIQUE (email) says 23505. One index fixes both problems. Which one?
lab: 2.6-partial-and-expression-indexes.sql

## MYTH
myth: A partial index is used whenever the query's value matches its condition.
reality: The planner must PROVE, at planning time, that the query's WHERE implies the index's WHERE. A prepared statement can switch after about 5 runs to a generic plan built without the value (2.7): WHERE status = $1 cannot prove status = 'PENDING', so the index is skipped.

## EXPLAIN
==A partial index covers only the rows matching its WHERE. It is smaller, and writes to other rows never touch it.==

==The planner uses it only if the query's WHERE provably implies the index's WHERE, at planning time.== Index WHERE status = 'PENDING': the query WHERE status = 'PENDING' AND amount > 5 is implied (used); WHERE status = $1 is not (the value is unknown). WHERE email = ? alone cannot use an index WHERE deleted_at IS NULL: the answer could be a deleted row.

==A partial UNIQUE scopes a rule to a subset: UNIQUE (user_id) WHERE is_primary = "at most one primary card per user".==

==An expression index stores f(column), such as lower(email). The query must use exactly the same expression.==

==The function must be IMMUTABLE (same input, same output forever): you cannot index now() or a function that reads another table.== It runs on every insert and on every update that rewrites the index entry.

==The famous one: created_at::date on a timestamptz depends on the TimeZone setting, so it is NOT immutable. CREATE INDEX ON t ((created_at::date)) fails. Index ((created_at AT TIME ZONE 'Asia/Kolkata')::date), or query a half-open range.==

==An expression index also gives the planner statistics on the expression. In the lab the estimate for lower(city) = 'pune' went from a default 500 to 8,010 (real: 7,938).==

Combined: CREATE UNIQUE INDEX ON users (lower(email)) WHERE deleted_at IS NULL = case-insensitive unique email among active users, and a deleted user's email becomes free again. ON CONFLICT must repeat the predicate: ON CONFLICT (lower(email)) WHERE deleted_at IS NULL DO NOTHING. A partial unique index is not a constraint, so a foreign key cannot reference it.

Do not fake partitioning with dozens of partial indexes, one per value.

## CONTRAST
title: Partial vs expression index
Partial: fewer ROWS (a horizontal slice), smaller, cheaper writes. Expression: transformed VALUES (a vertical change), extra write cost to compute the function. They combine.

## REAL WORK
- Soft deletes: WHERE deleted_at IS NULL indexes. Job queues: an index WHERE status = 'queued'.
- Case-insensitive login: a unique index on lower(email), and queries that use lower(email).
- After 5 executions of a prepared statement, Postgres compares a generic plan's cost with the custom plans' average and may switch. A generic plan cannot use a partial index whose condition is a parameter: test with plan_cache_mode = force_generic_plan.

## PREDICT
q: 90% soft-deleted: full email index vs WHERE deleted_at IS NULL index. Sizes?
a: 3,992 kB vs 416 kB, about 10 times smaller.
q: WHERE email = 'user40@...' without deleted_at IS NULL. Does it use the partial index?
a: No: Seq Scan.
q: Unique on lower(email) WHERE deleted_at IS NULL. Insert a deleted user's email; insert 'USER40@...' (active)?
a: The first works (the email is free again). The second fails with 23505.
q: WHERE status = $1 with a partial index WHERE status = 'PENDING'. Custom vs generic plan?
a: Custom plan: Index Only Scan on the partial index. Generic plan: parallel Seq Scan.
q: lower(city) = 'pune': estimate before and after an expression index + ANALYZE?
a: 500 (a default guess) -> 8,010. Real: 7,938.

## DIAGRAM
A table strip with 90% grey (deleted) rows and 10% live rows: the full index points at all of them, the partial index only at the live ones. Next to it, the expression index storing lower() values, with 'Sam@X' and 'sam@x' landing on the same key.

## MEME
template: tuxedo
plain: UNIQUE (email): 'Sam@x' and 'sam@x' both allowed, and deleted users block their email forever
fancy: UNIQUE INDEX ON users (lower(email)) WHERE deleted_at IS NULL

## RECALL
- Partial vs expression index, in one line each.
- Why can the partial index not serve WHERE email = ? without deleted_at IS NULL?
- An ORM sends WHERE status = $1. Is the partial index WHERE status = 'PENDING' used? Why?
- Write one index: case-insensitive unique email among active users only.
- Write the index for "at most one primary card per user".
- What must a function in an expression index be, and why? Why does CREATE INDEX ON t ((created_at::date)) fail on a timestamptz?
- Besides an access path, what second benefit does an expression index give?
- The Pooh meme: what does the fancy version enforce that the plain one does not?

# TOPIC 2.7 | query-planning | Query Planning and Optimization | THEORETICAL
why_label: It is the model behind every plan you read. You do not run the planner; you feed it (indexes, statistics, settings).
hook: Merchant 1's newest 10 payments: adding LIMIT 10 switched the plan to a completely different index. Why would asking for FEWER rows change HOW Postgres finds them?
lab: 2.7-query-planning.sql

## MYTH
myth: Cost is in milliseconds.
reality: Cost is in arbitrary units anchored on one sequential page read (seq_page_cost = 1). Only comparisons between plans mean anything.
myth: The planner picks the fastest plan.
reality: It picks the plan it ESTIMATES is cheapest, from sampled statistics. When the estimate is wrong, the plan is wrong.

## EXPLAIN
==A query passes through: parser -> rewriter -> planner -> executor. Views are expanded in the rewriter: a view is a stored query (a rewrite rule), not stored data, so it is never faster than the query inside it.==

==The planner is a search: enumerate possible plans, estimate a cost for each, run the cheapest. It never measures.==

==cost=startup..total: startup = before the first row comes out, total = all rows. A Sort or a hash build must finish before emitting anything (high startup); an index scan streams (startup near 0).== That is why LIMIT changes plans.

==Every cost is built on estimated row counts. A wrong row estimate corrupts every cost above it.==

==random_page_cost = 4 assumes a spinning disk. On SSDs set it to about 1.1.== That makes index plans look correctly cheaper.

The statistics are a photograph: pg_class.reltuples / relpages and pg_stats, refreshed by ANALYZE, approximate by design (2.10).

Join order: the planner searches all join orders for up to 8 joined tables (join_collapse_limit). Past that, the order you wrote starts to matter. Outer joins also limit reordering.

==Postgres has no query hints. You steer the planner only with indexes, statistics (ANALYZE, CREATE STATISTICS) and settings.== (pg_hint_plan is a third-party extension.)

==Prepared statements: Postgres builds custom plans (with the real values) for the first 5 executions, then may switch to one generic plan built without the values, if its estimated cost is not higher than the custom plans' average. With skewed data, the generic plan can be terrible for some values.== plan_cache_mode forces either.

The planner already rewrites for you, so rewriting the query shape rarely helps. Example: WHERE merchant_id IN (subquery) and WHERE EXISTS (...) become the same semi-join (keep each left row once if at least one match exists). It cannot: create an index, see correlation between columns (without CREATE STATISTICS), see inside functions, or learn from yesterday's mistake.

## CONTRAST
title: Startup cost vs total cost
Startup: the work before the first row can be returned. Total: the work to return all rows. With LIMIT, a plan with low startup cost can win even if its total cost is higher.

## REAL WORK
- An ORM query that becomes slow after a few runs: suspect a generic plan (plan_cache_mode, EXPLAIN (GENERIC_PLAN)).
- On SSD servers, check random_page_cost.
- When a plan looks stupid, compare estimated vs actual rows before blaming the planner.

## PREDICT
q: Merchant 1's payments ORDER BY created_at DESC, without and with LIMIT 10. Plan and cost?
a: Without: Bitmap scan + Sort, cost=21458.78..21657.36 (nothing out until the sort ends). With LIMIT 10: Index Scan Backward on created_at, cost=0.42..9.24, 61 pages, 0.06 ms.
q: The same LIMIT query for merchant 1999 (164 rows)?
a: It switches back: merchant index + top-N sort, 170 pages. The backward walk throws rows away until 10 belong to the merchant: merchant 1 owns 7.7% of rows (about 130 rows walked), merchant 1999 owns 164 of 1M (about 60,000 rows walked).
q: Prepared SELECT sum(amount) WHERE status = $1: custom plan for 'SUCCESS' and 'PENDING', then the generic plan?
a: SUCCESS: parallel Seq Scan. PENDING: Bitmap Index Scan. Generic: Seq Scan even for PENDING.
q: WHERE merchant_id IN (subquery) vs WHERE EXISTS (correlated subquery). Plans?
a: Identical plans: both become a Hash Join over de-duplicated settlements (HashAggregate). The planner turned both into the same semi-join.

## DIAGRAM
The four stages as a pipeline with "views expanded" marked. Then the search: several candidate plans with estimated costs, the cheapest chosen, and the row estimate feeding every cost. A startup..total bar for Sort vs Index Scan with a LIMIT 10 cut line.

## MEME
template: pigeon
butterfly: cost=0.42..9.24
man: me reading EXPLAIN
caption: Is this milliseconds? (no: units of one sequential page read)

## RECALL
- Name the four stages of a query. Where are views expanded, and what does that imply?
- The planner never measures. What does it use instead, and what refreshes it?
- What unit is cost in? What do the two numbers in cost=0.42..9.24 mean?
- Why does adding LIMIT 10 change the plan, and when can the LIMIT plan be slow?
- A plan looks terrible. What do you check first?
- Why do teams lower random_page_cost on SSDs?
- What is a generic plan, when does Postgres switch to it, and how can it hurt?
- Name three things the planner cannot do for you. How do you steer it, given that Postgres has no hints?
- The pigeon: what is cost really measured in?

# TOPIC 2.8 | explain-analyze | EXPLAIN and EXPLAIN ANALYZE | PRACTICAL
why_label: This is THE daily tool for every slow query. The lab file is the set of queries to run until reading plans is automatic.
hook: You run EXPLAIN ANALYZE DELETE FROM transactions WHERE status = 'PENDING' "just to see the plan". How many PENDING rows are left?
lab: 2.8-explain-analyze.sql

## MYTH
myth: EXPLAIN ANALYZE only shows a plan.
reality: It RUNS the statement. The output is discarded, the side effects are not. In the lab, 19,793 rows were gone until ROLLBACK. Wrap every write: BEGIN; EXPLAIN ANALYZE ...; ROLLBACK;
myth: "actual time" and "rows" are the node's totals.
reality: They are averages per loop. Multiply by loops: rows=9.56 loops=200 means 1,912 rows. The estimated rows are per loop too, so compare like with like. (Postgres 18 prints 9.56; older versions rounded to 10.)

## EXPLAIN
==EXPLAIN shows the plan and its estimates. EXPLAIN ANALYZE also runs it and adds actual rows, time and loops. The skill is reading the gap between the two.==

==Start at the LOWEST node where estimated and actual rows differ by more than ~10x. The nodes above only inherit its error.==

==actual time and rows are per loop: multiply by loops.== ==Costs and times are cumulative upward: a node's own work = its number minus its children's.== Rows flow up from the scans at the bottom.

Warning signs:
- ==Rows Removed by Filter: rows read and thrown away. A big number means: this condition wants an index.==
- Index Cond vs Filter: Index Cond is applied inside the index; Filter only after the heap fetch.
- ==Batches > 1 under Hash, or Sort Method: external merge Disk: it spilled to disk. Cause: work_mem too small (4 MB per sort or hash by default), or the row estimate was too low.==
- Heap Fetches on an Index Only Scan: the visibility map is behind (2.5).
- A Seq Scan on the inner side of a Nested Loop (the side searched once per outer row) with many outer rows.

==BUFFERS: shared hit = page was already in Postgres's cache; read = fetched from the OS. Compare plans by pages: they do not change with machine load. Postgres 18 includes BUFFERS with ANALYZE by default.==

Planning Time vs Execution Time: for tiny queries planning can cost more than executing. Execution Time includes trigger time.

Useful options: SETTINGS (non-default planner settings), GENERIC_PLAN, FORMAT JSON (paste into a visualizer such as explain.dalibo.com), TIMING OFF. Run a query twice: the first run pays for a cold cache. In production, auto_explain logs the plans of slow queries.

==pg_stat_statements tells you WHICH query to EXPLAIN. Sort by total_exec_time, not mean time: a 2 ms query that runs 1M times an hour costs more than one 5 s report.==

EXPLAIN ANALYZE does not send rows to the client: a query returning 500k wide rows looks fast in EXPLAIN and slow in the app (EXPLAIN (ANALYZE, SERIALIZE) in Postgres 17+ adds that cost).

## CONTRAST
title: Index Cond vs Filter
Index Cond: checked while walking the index; non-matching rows are never fetched. Filter: checked after the row was fetched from the heap; every removed row was already paid for. Moving a condition from Filter to Index Cond is what a composite index does.

## REAL WORK
- Every slow-query ticket: EXPLAIN (ANALYZE, BUFFERS), find the lowest estimate gap, then fix the index or the statistics.
- In PR review, ask for the plan of any new query on a big table.
- Never EXPLAIN ANALYZE a write on production outside BEGIN ... ROLLBACK. Even inside it, the statement still takes its row locks and does all its I/O, sequences do not roll back, and deferred constraint triggers never run.

## PREDICT
q: EXPLAIN ANALYZE DELETE ... WHERE status = 'PENDING' inside BEGIN. Rows left inside the transaction?
a: 0: all 19,793 were deleted (589 ms). ROLLBACK brought them back.
q: Customer 777's payments with no index. What does the plan show?
a: Rows Removed by Filter: 333,328 per process x 3 processes (about 1M) to return 15 rows, 16.8 ms.
q: merchant_id = 40 AND status = 'FAILED' with an index on merchant_id only, then on (merchant_id, status)?
a: First: 2,315 rows fetched, 2,134 removed by Filter, 2,101 pages, 1.36 ms. Second: both in Index Cond, 182 pages, 0.18 ms.
q: 200 customers joined to transactions. The inner node says rows=9.56. How many rows did it really return?
a: 9.56 x 200 loops = 1,912.
q: city = 'Mumbai' AND state = 'MH': estimated vs actual rows?
a: 3,853 estimated, 13,561 actual: 3.5 times too low (fixed in 2.10).
q: The same join and sort with work_mem = 64kB?
a: Hash: Batches: 16, temp files written. Sort: external merge, Disk: 416kB. With the default 4MB: Batches: 1, quicksort in memory.
q: A lookup by primary key: planning time vs execution time?
a: 0.119 ms planning vs 0.008 ms execution: planning cost about 15 times more than running it.

## DIAGRAM
An annotated plan tree: Hash Join on top, a Seq Scan and a Hash below, with arrows on cost=startup..total, rows= estimated vs actual, loops, "Rows Removed by Filter", "Batches". A red marker on the lowest node where estimated and actual diverge.

## MEME
template: uno
card: Wrap EXPLAIN ANALYZE DELETE in BEGIN ... ROLLBACK
man: me, deleting 19,793 rows "just to see the plan"

## RECALL
- What does EXPLAIN ANALYZE do that EXPLAIN does not? How do you run it safely on a DELETE?
- Where do you start reading a bad plan, and why the lowest node?
- A Hash Join node says 88 ms; its two children say 40 ms and 30 ms. How long did the join itself take?
- rows=9.56 loops=200: how many rows did that node really produce?
- Index Cond vs Filter: which one wastes heap reads, and how do you fix it?
- Name four warning signs in a plan and what each means.
- Why compare plans by buffers instead of time? What do hit and read mean?
- How do you find WHICH queries deserve an EXPLAIN on a busy server?
- Batches: 16 under a Hash node. Give two possible causes.
- The UNO meme: what was the simple thing the man refused to do?

# TOPIC 2.9 | join-algorithms | Join Algorithms: Nested Loop, Hash, Merge | THEORETICAL
why_label: You never choose the algorithm yourself, but you read it in every plan and create the conditions for a good choice.
hook: A query ran in 50 ms for months. Today it takes 40 minutes, and the plan flipped from Hash Join to Nested Loop. Is the nested loop the bug?
lab: 2.9-join-algorithms.sql

## MYTH
myth: Nested loops are slow.
reality: A small outer side plus an index on the inner join key is the best possible plan (the lab: 5 merchants joined in 0.66 ms). A nested loop is slow only when the outer side is large or the inner side has no index.
myth: Put the smaller table first in FROM.
reality: The planner reorders inner joins freely, up to 8 tables (join_collapse_limit). For normal queries the order you write does not matter.

## EXPLAIN
==Every join answers one question: for a row of A, where are its matches in B? Three answers: search B each time (nested loop), build a hash table of B once (hash join), sort both and walk them together (merge join).== Outer side = the input the join walks row by row; inner side = the input it searches for each outer row.

==Nested loop: O(N x M), or O(N x log M) with an index on the inner join key. Best when the outer side is small. It is the only algorithm that looks up each outer row's key in an index on the inner side.==

==Hash join: O(N + M). Build a hash table on the smaller side (under "Hash"), probe it with the other. Equality only: a hash puts equal keys in one bucket and says nothing about < or >.== The table must fit in work_mem x hash_mem_multiplier (4 MB x 2 by default).

==Batches > 1: the hash table spilled to disk. "Batches: 16 (originally 1)" = it grew at run time: the row estimate was wrong. "Batches: 16" without "originally" = the spill was planned: work_mem is too small.==

==Merge join: both inputs sorted on the key. An index can supply the order for free (no Sort node). In Postgres it also needs an EQUALITY key.== Its sort spills to an external sort that slows down gradually.

==A wrongly chosen nested loop degrades without limit: estimate 5 outer rows, reality 500,000 = 500,000 lookups (x ~5 ms of random reads = ~40 minutes). A wrongly chosen hash join only spills. So hunt the bad estimate, not the join type.== Range joins (a.x < b.y) can only use a nested loop in Postgres.

work_mem is granted per sort or hash node, per process (each parallel worker gets its own): 100 connections x 5 sorts/hashes x 4 MB is 2 GB.

Memoize (Postgres 14+) caches the inner lookup per key under a nested loop. FULL JOIN must also return inner rows that never matched; a nested loop cannot track that, so FULL JOIN needs a hash- or merge-joinable (equality) condition. The enable_* settings are diagnostics: never set them in production.

## CONTRAST
title: Hash join vs merge join
Hash: no order needed, memory-hungry; when it spills, both inputs are split into batch files and read again. Merge: needs sorted inputs (free with an index), no big memory table, spills to an external sort that slows down gradually. In Postgres BOTH need an equality condition.

## REAL WORK
- Recognize the three node names in EXPLAIN and what each needs.
- Index foreign keys and join columns: it makes indexed nested loops and sort-free merge joins possible.
- After a sudden plan flip, check estimated vs actual rows and run ANALYZE before touching settings.
- Size work_mem with connections x operations in mind.

## PREDICT
q: 5 merchants joined to their transactions. Which algorithm?
a: Nested Loop, inner Bitmap scan on idx_txn_merchant, loops=5, 964 rows, 0.66 ms.
q: All transactions joined to merchants, grouped by category?
a: Hash Join; merchants (2,000 rows) is the build side under Hash; Batches: 1; 88 ms.
q: The join ORDER BY merchant_id with indexes on both sides?
a: Merge Join fed by two index scans, no Sort node.
q: Turn hash joins off for the category query. What is the planner's second choice?
a: Nested Loop + Memoize (about 994,000 cache hits and 6,000 misses over 3 processes), 98 ms: a close decision.
q: transactions x customers with work_mem = 64kB?
a: Parallel Hash with Batches: 16, temp files written.
q: FULL JOIN ... ON s.amount > m.merchant_id * 25?
a: ERROR: FULL JOIN is only supported with merge-joinable or hash-joinable join conditions.

## DIAGRAM
Three small machines for one lookup question: a nested loop with an index probe per outer row, a hash join with build and probe phases, a merge join with two sorted lists and two cursors. Under them, the estimate cliff: 5 rows expected vs 500,000 actual.

## MEME
template: panik
1: The planner picked a Nested Loop
2: The inner side has an index
3: Estimate: 5 outer rows. Reality: 500,000 = 500,000 index lookups

## RECALL
- Describe the three algorithms as three answers to one lookup question.
- When is a nested loop the best plan?
- Which side does a hash join build on, and why only equality?
- What does Batches: 16 mean, what are its two causes, and how does "(originally 1)" tell them apart?
- When does a merge join need no Sort node?
- Hash -> Nested Loop flip, 50 ms -> 40 min: what do you check first, and why is this flip more dangerous than the reverse?
- Why does FULL JOIN ... ON a.x < b.y fail?
- Panik Kalm Panik: which number turned "kalm" into "panik"?

# TOPIC 2.10 | statistics-cardinality | Statistics and Cardinality Estimation | PRACTICAL
why_label: ANALYZE, CREATE STATISTICS and SET STATISTICS are fixes you apply to real tables after real incidents.
hook: The planner estimated 381 rows. The real answer was 150,000. Nobody changed the query. What changed?
lab: 2.10-statistics-cardinality.sql

## MYTH
myth: The planner looks at the data when it plans.
reality: It reads a sampled summary (pg_stats) from the last ANALYZE: 300 x the statistics target rows, so 30,000 rows at the default target of 100. Between ANALYZE runs it reasons about an old photograph.
myth: More statistics everywhere is better.
reality: Raise the target on the specific columns whose estimates are wrong. A global increase slows every ANALYZE for little gain.

## EXPLAIN
==estimated rows = table rows x selectivity (the fraction of rows a condition keeps).==

==n_distinct: -1 = every value unique; 3 = exactly 3 values; -0.5 = half as many values as rows.== pg_stats also holds null_frac, the MCV list (most common values + their frequencies), histogram_bounds and correlation.

==Equality on a common value: its MCV frequency (accurate). On any other value: the leftover share spread evenly over the remaining distinct values (the "flat average").== Worked: the 100 MCVs of merchant_id cover 37.25% of rows, so merchant 1500 gets (1 - 0.3725) / (1996 - 100) x 1,000,000 = 331 rows (real: 196). Ranges interpolate inside a histogram bucket. Every ANALYZE takes a new random sample, so these estimates move a little each time.

==Conditions joined by AND are multiplied, assuming independence. Correlated columns (city decides state) make the estimate far too LOW. Fix: CREATE STATISTICS (dependencies, mcv) ON city, state, then ANALYZE.==

==Underestimates are the dangerous direction: they choose nested loops, which then run far more loops than planned (2.9).==

Four ways estimates go wrong:
- Stale: a bulk load since the last ANALYZE.
- Correlated columns: CREATE STATISTICS.
- Expressions: WHERE amount * 1.18 > 9000 has no statistics, so the planner guesses one third of the rows. Keep the column bare, or add an expression index.
- Sampling resolution: ALTER TABLE ... ALTER COLUMN ... SET STATISTICS 1000 on one skewed column.

==After a bulk load, run ANALYZE yourself: autovacuum (the background worker that runs VACUUM and ANALYZE for you) waits until about 10% of the table has changed (autovacuum_analyze_scale_factor = 0.1).== pg_stat_user_tables shows last_analyze, last_autoanalyze and n_mod_since_analyze.

Errors multiply upward through joins (10x wrong on two inputs can be 100x wrong on the join), which is why you look for the lowest divergent node (2.8). CREATE STATISTICS works only inside one table: the planner cannot learn a correlation ACROSS a join.

Autovacuum never ANALYZEs temp tables or partitioned parent tables: after filling a temp table in an ETL job, run ANALYZE yourself. On big skewed tables the 30,000-row sample can underestimate n_distinct: override it with ALTER TABLE ... ALTER COLUMN ... SET (n_distinct = ...).

## CONTRAST
title: MCV list vs histogram
MCV list: the most common values with their exact frequencies; answers equality on frequent values. Histogram: bucket boundaries for all other values, each bucket holding the same number of rows; answers ranges. A value in the MCV list is left out of the histogram.

## REAL WORK
- End every bulk load, backfill or big migration with ANALYZE.
- CREATE STATISTICS for filters on correlated columns: city/state, country/currency, tenant/plan.
- SET STATISTICS 500-1000 on skewed columns that appear in WHERE clauses and estimate badly.
- In EXPLAIN ANALYZE, a large estimate gap at a scan node is a statistics problem, not an index problem.

## PREDICT
q: pg_stats for status, txn_id, customer_id and merchant_id: n_distinct and null_frac?
a: status n_distinct = 3; txn_id = -1 (unique); customer_id null_frac = 0.05; merchant_id MCV = {1, 2, 3} with frequencies 0.077, 0.020, 0.017.
q: Estimated vs actual rows for merchant 1 (hot) and merchant 1500 (cold)?
a: 77,467 vs 79,172 (from the MCV list). About 330 vs 196 (the flat average).
q: city = 'Mumbai' AND state = 'MH', before and after CREATE STATISTICS + ANALYZE?
a: 3,853 -> 13,430 estimated. Actual: 13,561.
q: 150,000 new rows for merchant 5000, no ANALYZE yet. Estimate?
a: 381. After ANALYZE: 147,813.
q: WHERE amount * 1.18 > 9000 vs WHERE amount > 9000 / 1.18?
a: Estimate 383,333 (a default one third) vs 127,089. Actual: 126,646 for both.

## DIAGRAM
The estimation pipeline: pg_stats (MCV, histogram, n_distinct) -> selectivity -> rows -> cost -> plan, with the four failure points marked. Plus the independence trap: city 13.6% x state 28.4% = 3.9% estimated, while the truth is 13.6%.

## MEME
template: domino
small: 150k rows loaded, no ANALYZE
big: planner thinks 381 rows -> Nested Loop -> the 40-minute query from 2.9

## RECALL
- estimated rows = ? x ?
- What do n_distinct = -1 and n_distinct = 3 mean?
- How does the planner estimate = for a common value vs a rare value?
- city = 'Mumbai' AND state = 'MH': why is the estimate low, and how do you fix it?
- Why are underestimates more dangerous than overestimates?
- You bulk-loaded 150k rows. What do you run, and why not wait for autovacuum?
- WHERE amount * 1.18 > 9000 gets a bad estimate. Why, and what are two fixes?
- The domino meme: why does one stale statistic become a 40-minute query?
