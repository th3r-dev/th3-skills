#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: $0 [--github]" >&2
  exit 2
}

fail() {
  echo "✗ $1" >&2
  exit 1
}

NEEDS_GITHUB=no
case "${1:-}" in
  "") ;;
  --github) NEEDS_GITHUB=yes ;;
  *) usage ;;
esac

command -v uv >/dev/null 2>&1 || fail "uv is not installed. Install it: https://docs.astral.sh/uv/getting-started/installation/"
echo "✓ uv present"

if [ "$NEEDS_GITHUB" = no ]; then
  if command -v git >/dev/null 2>&1 && git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo "✓ inside a git repository: work goes on a local branch, nothing is pushed"
  else
    echo "Note: not a git repository. Work goes straight into this folder, with no branch."
  fi
  exit 0
fi

command -v git >/dev/null 2>&1 || fail "git is not installed. Install git, then re-run."
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || fail "Not inside a git repository. Run 'git init' or clone the target repo first."
command -v gh >/dev/null 2>&1 || fail "GitHub CLI (gh) is not installed. Install it: https://cli.github.com"
gh auth status >/dev/null 2>&1 || fail "GitHub CLI is not authenticated. Run 'gh auth login' first."

echo "✓ git present and inside a repo"
echo "✓ gh CLI present and authenticated"
