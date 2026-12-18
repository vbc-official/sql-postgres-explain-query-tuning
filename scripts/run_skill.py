#!/usr/bin/env python3
"""Python runner and input validator for sql-postgres-explain-query-tuning."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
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
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
