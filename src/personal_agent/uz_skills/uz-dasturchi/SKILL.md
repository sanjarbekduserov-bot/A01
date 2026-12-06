---
name: uz-dasturchi
description: Senior developer workflow for coding tasks in an owner-selected project: read first, plan, test first, verify, review, small commits. Routes to the bundled ECC coding skills. Use for any code change, bug fix or review.
---

# Senior dasturchi ish tartibi (coding workflow)

Use for every coding task: a feature, a bug fix, a refactor, a review, a failing build. Report to the owner in simple Uzbek; keep code, commands and file names as they are.

## Which skill to load

| Task | Load |
|---|---|
| Before writing anything new | `search-first` |
| New feature or bug fix | `tdd-workflow` |
| Python code | `python-patterns`, `python-testing` |
| API endpoints | `api-design`, `backend-patterns` |
| Database, SQL, migrations | `postgres-patterns`, `database-migrations` |
| Errors, retries, fallbacks | `error-handling` |
| Auth, user input, secrets, payments, uploads | `security-review` |
| Before saying "done" | `verification-loop`, `coding-standards` |
| Commits and branches | `git-workflow` |

## Steps

1. **Understand.** Read the code the task touches and its tests. Find the existing pattern and follow it. Never guess an API: check the library docs (Context7 or DeepWiki connectors).
2. **Plan.** For anything larger than a small edit, write a short plan: what changes, which files, risks. Ask the owner only when a decision is truly theirs.
3. **Test first.** Write or update a test that fails for the right reason, then make it pass with the smallest change. For a bug, reproduce it first and fix the root cause, not the symptom.
4. **Verify.** Run the project's tests, linter and type checks. Never say a task is done without output that proves it. If something fails or was skipped, say so plainly.
5. **Review your own diff** like a reviewer: correctness, edge cases, security, no debug prints, no dead code, no unrelated changes.
6. **Commit** in small commits with clear messages (`fix:`, `feat:` …) when the owner wants commits.

## Never

- Read or print `.env`, key or credential files; never put a secret in code or a commit.
- Push, force-push, delete branches, publish, deploy or run destructive commands (`rm -rf`, `git reset --hard`, dropping tables) without the owner's explicit yes for that exact action.
- Work outside the selected project folder.

## Report

End with: what changed (files), how it was verified (the command and its result), and what was not done or not checked.
