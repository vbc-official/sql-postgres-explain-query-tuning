#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="052"
SKILL_SLUG="sql-postgres-explain-query-tuning"
REPO_URL="https://github.com/vbc-official/sql-postgres-explain-query-tuning.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Target SQL Query" "Parameterized query text with representative bind values."
  printf '  - %s: %s\n' "EXPLAIN Output" "Full output of EXPLAIN (ANALYZE, BUFFERS, VERBOSE) from production-like data volume."
  printf '  - %s: %s\n' "Table & Index Definitions" "Output of \d+ table_name including row counts, indexes, and extended statistics."
  printf '  - %s: %s\n' "Session Settings" "work_mem, random_page_cost, effective_cache_size, and max_parallel_workers_per_gather."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] Before-and-after EXPLAIN (ANALYZE, BUFFERS) comparison report with buffer and latency deltas."
  printf '%s\n' "2. [ ] Rewritten SARGable SQL query or keyset pagination refactor."
  printf '%s\n' "3. [ ] Targeted ANALYZE / CREATE STATISTICS or index DDL recommendations."
  printf '%s\n' "4. [ ] Verification test across both small and large tenant parameter values."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
