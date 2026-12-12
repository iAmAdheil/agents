# SECTION 5 | Application Patterns
board: 05 - Application Patterns
subtitle: How application code talks to the database. For now, one pattern: the N+1 query problem, the most common ORM performance bug.
- ORM = Object-Relational Mapper: a library that turns rows into objects (Django ORM, ActiveRecord, SQLAlchemy, Hibernate, Prisma).
- lazy loading = the ORM fetches a related object only when your code first touches it. The default in most ORMs.
- eager loading = the ORM fetches related objects in advance (a JOIN or a second batched query).
- round trip = one request from the app to the database and its answer: network + parse + plan + execute.
- to-one / to-many = a relation where each row has at most one related row (order -> customer) / many related rows (customer -> orders).
- pg_stat_statements = an extension that counts calls and time per normalized query (constants replaced by $1). It must be in shared_preload_libraries (a restart); managed Postgres usually has it on.
- slow-query log = the server log of statements slower than log_min_duration_statement. Fast queries never appear in it.
- connection pool = a fixed set of open database connections. Each request borrows one; when all are busy, new requests wait.
- Nested Loop = a join plan inside Postgres: for each outer row, look up the matching inner rows (2.9).
- APM trace = a timeline of one web request, with one bar (span) per database query.
- DataLoader = a GraphQL helper that collects the ids asked for in one event-loop tick and sends one IN query.
- Unix socket = a connection to a server on the same machine: no network in between.

# TOPIC 5.1 | n-plus-1-query-problem | The N+1 Query Problem | PRACTICAL
why_label: The most common way an ORM makes a page slow. It is invisible in development and in the slow-query log.
hook: A page lists orders with the customer's name. In development (10 orders) it takes 5 ms. In production (200 orders, the database across the network) it takes 300 ms, and no single query is slow. Why?
lab: 5.1-n-plus-1.sql

## MYTH
myth: If no query is slow, the database is not the problem.
reality: In the lab each of the 200 merchant lookups was a fast primary-key read, so no slow-query log would show them. Together, 201 round trips took 13.1 ms; one JOIN took 0.7 ms. Over a real network each round trip adds ~0.2-1 ms (same zone less, across zones more).
myth: JOINs are slow, so load related rows one by one.
reality: A JOIN is one round trip. For a to-many relation, its main cost is ROW DUPLICATION: in the lab 50 customers joined to their transactions gave 460 rows, each customer repeated 9.2 times.

## EXPLAIN
==N+1 = 1 query for the list + 1 query PER row for its related object. 1 or 2 queries would do.== It comes from lazy loading inside a loop: for order in orders: order.customer.name. The lab has the same shape: transaction -> merchant.

==The cost is round trips, not work. Each query pays network + parse + plan + execute (and ORM time to build and map it).== Time grows with N, so 10 test rows hide it and 10,000 production rows expose it. ==The loop holds a pooled connection the whole time: with many users at once, the pool runs out and new requests wait.==

==To-ONE fix: a JOIN. 1 query.== Django select_related, Rails eager_load, SQLAlchemy joinedload. Rails includes picks a JOIN or a second query for you; Rails joins only FILTERS and does not load the relation, so the N+1 stays.

==To-MANY fix: a second batched query, WHERE parent_id = ANY(...). 2 queries for any N, each row once.== Django prefetch_related, Rails preload, SQLAlchemy selectinload. The app joins the two results with a hash map. Send the ids as ONE array parameter (= ANY($1)), not IN ($1, ..., $n): one plan, and no bind-parameter limit.

==JOIN two to-many relations and the rows MULTIPLY.== In the lab: 4,660 rows (50 customers x their transactions x their logins), against 460 + 496 with two batched queries.

==Detect it by COUNTING queries: one normalized query with calls = N in pg_stat_statements.== In the lab: calls = 200. Also: APM traces with N identical spans, django-debug-toolbar, the bullet gem (Rails), a test that asserts the query count. Stronger: make lazy loading an ERROR in tests (Rails strict_loading, SQLAlchemy lazy="raise").

==GraphQL: every nested resolver is a loop, so N+1 is the default. DataLoader batches the ids into one IN query.== Postgres can also return nested data in ONE query: a json_agg subquery per parent, where the "loop" runs inside the database (microseconds per row, no round trips).

"Eager" is not "joined": JPA/Hibernate loads @ManyToOne eagerly by default, and a JPQL query then fetches each parent with its own SELECT (use JOIN FETCH). N+1 WRITES exist too: save() in a loop = N round trips and N commits (use bulk insert or COPY). Do not eager-load everything by reflex: loading relations you do not use wastes memory and I/O. Fix N+1 where N can grow or the page is hot.

## CONTRAST
title: App loop vs Nested Loop join
The same shape: fetch a set, then look something up once per row. A Nested Loop inside Postgres does each lookup in microseconds, in memory, and the planner can choose something better. An app-side N+1 does each lookup as a network round trip (~1000x more), and no planner can see it.

## REAL WORK
- In code review, look for a relation used inside a loop over query results (templates and serializers count).
- Add a query-count assertion to tests of list pages and API endpoints (Django assertNumQueries), or make lazy loads raise in tests (strict_loading, lazy="raise").
- In production, sort pg_stat_statements by calls: a cheap query with huge calls is an N+1 candidate.
- Pagination does not fix N+1; it only caps N.

## PREDICT
q: Load the last 200 transactions, then each merchant's name with its own query. How many queries, and how long, against one JOIN?
a: 201 queries in 13.1 ms, against 1 JOIN in 0.7 ms (on a laptop with a Unix socket; over a network the gap is far bigger).
q: What does pg_stat_statements show after the loop?
a: One line: "SELECT name FROM merchants WHERE merchant_id = $1" with calls = 200.
q: 50 customers JOINed to their transactions: how many rows, and how often is each customer repeated?
a: 460 rows; each customer 9.2 times on average.
q: The same 50 customers JOINed to transactions AND logins?
a: 4,660 rows, against 460 transactions + 496 logins if you load each relation separately.

## DIAGRAM
Two timelines between an app box and a database box. N+1: one arrow for the list, then a comb of 200 thin arrows (each ~1 ms over a network). Fixed: one fat arrow (JOIN) for to-one; two arrows (list + IN batch) for to-many. Below, a row-explosion picture: one customer row multiplied into a grid of transactions x logins.

## MEME
template: uncanny
1: 10 rows in dev: 11 queries, 5 ms
2: 1,000 rows: 1,001 queries, ~1 s
3: 10,000 rows in prod: 10,001 queries, ~10 s
4: Black Friday: every pooled connection is stuck in the loop

## RECALL
- What is N+1, and which ORM default causes it?
- Why is each query fast but the page slow? What exactly does each extra query cost?
- Fix for a to-one relation? For a to-many relation? Name the ORM method for each in one ORM you know.
- Why is a batched IN query better than a JOIN for to-many relations?
- What happens when you JOIN two to-many relations at once? Give the lab's numbers.
- How do you detect N+1 in production, when the slow-query log shows nothing?
- Why is GraphQL especially prone to N+1, and what does DataLoader do?
- The Mr. Incredible meme: what grows from panel to panel, and why does panel 4 mention the pool?
- Why can JPA's EAGER default and Rails joins still give you N+1?
