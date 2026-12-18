#!/usr/bin/env node
"use strict";

const fs = require("fs");
const path = require("path");

const SKILL_SPEC = {
  "id": "052",
  "slug": "sql-postgres-explain-query-tuning",
  "title": "PostgreSQL Query Plan Analysis with EXPLAIN (ANALYZE, BUFFERS)",
  "description": "Diagnoses slow PostgreSQL queries by reading EXPLAIN (ANALYZE, BUFFERS) execution plans, spotting row-estimation skew, and eliminating expensive scans and spills.",
  "category": "Database & SQL Engineering",
  "language": "en",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Target SQL Query",
      "detail": "Parameterized query text with representative bind values."
    },
    {
      "field": "EXPLAIN Output",
      "detail": "Full output of EXPLAIN (ANALYZE, BUFFERS, VERBOSE) from production-like data volume."
    },
    {
      "field": "Table & Index Definitions",
      "detail": "Output of \\d+ table_name including row counts, indexes, and extended statistics."
    },
    {
      "field": "Session Settings",
      "detail": "work_mem, random_page_cost, effective_cache_size, and max_parallel_workers_per_gather."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Capture Baseline Plan Safely",
      "actions": [
        "Run EXPLAIN (ANALYZE, BUFFERS) inside a rolled-back transaction (BEGIN; ... ROLLBACK;) if the query mutates data.",
        "Record total execution time, planning time, shared hit/read blocks, and temp read/written blocks."
      ]
    },
    {
      "stepTitle": "Locate the Dominant Cost Node",
      "actions": [
        "Read the plan bottom-up and inside-out to find the node consuming the highest inclusive minus child time.",
        "Multiply actual rows by loops on inner Nested Loop children to reveal hidden O(N*M) amplification."
      ]
    },
    {
      "stepTitle": "Diagnose Cardinality Estimation Skew",
      "actions": [
        "Check where estimated rows diverge from actual rows by more than an order of magnitude.",
        "Run ANALYZE on skewed tables or create CREATE STATISTICS (dependencies, ndistinct, mcv) for correlated filter columns."
      ]
    },
    {
      "stepTitle": "Eliminate Non-SARGable Predicates and Spills",
      "actions": [
        "Rewrite predicates that wrap indexed columns in functions (e.g., DATE(created_at) = ...) into half-open range predicates (>= and <).",
        "Inspect Sort Method: external merge Disk or Hash Batches > 1 and tune query structure or session work_mem."
      ]
    },
    {
      "stepTitle": "Verify Improved Plan and Buffer Reduction",
      "actions": [
        "Re-run EXPLAIN (ANALYZE, BUFFERS) after index or query changes and confirm shared buffer reads dropped significantly.",
        "Test with both cold-cache and hot-cache scenarios plus edge-case parameters (e.g., high-volume tenants)."
      ]
    }
  ],
  "rules": [
    "Buffer I/O Target: Aim for shared read = 0 on hot OLTP queries and < 1,000 total buffers per single-entity lookup.",
    "SARGability Rule: Never apply functions, implicit casts, or leading wildcards ('%term') to an indexed column in WHERE.",
    "Row Estimation Rule: If actual_rows / est_rows > 10 or < 0.1, fix statistics before forcing planner hints."
  ],
  "pitfalls": [
    "Running EXPLAIN without ANALYZE and trusting planner cost estimates that rely on outdated pg_statistic histograms.",
    "Using OFFSET N for deep pagination, forcing PostgreSQL to scan and discard N rows on every page turn instead of keyset pagination.",
    "Increasing global work_mem too aggressively without accounting for max_connections * parallel_workers * sort_nodes."
  ],
  "checklist": [
    "Before-and-after EXPLAIN (ANALYZE, BUFFERS) comparison report with buffer and latency deltas.",
    "Rewritten SARGable SQL query or keyset pagination refactor.",
    "Targeted ANALYZE / CREATE STATISTICS or index DDL recommendations.",
    "Verification test across both small and large tenant parameter values."
  ]
};

function buildTemplate() {
  const tpl = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    tpl[item.field] = "";
  }
  return tpl;
}

function validateInput(payload) {
  const present = [];
  const missing = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const val = payload[item.field];
    if (val === undefined || val === null || String(val).trim() === "") missing.push(item.field);
    else present.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const score = total > 0 ? Math.round((present.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missing.length === 0, readinessPercent: score, presentFields: present, missingFields: missing };
}

function main() {
  const args = process.argv.slice(2);
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const target = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(target, JSON.stringify(buildTemplate(), null, 2) + "\n", "utf8");
    console.log("Created template:", target);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const result = validateInput(JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")));
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  if (args.includes("--checklist")) {
    SKILL_SPEC.checklist.forEach((item, i) => console.log(`${i + 1}. [ ] ${item}`));
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    requiredFields: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (require.main === module) {
  main();
}

module.exports = { SKILL_SPEC, buildTemplate, validateInput };
