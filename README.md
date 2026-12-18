# PostgreSQL Query Plan Analysis with EXPLAIN (ANALYZE, BUFFERS) (Phân tích Kế hoạch Truy vấn PostgreSQL với EXPLAIN (ANALYZE, BUFFERS))

> **Category / Danh mục:** Database & SQL Engineering | **Repository:** `vbc-official/sql-postgres-explain-query-tuning` | **License:** MIT

- **EN:** Diagnoses slow PostgreSQL queries by reading EXPLAIN (ANALYZE, BUFFERS) execution plans, spotting row-estimation skew, and eliminating expensive scans and spills.
- **VI:** **Phân tích Kế hoạch Truy vấn PostgreSQL với EXPLAIN (ANALYZE, BUFFERS)** - Chẩn đoán truy vấn PostgreSQL chậm bằng cách đọc kế hoạch thực thi EXPLAIN (ANALYZE, BUFFERS), phát hiện sai lệch ước lượng dòng và loại bỏ quét bảng hoặc tràn đĩa tốn kém.

---

## 1. Overview & Core Capabilities / Tổng quan & Chức năng

This bilingual SEO skill equips AI agents and practitioners with a complete, repeatable execution workflow for **PostgreSQL Query Plan Analysis with EXPLAIN (ANALYZE, BUFFERS)** (**Phân tích Kế hoạch Truy vấn PostgreSQL với EXPLAIN (ANALYZE, BUFFERS)**):
1. **Input Schema Enforcement / Kiểm tra đầu vào:** Validates 4 required input fields before execution begins.
2. **Structured 5-Step Workflow / Quy trình 5 bước chuẩn:** Guides execution from discovery and standards checks through final deliverable generation.
3. **Guardrails & Quality Gate / Kiểm soát chất lượng:** Enforces domain rules, highlights common failure modes, and provides a 4-item verification checklist.

## 2. When to Use & Sample Prompts / Khi nào sử dụng & Câu lệnh mẫu

- A production PostgreSQL query exceeds latency budgets or triggers high CPU/IOPS utilization.
- The planner chooses a Nested Loop or Sequential Scan despite an existing index.
- Preparing performance regression checks before deploying complex joins or reporting queries.

**Sample Prompts (EN / VI):**
- *"Use `sql-postgres-explain-query-tuning` to execute PostgreSQL Query Plan Analysis with EXPLAIN (ANALYZE, BUFFERS) for my current project."*
- *"Áp dụng skill `sql-postgres-explain-query-tuning` (Phân tích Kế hoạch Truy vấn PostgreSQL với EXPLAIN (ANALYZE, BUFFERS)) cho dự án hiện tại và xuất checklist nghiệm thu."*
- *"Generate the required input template and verification checklist for PostgreSQL Query Plan Analysis with EXPLAIN (ANALYZE, BUFFERS)."*

## 3. Core Principles & Standards / Nguyên tắc & Tiêu chuẩn

- Always inspect EXPLAIN (ANALYZE, BUFFERS, TIMING) rather than plain EXPLAIN so actual row counts, loops, and I/O hits are visible.
- Compare estimated rows against actual rows at every node; a >= 10x mismatch signals stale statistics or correlated columns.
- Optimize total buffer reads (shared hit + shared read) and temp disk spills, not just wall-clock time on a warm cache.

## 4. Required Inputs / Dữ liệu đầu vào

| Input Field | Requirement & Format |
| :--- | :--- |
| **Target SQL Query** | Parameterized query text with representative bind values. |
| **EXPLAIN Output** | Full output of EXPLAIN (ANALYZE, BUFFERS, VERBOSE) from production-like data volume. |
| **Table & Index Definitions** | Output of \d+ table_name including row counts, indexes, and extended statistics. |
| **Session Settings** | work_mem, random_page_cost, effective_cache_size, and max_parallel_workers_per_gather. |

**Sample JSON Payload (`input.json`):**
```json
{
  "Target SQL Query": "<Parameterized query text with representative bin>",
  "EXPLAIN Output": "<Full output of EXPLAIN (ANALYZE, BUFFERS, VERBOS>",
  "Table & Index Definitions": "<Output of \\d+ table_name including row counts, i>",
  "Session Settings": "<work_mem, random_page_cost, effective_cache_size>"
}
```

## 5. Step-by-Step Workflow / Quy trình thực hiện từng bước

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

## 6. Rules, Formulas & Guardrails / Quy tắc & Định mức kiểm soát

- Buffer I/O Target: Aim for shared read = 0 on hot OLTP queries and < 1,000 total buffers per single-entity lookup.
- SARGability Rule: Never apply functions, implicit casts, or leading wildcards ('%term') to an indexed column in WHERE.
- Row Estimation Rule: If actual_rows / est_rows > 10 or < 0.1, fix statistics before forcing planner hints.

## 7. Common Pitfalls & Verification Checklist / Lỗi thường gặp & Checklist nghiệm thu

### Common Pitfalls to Avoid
- [!] Running EXPLAIN without ANALYZE and trusting planner cost estimates that rely on outdated pg_statistic histograms.
- [!] Using OFFSET N for deep pagination, forcing PostgreSQL to scan and discard N rows on every page turn instead of keyset pagination.
- [!] Increasing global work_mem too aggressively without accounting for max_connections * parallel_workers * sort_nodes.

### Verification Checklist
- [ ] Before-and-after EXPLAIN (ANALYZE, BUFFERS) comparison report with buffer and latency deltas.
- [ ] Rewritten SARGable SQL query or keyset pagination refactor.
- [ ] Targeted ANALYZE / CREATE STATISTICS or index DDL recommendations.
- [ ] Verification test across both small and large tenant parameter values.

## 8. Installation & Repository Layout / Hướng dẫn Cài đặt & Cấu trúc Kho

### Quick Install / Cài đặt nhanh
```bash
git clone https://github.com/vbc-official/sql-postgres-explain-query-tuning.git
```

- **Antigravity Plugin:** Copy this repository into `%USERPROFILE%\.gemini\config\plugins\sql-postgres-explain-query-tuning` (Windows) or `~/.gemini/config/plugins/sql-postgres-explain-query-tuning` (macOS/Linux).
- **Standalone Skill (Antigravity / Claude Code / Codex / Cursor / Gemini CLI):** Copy `skills/sql-postgres-explain-query-tuning/` into `.agents/skills/sql-postgres-explain-query-tuning` or `.claude/skills/sql-postgres-explain-query-tuning`.

### Repository Layout / Cấu trúc tệp
```text
sql-postgres-explain-query-tuning/
├── SKILL.md                              # Bilingual EN/VI agent instruction specification
├── skills/sql-postgres-explain-query-tuning/SKILL.md         # Plugin-compatible skill path
├── plugin.json                           # Antigravity plugin manifest
├── README.md                             # Bilingual EN/VI user & SEO guide
└── assets/icon.svg
```

## License / Giấy phép

MIT License - Copyright (c) 2026 Vietnam Enterprise Community Development Co., Ltd. (VBC).
