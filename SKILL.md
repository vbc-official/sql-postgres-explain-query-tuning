---
name: sql-postgres-explain-query-tuning
description: >-
  Use when: A production PostgreSQL query exceeds latency budgets or triggers high CPU/IOPS utilization. Diagnoses slow PostgreSQL queries by reading EXPLAIN (ANALYZE, BUFFERS) execution plans, spotting row-estimation skew, and eliminating expensive scans and spills. Produces: Before-and-after EXPLAIN (ANALYZE, BUFFERS) comparison report with buffer and latency deltas. | Kích hoạt khi cần: Phân tích Kế hoạch Truy vấn PostgreSQL với EXPLAIN (ANALYZE, BUFFERS) - Chẩn đoán truy vấn PostgreSQL chậm bằng cách đọc kế hoạch thực thi EXPLAIN (ANALYZE, BUFFERS), phát hiện sai lệch ước lượng dòng và loại bỏ quét bảng hoặc tràn đĩa tốn kém..
---

# PostgreSQL Query Plan Analysis with EXPLAIN (ANALYZE, BUFFERS) (Phân tích Kế hoạch Truy vấn PostgreSQL với EXPLAIN (ANALYZE, BUFFERS))

> **Language Rule / Quy tắc ngôn ngữ:** Respond in the user's language (English or Vietnamese) or bilingually when requested.
> **Category / Danh mục:** Database & SQL Engineering | **Repository:** `vbc-official/sql-postgres-explain-query-tuning`
> **VI Summary:** Chẩn đoán truy vấn PostgreSQL chậm bằng cách đọc kế hoạch thực thi EXPLAIN (ANALYZE, BUFFERS), phát hiện sai lệch ước lượng dòng và loại bỏ quét bảng hoặc tràn đĩa tốn kém.

## 1. When to Use / Khi nào kích hoạt
- A production PostgreSQL query exceeds latency budgets or triggers high CPU/IOPS utilization.
- The planner chooses a Nested Loop or Sequential Scan despite an existing index.
- Preparing performance regression checks before deploying complex joins or reporting queries.

## 2. Core Principles & Standards / Nguyên tắc & Tiêu chuẩn
- Always inspect EXPLAIN (ANALYZE, BUFFERS, TIMING) rather than plain EXPLAIN so actual row counts, loops, and I/O hits are visible.
- Compare estimated rows against actual rows at every node; a >= 10x mismatch signals stale statistics or correlated columns.
- Optimize total buffer reads (shared hit + shared read) and temp disk spills, not just wall-clock time on a warm cache.

## 3. Required Inputs / Dữ liệu đầu vào
| Input Field | Requirement & Format |
| :--- | :--- |
| **Target SQL Query** | Parameterized query text with representative bind values. |
| **EXPLAIN Output** | Full output of EXPLAIN (ANALYZE, BUFFERS, VERBOSE) from production-like data volume. |
| **Table & Index Definitions** | Output of \d+ table_name including row counts, indexes, and extended statistics. |
| **Session Settings** | work_mem, random_page_cost, effective_cache_size, and max_parallel_workers_per_gather. |

## 4. Step-by-Step Workflow / Quy trình thực hiện
### Step 1: Capture Baseline Plan Safely
  - Run EXPLAIN (ANALYZE, BUFFERS) inside a rolled-back transaction (BEGIN; ... ROLLBACK;) if the query mutates data.
  - Record total execution time, planning time, shared hit/read blocks, and temp read/written blocks.

### Step 2: Locate the Dominant Cost Node
  - Read the plan bottom-up and inside-out to find the node consuming the highest inclusive minus child time.
  - Multiply actual rows by loops on inner Nested Loop children to reveal hidden O(N*M) amplification.

### Step 3: Diagnose Cardinality Estimation Skew
  - Check where estimated rows diverge from actual rows by more than an order of magnitude.
  - Run ANALYZE on skewed tables or create CREATE STATISTICS (dependencies, ndistinct, mcv) for correlated filter columns.

### Step 4: Eliminate Non-SARGable Predicates and Spills
  - Rewrite predicates that wrap indexed columns in functions (e.g., DATE(created_at) = ...) into half-open range predicates (>= and <).
  - Inspect Sort Method: external merge Disk or Hash Batches > 1 and tune query structure or session work_mem.

### Step 5: Verify Improved Plan and Buffer Reduction
  - Re-run EXPLAIN (ANALYZE, BUFFERS) after index or query changes and confirm shared buffer reads dropped significantly.
  - Test with both cold-cache and hot-cache scenarios plus edge-case parameters (e.g., high-volume tenants).

## 5. Rules, Formulas & Guardrails / Quy tắc kiểm soát
- Buffer I/O Target: Aim for shared read = 0 on hot OLTP queries and < 1,000 total buffers per single-entity lookup.
- SARGability Rule: Never apply functions, implicit casts, or leading wildcards ('%term') to an indexed column in WHERE.
- Row Estimation Rule: If actual_rows / est_rows > 10 or < 0.1, fix statistics before forcing planner hints.

## 6. Common Pitfalls & Verification Checklist / Lỗi thường gặp & Checklist nghiệm thu
### Common Pitfalls to Avoid
- [!] Running EXPLAIN without ANALYZE and trusting planner cost estimates that rely on outdated pg_statistic histograms.
- [!] Using OFFSET N for deep pagination, forcing PostgreSQL to scan and discard N rows on every page turn instead of keyset pagination.
- [!] Increasing global work_mem too aggressively without accounting for max_connections * parallel_workers * sort_nodes.

### Verification Checklist
- [ ] Before-and-after EXPLAIN (ANALYZE, BUFFERS) comparison report with buffer and latency deltas.
- [ ] Rewritten SARGable SQL query or keyset pagination refactor.
- [ ] Targeted ANALYZE / CREATE STATISTICS or index DDL recommendations.
- [ ] Verification test across both small and large tenant parameter values.
