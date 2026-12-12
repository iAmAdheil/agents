# SECTION 1 | Core Concepts
board: 01 - Core Concepts
subtitle: How data is shaped, split, re-joined and queried. Everything else sits on top of this.
- relation / tuple = the theory words for table / row.
- NULL = "unknown". Any comparison with NULL gives UNKNOWN, and WHERE keeps only TRUE.
- SQLSTATE = the 5-character error code: 23505 unique_violation, 23502 not_null_violation, 40001 serialization failure.
- snapshot = the set of committed rows a statement or transaction can see (MVCC, Section 3).
- heap / page = the table file / an 8 KB block of it (Section 2 and 3).
- EXPLAIN ANALYZE = runs a query and prints the plan with real row counts and times (2.8).

# TOPIC 1.1 | relational-data-model | Relational Data Model | PRACTICAL
why_label: You use keys, constraints and NULL rules every time you create a table or write a WHERE.
hook: Two API requests ask "is this email taken?" at the same instant. Both hear "no". Both insert. What stops the duplicate?
lab: 1.1-relational-model.sql

## MYTH
myth: Validation in the application is enough. Database constraints are optional extras.
reality: Every other writer (a second request, a script, a migration, psql) skips your app check, and check-then-insert races. Only the UNIQUE index is atomic for every writer.
myth: NULL = NULL is true, so a UNIQUE column can hold only one NULL.
reality: NULL = NULL is NULL (unknown). A UNIQUE column accepts any number of NULLs, unless you declare UNIQUE NULLS NOT DISTINCT (Postgres 15+).

## EXPLAIN
A relation is a SET of rows. SQL relaxes this: ==SQL tables are bags: duplicate rows are allowed unless a PRIMARY KEY or UNIQUE forbids them.==

==Row order is not guaranteed without ORDER BY.== The order is whatever the plan produces. A new index, a parallel plan or an UPDATE can change it with no change to your query.

Keys: a superkey is any column set that identifies a row. A candidate key is a minimal one ({id}, {email}). ==PRIMARY KEY = the chosen candidate key = UNIQUE + NOT NULL.== A FOREIGN KEY requires the parent row to exist, unless the FK column is NULL (a nullable FK means "optional parent").

1:N puts the foreign key on the "many" side (orders.user_id). M:N needs a junction table with a composite primary key. 1:1 is a foreign key plus UNIQUE.

==Use a surrogate primary key (bigint GENERATED AS IDENTITY, or uuidv7() in Postgres 18) and keep the natural key (email) as UNIQUE.== Natural keys change, and a primary key change cascades into every foreign key. Avoid random UUIDv4 keys: they scatter inserts across the whole index.

==PK and UNIQUE get an index automatically. A FOREIGN KEY column does NOT.== Each DELETE of a parent row (or UPDATE of its key) then scans the whole child table. Delete 10,000 parents and you run 10,000 scans.

==UNIQUE compares exact bytes: 'Sam@x.com' and 'sam@x.com' are two users. Use a unique index on lower(email).==

==Inside a transaction, a 23505 (unique_violation) aborts the whole transaction. Use INSERT ... ON CONFLICT DO NOTHING / DO UPDATE instead of catching the error mid-transaction.==

==Adding a constraint to a big live table scans it under a lock. Add it NOT VALID, then VALIDATE CONSTRAINT later.== For UNIQUE: CREATE UNIQUE INDEX CONCURRENTLY, then ADD CONSTRAINT ... USING INDEX. Postgres 18 also allows NOT NULL ... NOT VALID.

ON DELETE: the default NO ACTION blocks the delete. CASCADE deletes the children too, and one DELETE can remove a large subtree. SET NULL keeps the children and sets their FK column to NULL.

==Sequence values are never rolled back, so IDs have gaps.== Never assume IDs are contiguous.

==NULL means unknown: WHERE x = NULL matches nothing. Use IS NULL or IS NOT DISTINCT FROM.==

## CONTRAST
title: PRIMARY KEY vs UNIQUE
PRIMARY KEY: one per table, NOT NULL, the default target of foreign keys. UNIQUE: many per table, accepts NULLs (many of them). Both create a B-tree index.

## REAL WORK
- Put every rule you can into the schema: NOT NULL, UNIQUE, CHECK, FOREIGN KEY. Then use INSERT ... ON CONFLICT, or catch SQLSTATE 23505 and return a clean 409. Remember that a 23505 aborts the open transaction.
- Index every foreign key column that you join on or delete by. Postgres will not do it for you.
- In a migration, add constraints NOT VALID and validate later. Build indexes CONCURRENTLY.
- An ORM "has_many" is only a foreign key on the many side. Knowing that lets you predict the SQL it sends.

## PREDICT
q: Insert NULL twice into a UNIQUE column. Does the second insert work?
a: Yes, 2 rows. With UNIQUE NULLS NOT DISTINCT the second insert fails with 23505.
q: WHERE deleted_at = NULL vs WHERE deleted_at IS NULL on customers. Counts?
a: 0 vs 100,000.
q: Can 'Sam@x.com' and 'sam@x.com' both go into a UNIQUE column?
a: Yes, 2 accounts for one person. A unique index on lower(email) rejects the second one.
q: Delete ONE merchant that has zero transactions. Fast or slow?
a: Slow: 58 ms. EXPLAIN ANALYZE shows TWO foreign key triggers: transactions (55 ms, it scans 1M rows) and settlements (2.5 ms, 60k rows). After an index on transactions(merchant_id), that trigger takes 0.19 ms. The 1.8 ms left is the settlements trigger: a second unindexed foreign key. (Timings vary from run to run.)
q: A duplicate INSERT fails inside BEGIN. Does the next "SELECT 1" run?
a: No: "current transaction is aborted". With ON CONFLICT DO NOTHING there is no error and the transaction continues.
q: Two inserts are rolled back. Does the next insert reuse their IDs?
a: No. They got 2003 and 2004, and both numbers are gone for good.

## DIAGRAM
Race timeline: Request A and Request B, time flows down. Both SELECT -> "free". Both INSERT. Without UNIQUE: two rows. With UNIQUE: B waits on A's index entry, then 23505. Then the FK delete panel with TWO triggers.

## MEME
template: gru
1: SELECT ... WHERE email = ?  -> "free"
2: INSERT the user
3: request #2 also saw "free" and inserted
4: request #2 also saw "free" and inserted

## RECALL
- Can two rows in a SQL table be identical? What stops it?
- PRIMARY KEY is UNIQUE plus what? Give two differences between PRIMARY KEY and UNIQUE.
- Why does a UNIQUE column accept two NULLs, and how do you forbid it in Postgres 15+?
- WHERE deleted_at = NULL returns 0 rows. Why, and what do you write instead?
- Two requests both check "is this email free?" and both insert. What stops the duplicate, and which SQLSTATE does the app see?
- Deleting ONE parent row takes 58 ms. What is the most likely cause, and what is the fix? Why was it still 2 ms after the fix?
- Why must you not rely on row order without ORDER BY?
- Why use a surrogate primary key and keep email only as UNIQUE? Why is a random UUIDv4 a poor primary key?
- 'Sam@x.com' and 'sam@x.com' are both in your users table. What was missing?
- After a 23505 inside a transaction, what happens to the next statement? What do you use instead?
- How do you add a FOREIGN KEY to a 500M-row live table without a long lock?
- A transaction that inserted a row rolls back. Can its ID be used again? Why does Postgres do this?
- Gru's plan: which one line in the schema makes panel 3 fail?

# TOPIC 1.2 | data-models-overview | Data Models: Relational, Document, Key-Value, Columnar, Graph | THEORETICAL
why_label: It drives architecture decisions. You choose it in a design review, not in a query.
hook: A teammate says "use MongoDB, it scales better". What is your first question?

## MYTH
myth: My data looks like JSON, so it belongs in a document database.
reality: The shape of the data does not decide the model. How you read and write it does. JSON-shaped data that you query in many ways is relational data.
myth: Mongoose .populate() is a join.
reality: It is an application-level join: one extra query per populated field, batched with $in. populate('author') on 100 posts = 2 queries, stitched together in Node. MongoDB's server-side join is $lookup.

## EXPLAIN
==Choose the model from the access pattern (how you read and write), not from the shape of the data.==

- Relational (Postgres): tables and foreign keys. Flexible queries, joins, transactions, integrity. The default.
- Document (MongoDB): a whole aggregate as one JSON document. One read by id, no joins. Data is copied: Sam's name sits inside every post he wrote.
- Key-value (Redis): get and put by exact key. No queries across keys. (Redis adds structures such as sorted sets inside a key.)
- Columnar (ClickHouse, Parquet files): each column stored contiguously.
- Graph (Neo4j): nodes and edges.

==A document store is a key-value store that can read and index inside the value.==

==Column store: AVG(salary) reads 1 column of 50. Fetching 1 full row touches all 50.== One-type columns also compress very well.

==Graph hop = follow a pointer stored on the node. Relational hop = one B-tree lookup (O(log n)).== In both, the work grows with the edges visited, which multiply with depth. The graph wins for deep, variable-depth traversals. Postgres WITH RECURSIVE handles 2 to 4 hops well.

Four decision tests: Is there a natural aggregate (cart, order + items)? Do you read it one way or many ways? Are relationships shared and many-to-many? Who must guarantee consistency?

"Scales better" usually means sharding. One Postgres primary with read replicas serves most products. Ask "which read or write, at what size?" first.

==When unsure, choose relational. It adapts to queries you did not plan, and you can denormalize later.==

==JSONB is not a free document store: an UPDATE of one key rewrites the whole value, the planner has no statistics on keys inside it, and only a GIN index serves @> containment.== Promote a key that you filter or join on to a real column.

"MongoDB has no transactions" is out of date (multi-document transactions since 4.0). The real cost: the model pushes you to avoid them.

## CONTRAST
title: Same blog, two models
Render one post page: document wins (one read). "Sam renames himself": relational updates 1 row in users; the document model copied his name into every post and comment, so every copy must be found and updated. "Top 10 tags": relational wins (one GROUP BY).

## REAL WORK
- In a design review, ask for the access patterns before you accept a database choice.
- Diagnostic: if most queries use populate() or $lookup, your access pattern is relational and the document model fights you.
- Row store for OLTP, column store for analytics. That is why teams copy Postgres data into a warehouse.
- Before you add a second database, count the sync cost: CDC, outbox, cache invalidation. Each one is a new class of incident.

## DIAGRAM
Five models drawn in their own shape with cheap/costly, plus one operation (rename Sam) shown as the cells it touches in each model.

## MEME
template: pigeon
butterfly: my data looks like JSON
man: me in the design review
caption: Is this a MongoDB use case?

## RECALL
- In one sentence: how is a document store different from a key-value store?
- Why is a column store fast for AVG(salary) but slow to fetch one full row?
- Graph hop vs relational hop: what does each cost? When does the graph actually win?
- "Use MongoDB, it scales better." What is your first question, and why?
- What happens if Sam renames himself in a document store where his name is embedded in 40 comments?
- Is populate() a database join? How many queries does populate('author') send for 100 posts?
- You are unsure which model to choose. What is the default, and why is it safe to start there?
- Name two hidden costs of storing documents in Postgres JSONB.
- The pigeon meme: what is the man wrong about, and what should decide the model?

# TOPIC 1.3 | schema-design-normalization | Schema Design and Normalization (1NF to BCNF) | PRACTICAL
why_label: You apply it every time you design a table or review a migration.
hook: Before you read: one table stores students, courses and enrollments together. Name the three bugs this causes.
lab: 1.3-normalization.sql

## MYTH
myth: Normalization exists to save disk space.
reality: It exists to remove the update, insert and delete anomalies: one fact, one place. Saving space is a side effect.
myth: My table has an id primary key, so it cannot break 2NF.
reality: 2NF is about CANDIDATE keys. If (student_id, course_id) is unique and course_title depends on course_id alone, the violation is still there. The id only hides it.

## EXPLAIN
ER modeling: an entity becomes a table, an attribute a column, a relationship a foreign key or a junction table. In crow's foot notation, | means one, o means zero, and the fork means many. An o next to the PARENT means a child can exist without a parent: the FK column is nullable.

A weak entity has no identity of its own. Its primary key includes the parent's key: order_items(order_id, line_no).

==Three anomalies: UPDATE = an edit misses a copy. INSERT = you cannot store a fact alone. DELETE = removing one fact kills another.==

A functional dependency X -> Y means "if you know X, you know exactly one Y". X is the determinant. ==A functional dependency is a business rule, not a pattern in today's data. Data can disprove it, never prove it: GROUP BY x HAVING count(DISTINCT y) > 1.==

==Kent's rule: every non-key column gives a fact about the key, the whole key, and nothing but the key (so help me Codd).==
- 1NF: atomic values. The version you will meet at work: tag_ids = '3,17,42' in a text column. You cannot index it, join on it or put a FOREIGN KEY on it. Use a junction table.
- ==2NF can only fail with a composite CANDIDATE key: a column depends on PART of it.== (course_title depends on course_id alone.)
- ==3NF: no transitive dependency: employee -> dept_id -> dept_name.== Move dept_name to departments.
- BCNF: for every non-trivial dependency X -> Y, X is a superkey. It differs from 3NF only when two composite candidate keys overlap.

==The working algorithm: for each column ask "what is this a fact about?". If not the whole key, move it to a table keyed by that thing, and leave a foreign key.==

==Production target: 3NF. Then denormalize deliberately, only on measured hot paths.==

A split is only real with constraints: without FOREIGN KEY and UNIQUE on the new tables, the anomalies come back.

## CONTRAST
title: 3NF vs BCNF (court bookings)
3NF allows X -> Y when Y is part of a candidate key. BCNF never allows a non-superkey on the left. The difference only shows up when two composite candidate keys overlap, as in the court table above. In practice you meet it rarely: target 3NF.

## REAL WORK
- In a schema review, name the violation, not only the fix: "dept_name depends on dept_id: transitive dependency, breaks 3NF."
- Before you split a table in production, check the dependency in the data (GROUP BY ... HAVING count(DISTINCT ...) > 1) and fix the conflicting rows first, or the new FOREIGN KEY or UNIQUE will fail.
- Signs of a missed split: the same text repeated in many rows, a column that is NULL for half the rows, UPDATEs that touch many rows to change one fact.

## PREDICT
q: Rename CS101 in one row only. How many titles does CS101 have now?
a: 2. The table contradicts itself, and no constraint noticed.
q: Insert course CS103 that no student has joined yet. Does it work?
a: No. ERROR 23502: null value in column "student_id". You must invent a fake student to store a true fact.
q: Delete Abhishek's CS102 enrollment (the only CS102 row). Does the database still know who teaches CS102?
a: No, 0 rows. After the split into students, courses and enrollments, all three bugs disappear.
q: Same bad table, but with an id primary key and UNIQUE(student_id, course_id). Can CS101 get two titles?
a: Yes, 2 titles again. The dependency course_id -> course_title is still there.

## DIAGRAM
Bad table with the three anomalies marked; the split into three tables; a crow's foot example; the 4-row court bookings table; the 1NF -> BCNF ladder.

## MEME
template: brain
1: put everything in one table
2: one value per cell (1NF)
3: the key, the whole key, nothing but the key (3NF)
4: 3NF, then copy ONE column back after EXPLAIN ANALYZE proves it

## RECALL
- Name the three anomalies, with one example each.
- What does X -> Y mean? Give one real example from an orders table. How do you test it in real data?
- books(book_id, author_id, author_name), one author per book. Which normal form breaks, and why?
- Why can 2NF fail only with a composite candidate key, and why does adding a surrogate id not fix it?
- 3NF vs BCNF in one sentence. When does the difference actually matter?
- Say Kent's rule from memory.
- Draw the crow's foot for "a user has zero or many orders". Where is the o, and which column is nullable?
- tag_ids = '3,17,42' in a text column. What breaks, and what do you build instead?
- What normal form do you target in production, and when do you break it?
- Panel 4 of the brain meme looks like panel 1. Why is it not the same thing?

# TOPIC 1.4 | denormalization | Denormalization | PRACTICAL
why_label: It is a real fix for hot read paths, and you then own the sync code forever.
hook: The feed query runs 5 million times a day and counts rows over 1M transactions. You add an index. Does it get fast?
lab: 1.4-denormalization.sql

## MYTH
myth: Denormalization makes things faster.
reality: It makes ONE read path faster. Every write now pays extra, and the copy can drift out of sync with no error.
myth: If a query is slow, an index will fix it.
reality: An index finds FEW rows fast. It cannot make an aggregate over 1M rows cheap: here 37 ms without it, 35 ms with it. A stored count takes 0.26 ms.

## EXPLAIN
==Denormalization stores a fact in two places on purpose. Reads get cheaper, and every write must keep the copy in sync: you re-introduce the update anomaly deliberately.==

Techniques: a counter column (merchants.txn_count), a copied column (posts.author_name), a materialized view, and a star schema in analytics warehouses.

Why counters exist at all: count(*) has no stored answer in Postgres. Under MVCC each transaction can see a different count, so count(*) must scan.

==A view is a saved query that runs on every access. A materialized view stores the result and is stale until you REFRESH it.==

==A materialized view never refreshes itself.== A plain REFRESH locks readers out until it ends. ==REFRESH ... CONCURRENTLY keeps readers working, but needs a UNIQUE index on plain columns with no WHERE clause.== (It builds the new result and applies only the difference, matched by that key.)

Keeping the copy in sync:
- App code in the same transaction: every writer must remember.
- A trigger: runs for every INSERT/UPDATE/DELETE from any client. It does NOT run for TRUNCATE, for restores with triggers disabled, or for any operation you forgot to handle (such as UPDATE of the key).
- Batch refresh (cron, pg_cron): cheapest writes, stale between runs.

==Denormalize only if all 4 hold: proven slow (EXPLAIN ANALYZE), read-mostly, the copied value rarely changes, staleness is OK.==

==A counter on a hot row serializes writes: every payment to merchant 1 updates the SAME row, and its row lock is held until COMMIT.== One slow transaction on merchant 1 stalls every payment to merchant 1.

==Do not index a hot counter column: an UPDATE can be HOT (no index writes) only when no indexed column changes.== HOT also needs free space on the page, so counter tables use fillfactor below 100.

If the derived value comes from the SAME row (total = qty * price), use a generated column instead. It cannot drift. (Postgres 18: VIRTUAL is the default; add STORED to keep it on disk.)

## CONTRAST
title: Trigger vs application code
A trigger runs for every writer, including COPY, migrations and psql, but not for TRUNCATE. Application code runs only when the application writes. A bulk load that skips the app silently corrupts an app-maintained counter.

## REAL WORK
- comment_count, like_count, follower_count, dashboards backed by materialized views refreshed by pg_cron.
- Run a reconcile query after bulk loads: rows where txn_count <> the real count. Alert on any row.
- If a counter row is very hot, collect increments and apply them in batches, or split the counter across several rows.

## PREDICT
q: "Top 20 merchants by transaction count" on 1M rows: (a) no index, (b) index on transactions(merchant_id), (c) stored txn_count column. How long each?
a: (a) 37 ms, (b) 35 ms (a Parallel Index Only Scan still reads 1M entries), (c) 0.26 ms.
q: txn_count was filled once with an UPDATE. There is no trigger yet. Insert one transaction. Does merchants.txn_count change?
a: No. It stays at 79,172 while the real count is 79,173. The reconcile query finds it.
q: 200 counter updates on a fillfactor-70 table, without and then with an index on txn_count. How many are HOT?
a: Without the index: 110 of 200 (as many as the free page space allowed). With the index: 0 of the next 200.
q: REFRESH MATERIALIZED VIEW CONCURRENTLY with no unique index. Does it work?
a: No. "cannot refresh materialized view concurrently. Create a unique index with no WHERE clause."

## DIAGRAM
Bar chart: 37 ms / 35 ms / 0.26 ms. Sync paths and the stray writer. HOT vs non-HOT update.

## MEME
template: trade
left: reads: 37 ms -> 0.26 ms
right: +1 UPDATE per INSERT, a hot row lock, silent drift

## RECALL
- You add a comment_count column. Which anomaly did you bring back, and what keeps the count correct?
- Why does an index barely help "count per merchant over 1M rows", when it helps "find merchant 7's rows" a lot?
- View vs materialized view: when does the query run? Does Postgres refresh a matview on its own?
- What does REFRESH ... CONCURRENTLY need, and what does a plain REFRESH do to readers?
- Give the four conditions for denormalizing.
- A trigger keeps the counter correct. Name two ways the counter can still drift.
- Why is a hot counter row a write bottleneck? How long is its row lock held?
- Why must you not index a counter column? What does HOT need?
- total = qty * price on the same row: what do you use instead of a trigger?
- The Trade Offer meme: what exactly do you "receive" on the write side?

# TOPIC 1.5 | sql-fundamentals | SQL Fundamentals: Joins, Aggregation, Subqueries, CTEs | PRACTICAL
why_label: Daily work. The traps below return a WRONG answer with NO error.
hook: A report "every merchant with its 7-day settlement total" returns 1,309 rows. There are 2,000 merchants. No error. Where did 691 merchants go?
lab: 1.5-sql-fundamentals.sql

## MYTH
myth: A LEFT JOIN always keeps every row from the left table.
reality: A WHERE condition on the right table runs after the join and removes the NULL-padded rows. The LEFT JOIN becomes an INNER JOIN, silently.
myth: NOT IN and NOT EXISTS mean the same thing.
reality: If the NOT IN list contains one NULL, NOT IN returns zero rows. In Postgres 18 it also cannot run as an anti-join, so with a big list it re-scans the list for every outer row.
myth: A CTE is always an optimization fence (it runs alone, and outer filters cannot reach into it).
reality: True before Postgres 12. Now a CTE is inlined when it is not recursive, is a plain SELECT with no volatile functions, and is referenced once.

## EXPLAIN
==Logical order: FROM/JOIN -> WHERE -> GROUP BY -> HAVING -> SELECT -> DISTINCT -> ORDER BY -> LIMIT.== ==A column alias is born in SELECT, so WHERE and HAVING cannot use it.== ORDER BY can, but only as a bare name (ORDER BY fee + 0 fails). Postgres also accepts it in GROUP BY, as an extension. The planner may execute in any physical order that gives the same result.

A join is a Cartesian product filtered by the condition. Outer joins then add back unmatched rows, padded with NULL, so a LEFT JOIN keeps at least one row per left row.

==In an outer join, a filter on the nullable (right) side goes in ON. A filter on the preserved (left) side goes in WHERE.== Exception: the anti-join "LEFT JOIN ... WHERE right.id IS NULL" removes padded rows on purpose.

==Fan-out: joining two one-to-many branches multiplies their rows, so every SUM is inflated. Aggregate each branch to one row per key first, then join.== Check: run COUNT(*) before and after you add a join. Adding DISTINCT to hide duplicate rows is not a fix: it hides the bug, and SUM(DISTINCT amount) also drops two real payments of the same amount.

==NOT IN with one NULL in the list returns zero rows. Use NOT EXISTS.== NOT IN is "!= every value": x != NULL is UNKNOWN, and TRUE AND UNKNOWN is UNKNOWN. IN is safe because TRUE OR UNKNOWN is TRUE. NULL damage appears under negation.

==COUNT(*) counts rows. COUNT(col) and AVG(col) skip NULLs.== ==SUM of zero rows is NULL: write COALESCE(SUM(x), 0).== x / NULLIF(y, 0) gives NULL instead of a division error.

==integer / integer truncates: a success rate written as COUNT(*) FILTER (...) / COUNT(*) returns 0. Write 100.0 * ... or cast to numeric.==

==Time ranges: created_at >= '2026-08-01' AND created_at < '2026-09-01'. BETWEEN '2026-08-01' AND '2026-08-31' drops everything after midnight on the 31st.==

WHERE removes rows before grouping, HAVING removes groups after it. A condition without an aggregate belongs in WHERE (the planner moves it there anyway). GROUP BY puts all NULLs into one group. COUNT(*) FILTER (WHERE status = 'SUCCESS') AS ok, COUNT(*) AS total gives both numbers in one row.

==Postgres 12+ inlines a CTE when it is not recursive, is a plain SELECT with no volatile functions, and is referenced once. MATERIALIZED / NOT MATERIALIZED override this.==

A recursive CTE is a loop: run the anchor, then run the recursive part on the previous iteration's rows until an iteration adds nothing. With UNION ALL on a graph with a cycle it never stops. Fix: a depth limit, or the CYCLE clause (Postgres 14+).

Data-modifying CTEs share one snapshot with the main query: WITH u AS (UPDATE ...) SELECT FROM the same table shows the OLD rows. Only RETURNING shows the new ones.

LATERAL runs a subquery once per left row (top-N per group). Never use NATURAL JOIN: a new column with the same name in both tables silently changes the join.

## CONTRAST
title: WHERE vs ON in a LEFT JOIN
ON decides what counts as a match (unmatched left rows survive, padded with NULL). WHERE runs after the join and throws away any row where the condition is not TRUE, including the padded rows.

## REAL WORK
- "Include the zeros" reports (merchants with no sales) break when a filter moves from ON to WHERE.
- Dashboards that are k times too high come from fan-out. Aggregate, then join.
- Churn and reconciliation lists use anti-joins: NOT EXISTS, never NOT IN over a nullable column.
- Success rates: 100.0 * COUNT(*) FILTER (WHERE status = 'SUCCESS') / COUNT(*). Without 100.0 it is integer division and returns 0.
- Monthly reports: half-open ranges, never BETWEEN on a timestamp.

## PREDICT
q: SELECT amount * 0.02 AS fee ... WHERE fee > 150. Does it run? And ORDER BY fee + 0?
a: Both fail: column "fee" does not exist. ORDER BY fee (bare) works, and so does GROUP BY fee.
q: Merchants with their 7-day settlement total, filter in ON vs in WHERE. Same row count?
a: No. 2000 vs 1309. The WHERE version silently dropped 691 merchants.
q: Merchant 300 has 571 transactions and 21 settlements. Join both, SUM(t.amount). Correct?
a: No. 571 x 21 = 11,991 rows after the join, and the total is exactly 21 times too big (40.2M instead of 1.92M).
q: "Customers who never paid merchant 50": NOT IN vs NOT EXISTS. Row counts?
a: NOT IN: 0. NOT EXISTS: 98,162. Merchant 50 has payments with a NULL customer_id.
q: COUNT(*) vs COUNT(customer_id) on transactions?
a: 1,000,000 vs 949,590. The difference is the anonymous payments.
q: Success rate as COUNT(*) FILTER (...) / COUNT(*)?
a: 0. With 100.0 * ...: 90.02.
q: August payments with BETWEEN '2026-08-01' AND '2026-08-31' vs a half-open range?
a: 82,395 vs 85,149. BETWEEN lost 2,754 payments from 31 August.
q: NOT IN against ALL transactions (1M rows). How long?
a: Still running after 3 minutes. NOT EXISTS is a hash anti-join and finishes in well under a second.

## DIAGRAM
Evaluation-order pipeline; the fan-out picture (1 merchant x 3 txns x 2 settlements); LEFT JOIN rows killed by WHERE; the NOT IN truth trace.

## MEME
template: scooby
1: LEFT JOIN settlements
2: ... WHERE s.settled_on >= '2026-09-19'
4: INNER JOIN (691 merchants gone)

## RECALL
- Write the logical evaluation order. Why does WHERE fee > 150 fail when ORDER BY fee works?
- In a LEFT JOIN, where does a filter on the right table go, and what happens if you put it in WHERE?
- A dashboard joins transactions and settlements to merchants and sums both. What goes wrong, and how do you fix it? Why is DISTINCT not the fix?
- NOT IN (subquery) returns 0 rows. Explain it with three-valued logic. What do you write instead?
- COUNT(*) gives 1,000,000 and COUNT(customer_id) gives 949,590. What are the missing rows?
- What does SUM return over zero rows, and how do you protect a report from it?
- A success rate query returns 0. What is the bug?
- Why does BETWEEN lose data on a timestamp column? What do you write instead?
- When does Postgres 12+ inline a CTE, and how do you override it?
- Why does a recursive CTE with UNION ALL loop forever on a graph with a cycle? How do you stop it?
- The Scooby meme: why is the ghost really an INNER JOIN, and where do you move the filter?

# TOPIC 1.6 | window-functions | Window Functions: Ranking, LAG/LEAD, Frames | PRACTICAL
why_label: Top-N per group, running totals, deduplication and sessions are everyday queries.
hook: You add ORDER BY inside OVER() to sort your ranks. What else did that ORDER BY silently change?
lab: 1.6-window-functions.sql

## MYTH
myth: ORDER BY inside OVER() only sets the order.
reality: It also switches on the default frame, which ends at the current row's last peer (peers = rows with the same ORDER BY value, that is, ties). A total becomes a running total. And it does NOT order the output.
myth: You can write WHERE rn <= 3 on a ROW_NUMBER() column.
reality: Window functions run after WHERE, so rn does not exist yet. Compute it in a CTE, then filter outside. Postgres 15+ stops the window early for that filter (a "Run Condition").

## EXPLAIN
==A window function aggregates WITHOUT collapsing rows: every input row stays in the output.== GROUP BY changes the grain; a window does not.

==Window functions run after WHERE, GROUP BY and HAVING, and before DISTINCT, ORDER BY and LIMIT. To filter on one: CTE first, WHERE outside.== Postgres has no QUALIFY.

OVER answers three questions: PARTITION BY (which rows belong to me), ORDER BY (in what sequence), the frame (which slice counts).

==Ties on 100, 90, 90, 80: ROW_NUMBER 1,2,3,4; RANK 1,2,2,4 (gap); DENSE_RANK 1,2,2,3 (no gap).== Exactly N rows per group: ROW_NUMBER. Top N including ties: RANK. The Nth distinct value: DENSE_RANK.

==Give ROW_NUMBER a tiebreaker column (ORDER BY amount DESC, txn_id). Without one, the tie is broken arbitrarily and can change after a plan change.==

==OVER() without ORDER BY: every row gets the partition total. With ORDER BY: a running total, and tied rows (peers) share one value.== The default frame is RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW, and in RANGE mode "current row" means the last peer. For row-by-row accumulation, write ROWS explicitly.

==ORDER BY inside OVER() orders rows for the function only. The query output has no order until you add an outer ORDER BY.==

==LAST_VALUE under the default frame returns the current row (its last peer). Fix: ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING, or FIRST_VALUE with DESC.==

The last 7 rows: ROWS. The last 7 days: RANGE with an interval.

LAG gives NULL on the first row of a partition, LEAD on the last (or the third argument, the default).

==Sessions: flag = 1 when the gap is > 30 min, SUM(flag) OVER (ORDER BY t) = session id, then GROUP BY it.== The general trick: turn "these rows belong together" into a value that is constant across them, then group by it.

==Postgres only: SELECT DISTINCT ON (user_id) * ... ORDER BY user_id, created_at DESC gives the latest row per user. ORDER BY must start with the DISTINCT ON columns.== For top-N with N > 1, use ROW_NUMBER.

WindowAgg needs its input sorted. An index on (partition key, order key) removes the Sort only if the plan reads the index in order (Index Scan or Index Only Scan). A Bitmap Heap Scan reads pages in physical order, so the Sort comes back. Window functions with the same PARTITION BY and ORDER BY share one sort, named or not.

## CONTRAST
title: ROWS vs RANGE
ROWS counts physical rows: CURRENT ROW is exactly this row. RANGE counts by value: CURRENT ROW means "through my last tied peer", and an offset is a value distance such as INTERVAL '7 days'.

## REAL WORK
- Top-N per group (latest 3 orders per user), running balances, share of total, moving averages.
- Dedup: ROW_NUMBER() OVER (PARTITION BY key ORDER BY id), delete rn > 1, then ADD the UNIQUE constraint so it cannot happen again (1.1).
- Sessionization of events and logins with LAG plus a running SUM.
- If EXPLAIN shows a big Sort under WindowAgg, an index on (partition key, order key) can remove it.

## PREDICT
q: ROW_NUMBER, RANK, DENSE_RANK on salaries 100, 90, 90, 80?
a: 1,2,3,4 / 1,2,2,4 / 1,2,2,3.
q: SELECT ... row_number() ... AS rn FROM transactions WHERE rn <= 3. Does it run?
a: No: column "rn" does not exist.
q: Merchant 1 has 10 settlements on 31 March. Running total with the default frame vs ROWS?
a: Default: all 10 rows show 266,160.03. ROWS steps: 40,197.50, 49,269.71, 65,283.95 ... and only the last row agrees.
q: LAST_VALUE(amount) OVER (ORDER BY txn_id). What does each row show?
a: Its own amount. With the full ROWS frame, every row shows 1,142.46.
q: row_number() OVER (ORDER BY amount DESC), outer ORDER BY txn_id. Is rn printed as 1, 2, 3?
a: No: 58, 237, 386, 343, 47.
q: 45 logins of the busiest customer, a gap > 30 minutes starts a new session. How many sessions?
a: 10.
q: Window over merchant 500 with an index on (merchant_id, created_at). Sort or no Sort?
a: Only index columns selected: Index Only Scan, no Sort. With txn_id and amount also selected: Bitmap Heap Scan, and the Sort is back.

## DIAGRAM
GROUP BY vs window; the frame on a tie with peers; the worked sessionization table; where the window runs.

## MEME
template: anakin
1: I added ORDER BY inside OVER()
2: just to sort the rows, right?
3: (silence)
4: just to sort the rows... right?

## RECALL
- GROUP BY vs a window function, in one sentence.
- Why does WHERE rn <= 3 fail on a ROW_NUMBER column, and what is the fix?
- Give ROW_NUMBER, RANK and DENSE_RANK for 100, 90, 90, 80. Top 3 per department: which one if you must return exactly 3 rows, and which one if ties must all be included?
- A dedup job deletes rn > 1 with no tiebreaker and runs twice. What can go wrong?
- What is a peer? What is the default frame, and what changes when you add ORDER BY inside OVER?
- Does ORDER BY inside OVER() order the query output?
- Why does LAST_VALUE return the current row, and what are the two fixes?
- Describe the sessionization trick in one line.
- Latest order per user in Postgres, in one short query?
- Anakin's silence: what did ORDER BY inside OVER() switch on, and what happens to SUM(amount)?
