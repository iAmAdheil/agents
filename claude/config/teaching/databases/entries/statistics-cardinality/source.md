---
slug: statistics-cardinality
title: Statistics & Cardinality Estimation — Why Estimates Go Wrong
topic: databases
bloom-level: some
created: 2026-09-01
updated: 2026-09-01
published: null
related: [query-planning, explain-analyze, join-algorithms, btree-indexes, composite-indexes, partial-and-expression-indexes, table-bloat-and-autovacuum, clustered-vs-nonclustered-indexes]
tags: [statistics, cardinality-estimation, selectivity, pg-stats, pg-statistic, analyze, autovacuum, null-frac, n-distinct, most-common-vals, most-common-freqs, histogram-bounds, correlation, clustering-factor, default-statistics-target, alter-table-set-statistics, sampling, random-sample, independence-assumption, correlated-columns, create-statistics, extended-statistics, functional-dependencies, mcv-list, ndistinct-statistics, expression-statistics, expression-index, join-selectivity, estimate-compounding, skew, data-skew, stale-statistics, interview-priority]
sources:
  - title: "PostgreSQL Documentation — 76.1. Row Estimation Examples"
    url: "https://www.postgresql.org/docs/current/row-estimation-examples.html"
  - title: "PostgreSQL Documentation — 14.2. Statistics Used by the Planner"
    url: "https://www.postgresql.org/docs/current/planner-stats.html"
  - title: "PostgreSQL Documentation — 53.29. pg_stats"
    url: "https://www.postgresql.org/docs/current/view-pg-stats.html"
  - title: "PostgreSQL Documentation — CREATE STATISTICS"
    url: "https://www.postgresql.org/docs/current/sql-createstatistics.html"
---

## Answer

[[query-planning]] ended on one claim: cost is arithmetic on top of cardinality, so a wrong row count corrupts every decision above it. [[explain-analyze]] gave you the instrument that exposes the wrong row count. This entry is the mechanism underneath both — **how the number is produced, and the four specific ways it breaks.**

The whole problem in one line:

> **The planner must predict how many rows a condition will match, without looking at the data — using a small random sample taken at some earlier moment.**

Everything follows from that sentence. The prediction is called **selectivity**: the fraction of rows a condition keeps.

```
estimated rows = table cardinality x selectivity
```

Get selectivity right and the plan is usually right. Get it wrong and no amount of index tuning or join-type forcing will save the query.

---

## Part 1 — What is actually stored

Two catalogs, both populated **offline** by `ANALYZE`, never live.

**`pg_class`** holds table-level counts — `reltuples` (row count) and `relpages` (page count). "For efficiency reasons, `reltuples` and `relpages` are not updated on-the-fly, and so they usually contain somewhat out-of-date values."

**`pg_statistic`**, readable through the `pg_stats` view, holds per-column distribution data. The columns that drive estimation:

| Column | Meaning (docs) |
|---|---|
| `null_frac` | "Fraction of column entries that are null" |
| `n_distinct` | number of distinct values — see the sign rule below |
| `most_common_vals` | "A list of the most common values in the column" |
| `most_common_freqs` | "the frequencies of the most common values, i.e., number of occurrences of each divided by total number of rows" |
| `histogram_bounds` | "A list of values that divide the column's values into groups of **approximately equal population**" |
| `correlation` | "Statistical correlation between physical row ordering and logical ordering of the column values", from -1 to +1 |

Three of these deserve unpacking.

**`n_distinct` has a sign convention that is genuinely useful:**

> "If greater than zero, the estimated number of distinct values in the column. If less than zero, the negative of the number of distinct values divided by the number of rows. (The negated form is used when `ANALYZE` believes that the number of distinct values is likely to increase as the table grows; the positive form is used when the column seems to have a fixed number of possible values.) For example, **-1 indicates a unique column** in which the number of distinct values is the same as the number of rows."

So `n_distinct = 4` means a genuinely fixed domain (a status enum). `n_distinct = -1` means unique (an id). `n_distinct = -0.3` means distinct values are roughly 30% of rows and are expected to keep growing with the table. The negative form is a *ratio*, so it survives table growth; the positive form does not.

**`histogram_bounds` are equal-population, not equal-width.** Each bucket holds roughly the same *number of rows*, so the buckets are narrow where data is dense and wide where it is sparse. That is what lets a fixed number of buckets describe a skewed distribution. Note also that "The values in `most_common_vals`, if present, are omitted from this histogram calculation" — MCVs and the histogram are complementary, not overlapping.

**`correlation` is the clustering factor** from [[clustered-vs-nonclustered-indexes]], stored as a number: "When the value is near -1 or +1, an index scan on the column will be estimated to be cheaper than when it is near zero, due to reduction of random access to the disk." A column whose physical order matches its logical order can be range-scanned with sequential I/O. A shuffled one cannot.

---

## Part 2 — The four formulas

These are worth being able to reproduce. They are the entire estimation engine for simple predicates, and each one shows you exactly where it can break.

### 1. Equality on a common value — read the frequency directly

If the value appears in `most_common_vals`, the answer is already stored:

```
selectivity = mcf[i]
```

For `stringu1 = 'CRAAAA'` with a stored frequency of `0.003`:

```
rows = 10000 * 0.003 = 30
```

**This is exact-ish and rarely wrong** — which is the point of keeping an MCV list at all. It is how the planner handles skew: the frequent values get individual, measured frequencies rather than an average.

### 2. Equality on a value *not* in the MCV list — divide the remainder

```
selectivity = (1 - sum(mcv_freqs)) / (n_distinct - num_mcv)
```

> "add up all the frequencies for the MCVs and subtract them from one, then divide by the number of *other* distinct values. **This amounts to assuming that the fraction of the column that is not any of the MCVs is evenly distributed among all the other distinct values.**"

That last sentence names the assumption and therefore the failure mode. Worked:

```
selectivity = (1 - 0.03033333) / (676 - 10) = 0.0014559
rows        = 10000 * 0.0014559 = 15
```

**Where it breaks:** when the tail is *not* uniform. If your MCV list holds 100 entries but the distribution has 500 heavily-skewed values, values ranked 101 to 500 all get the same averaged estimate — badly low for the frequent ones. Raising the statistics target extends the MCV list and directly fixes this.

### 3. Range conditions — walk the histogram

```
selectivity = (1 + (value - bucket[i].min)/(bucket[i].max - bucket[i].min)) / num_buckets
```

> "The histogram divides the range into equal frequency buckets, so all we have to do is locate the bucket that our value is in and count *part* of it and *all* of the ones before."

For `unique1 < 1000` against bounds `{0,993,1997,3050,...}`:

```
selectivity = (1 + (1000 - 993)/(1997 - 993))/10 = 0.100697
```

The value falls just inside bucket 2, so one full bucket plus a small fraction of the next, out of ten.

**Where it breaks:** interpolation *within* a bucket assumes the values are uniformly spread inside it. With only 100 buckets by default, a bucket can span a large range, and a query hitting a dense spike inside a wide bucket gets a poor estimate. This is also why **estimates degrade at the edges** — a `WHERE created_at > now() - interval '1 hour'` on data inserted continuously falls past the last histogram bound, which was computed at the last `ANALYZE`.

### 4. Combining conditions — multiply, and assume independence

```
selectivity = selectivity(cond_1) * selectivity(cond_2)
```

> "**The planner assumes that the two conditions are independent**, so that the individual selectivities of the clauses can be multiplied together."

```
selectivity = 0.100697 * 0.0014559 = 0.0001466
rows        = 10000 * 0.0001466 = 1
```

**This is the single most consequential assumption in the whole system, and it is frequently false.** Treated in Part 3.

### Join selectivity

```
selectivity = (1 - null_frac1) * (1 - null_frac2) / max(num_rows1, num_rows2)
rows        = (outer_cardinality * inner_cardinality) * selectivity
```

> "subtract the null fraction from one for each of the relations, and divide by the row count of the larger relation."

Note the structure: it starts from the **Cartesian product** and multiplies down — exactly the mental model of joins from [[sql-fundamentals]]. And note that `null_frac` enters directly, because NULLs never match an equijoin.

---

## Part 3 — The four ways estimates go wrong

Every bad estimate you will meet is one of these.

### Failure 1 — Stale statistics

`ANALYZE` runs on a schedule, not on every write. Between runs the table can change completely. The classic shape: a nightly bulk load at 02:00 leaves the planner reasoning about yesterday's table until autovacuum's `ANALYZE` catches up.

The tell in `pg_stat_user_tables` is `last_analyze` / `last_autoanalyze` versus `n_mod_since_analyze`. This is also where [[table-bloat-and-autovacuum]] connects: autovacuum triggers `ANALYZE` on a *fraction-of-rows-changed* threshold, so a very large table can accumulate an enormous absolute number of changes before crossing a percentage threshold.

**Fix:** run `ANALYZE`, or lower `autovacuum_analyze_scale_factor` for the table.

### Failure 2 — The independence assumption meeting correlated columns

The formula multiplies. Real data correlates.

```sql
WHERE city = 'Mumbai' AND state = 'Maharashtra'
```

Each is, say, 2% selective. The planner computes `0.02 × 0.02 = 0.0004` and estimates 4 rows in a million-row table. The truth is 20,000 — every Mumbai row is a Maharashtra row, so the second condition removes nothing at all. **The estimate is 5,000× low**, and a 4-row estimate is exactly what selects a nested loop that then runs 20,000 times.

Note the direction: **the independence assumption almost always *underestimates***, because multiplying two fractions makes them smaller. And underestimates are the dangerous direction, because they select nested loops.

**Fix — extended statistics:**

```sql
CREATE STATISTICS s_city_state (dependencies, mcv) ON city, state FROM addresses;
ANALYZE addresses;
```

> "Without functional-dependency statistics, the planner would assume that the two `WHERE` conditions are independent, and would multiply their selectivities together to arrive at a much-too-small row count estimate. With such statistics, the planner recognizes that the `WHERE` conditions are redundant and does not underestimate the row count."

The three kinds, and what each is for:

| Kind | Fixes |
|---|---|
| `dependencies` | functional dependencies — "city implies state". Corrects multiplied selectivities on correlated equality predicates. |
| `mcv` | multi-column MCV list. "gives the planner more detailed information about the specific values that commonly appear in the table, as well as an upper bound on the selectivities of combinations of values that do not appear" |
| `ndistinct` | distinct-count for a *group* of columns. Mainly improves `GROUP BY` estimates on multiple columns. |

`CREATE STATISTICS` alone does nothing — the object is empty until `ANALYZE` populates it.

### Failure 3 — Opaque expressions

The planner has statistics on **columns**, not on arbitrary expressions.

```sql
WHERE lower(email) = 'a@b.com'      -- no stats for lower(email)
WHERE amount * 1.18 > 5000          -- no stats for the product
WHERE my_udf(x) = 42                -- no stats at all
```

With nothing to consult, it falls back to a hardcoded default guess. The estimate is then unrelated to the data.

**Fix — an expression index**, which creates both an access path *and* a statistics entry for the expression:

```sql
CREATE INDEX idx_email_lower ON customers (lower(email));
ANALYZE customers;
```

This is the second, less-discussed benefit of the expression indexes in [[partial-and-expression-indexes]]: you get the statistics whether or not the plan ends up using the index. Extended statistics can also carry expressions — "Univariate expression statistics are built automatically if the statistics definition includes any complex expressions rather than just simple column references."

### Failure 4 — Sampling error and insufficient resolution

> "Entries in `pg_statistic` are updated by the `ANALYZE` and `VACUUM ANALYZE` commands, and are **always approximate even when freshly updated**."

`ANALYZE` reads a random sample, not the table. `default_statistics_target` is 100 by default, which means roughly 100 MCV entries and 100 histogram buckets, sampled from about 300 × target rows.

For a well-behaved column that is plenty. For a column with hundreds of meaningfully-skewed values, or a heavily non-uniform range, 100 buckets is too coarse.

**Fix — raise the target, per column rather than globally:**

```sql
ALTER TABLE transactions ALTER COLUMN merchant_id SET STATISTICS 1000;
ANALYZE transactions;
```

> "Raising the limit might allow more accurate planner estimates to be made, particularly for columns with irregular data distributions, at the price of consuming more space in `pg_statistic` and slightly more time to compute the estimates."

Raise it on the specific columns that appear in `WHERE` clauses and estimate badly. Raising `default_statistics_target` globally slows every `ANALYZE` on every column for benefit you only need in a few places.

---

## Part 4 — Why errors compound

A single 10× error at a leaf is survivable. The danger is that estimates **multiply upward through the join tree**.

```
Scan on A     est 100      actual 1,000        (10x low)
Scan on B     est 100      actual 1,000        (10x low)
Join A,B      est 10,000   actual 1,000,000    (100x low)
Join with C   est 1e6      actual 1e9          (1000x low)
```

Each join multiplies the cardinalities of its inputs, so the *relative* errors multiply too. This is why:

1. **You must find the lowest node where the divergence begins** — the rule from [[explain-analyze]]. Upper-node errors are usually inherited, not generated.
2. **Deep join trees are fragile.** A 10-way join can be catastrophically mis-estimated even when every individual column's statistics are good.
3. **Underestimates hurt more than overestimates.** An underestimate selects a nested loop, whose cost then scales with the *actual* row count — unbounded. An overestimate selects a hash join, which merely spills. The asymmetry from [[join-algorithms]], with its cause now visible.

---

## Part 5 — The diagnostic workflow

Given a query with a bad estimate, in order:

**1. Confirm where the error starts.**

```sql
EXPLAIN (ANALYZE, BUFFERS) SELECT ...;
```

Find the lowest node where estimated and actual `rows=` diverge sharply.

**2. Check whether the statistics are simply stale.**

```sql
SELECT last_analyze, last_autoanalyze, n_mod_since_analyze
FROM pg_stat_user_tables WHERE relname = 'transactions';

ANALYZE transactions;   -- then re-run EXPLAIN ANALYZE
```

Always do this before anything cleverer. It is the most common cause and the cheapest fix.

**3. Look at what the planner believes.**

```sql
SELECT attname, null_frac, n_distinct, correlation,
       most_common_vals, most_common_freqs
FROM pg_stats
WHERE tablename = 'transactions' AND attname = 'merchant_id';
```

Reading this against reality is the core skill. If `n_distinct` says 40 and the table really has 4,000 merchants, that alone explains a 100× error.

**4. Classify the failure and apply the matching fix.**

| Symptom | Cause | Fix |
|---|---|---|
| `ANALYZE` fixes it | stale | tune autovacuum for that table |
| Multi-column `AND`, estimate far too low | correlated columns | `CREATE STATISTICS (dependencies, mcv)` |
| Predicate wraps a function or expression | no expression stats | expression index, or expression stats |
| Skewed column, estimate off for rarer values | MCV list too short | `SET STATISTICS 1000` on that column |
| `n_distinct` visibly wrong | sampling missed the distribution | raise the target, or set `n_distinct` manually via `ALTER TABLE` |

---

## What to carry

1. **`estimated rows = cardinality x selectivity`.** Everything else is how selectivity gets computed.
2. **MCV for common values, histogram for ranges, and a flat average for everything else.** The flat average is where skew goes wrong.
3. **Conditions are multiplied under an independence assumption**, which is false for correlated columns and almost always produces an **underestimate**.
4. **Statistics are a stale random sample, and approximate by design.**
5. **Errors multiply upward through joins**, and underestimates are the dangerous direction because they select nested loops.
6. **Check `ANALYZE` freshness before anything else.**
