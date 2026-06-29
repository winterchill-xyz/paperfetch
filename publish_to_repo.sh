#!/usr/bin/env bash
set -euo pipefail

# Publish a read-only snapshot of packages/paperfetch to the standalone open-source
# repo git@github.com:winterchill-xyz/paperfetch.git (same pattern as
# models/job_classifier/publish_to_repo.sh). The monorepo stays the source of truth.
#
# Local run (needs an SSH key with write access to the winterchill-xyz repo):
#   GIT_SSH_COMMAND="ssh -i ~/.ssh/id_ed25519.viatsko -o IdentitiesOnly=yes" \
#     packages/paperfetch/publish_to_repo.sh

repo_root="$(git rev-parse --show-toplevel)"
src="$repo_root/packages/paperfetch"
remote="${PAPERFETCH_REMOTE:-git@github.com:winterchill-xyz/paperfetch.git}"
branch="${PAPERFETCH_BRANCH:-main}"
message="${PAPERFETCH_COMMIT_MESSAGE:-chore: snapshot paperfetch from winterchill}"
author_name="${PAPERFETCH_GIT_AUTHOR_NAME:-Valerii Iatsko}"
author_email="${PAPERFETCH_GIT_AUTHOR_EMAIL:-viatsko@viatsko.me}"

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

git clone "$remote" "$tmp/repo"
git -C "$tmp/repo" checkout -B "$branch"

rsync -a --delete \
  --exclude='.git' \
  --exclude='__pycache__/' \
  --exclude='*.pyc' \
  --exclude='.pytest_cache/' \
  --exclude='*.egg-info/' \
  --exclude='build/' \
  --exclude='dist/' \
  "$src/" "$tmp/repo/"

git -C "$tmp/repo" config user.name "$author_name"
git -C "$tmp/repo" config user.email "$author_email"
git -C "$tmp/repo" add -A

if git -C "$tmp/repo" diff --cached --quiet; then
  echo "paperfetch snapshot unchanged"
  exit 0
fi

GIT_AUTHOR_NAME="$author_name" \
GIT_AUTHOR_EMAIL="$author_email" \
GIT_COMMITTER_NAME="$author_name" \
GIT_COMMITTER_EMAIL="$author_email" \
git -C "$tmp/repo" commit -m "$message"

git -C "$tmp/repo" push "$remote" "HEAD:$branch"
