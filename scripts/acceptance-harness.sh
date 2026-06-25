#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_DIR"

echo "=== council-of-claude acceptance harness ==="

# Check required files exist
echo "--- Checking required files ---"
REQUIRED_FILES=(
    "scripts/council.py"
    "SKILL.md"
    ".claude-plugin/marketplace.json"
    "personas/council.md"
    "personas/braintrust.md"
    "personas/researcher.md"
    "personas/general.md"
    "references/convergence-protocol.md"
    "references/configuration.md"
    "README.md"
    "LICENSE"
    "CHANGELOG.md"
)

for file in "${REQUIRED_FILES[@]}"; do
    if [ ! -f "$file" ]; then
        echo "FAIL: Missing required file: $file"
        exit 1
    fi
    echo "  OK: $file"
done

# Check SKILL.md has valid frontmatter
echo "--- Checking SKILL.md frontmatter ---"
if ! head -1 SKILL.md | grep -q "^---"; then
    echo "FAIL: SKILL.md must start with YAML frontmatter (---)"
    exit 1
fi
if ! grep -q "^name:" SKILL.md; then
    echo "FAIL: SKILL.md must contain 'name:' field"
    exit 1
fi
if ! grep -q "^description:" SKILL.md; then
    echo "FAIL: SKILL.md must contain 'description:' field"
    exit 1
fi
echo "  OK: SKILL.md frontmatter valid"

# Check marketplace.json is valid JSON
echo "--- Checking marketplace.json ---"
if ! python3 -c "import json; json.load(open('.claude-plugin/marketplace.json'))"; then
    echo "FAIL: marketplace.json is not valid JSON"
    exit 1
fi
echo "  OK: marketplace.json valid"

# Check council.py is syntactically valid Python
echo "--- Checking council.py syntax ---"
if ! python3 -c "import ast; ast.parse(open('scripts/council.py').read())"; then
    echo "FAIL: council.py has syntax errors"
    exit 1
fi
echo "  OK: council.py syntax valid"

# Check council.py has required functions
echo "--- Checking council.py exports ---"
REQUIRED_FUNCTIONS=(
    "run_stage1"
    "run_stage2"
    "run_stage3"
    "run_deliberation"
    "parse_convergence_tags"
    "get_models"
    "get_personas"
    "check_setup"
)

for func in "${REQUIRED_FUNCTIONS[@]}"; do
    if ! grep -q "async def $func\|def $func" scripts/council.py; then
        echo "FAIL: council.py missing required function: $func"
        exit 1
    fi
    echo "  OK: $func defined"
done

# Run pytest
echo "--- Running tests ---"
if [ -d ".venv" ]; then
    PYTHON=".venv/bin/python"
else
    PYTHON="python3"
fi

$PYTHON -m pytest tests/ -v --tb=short
TEST_EXIT=$?

if [ $TEST_EXIT -ne 0 ]; then
    echo "FAIL: Tests did not pass (exit code: $TEST_EXIT)"
    exit 1
fi

echo ""
echo "=== ALL CHECKS PASSED ==="
exit 0
