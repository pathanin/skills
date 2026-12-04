---
name: ship-review
description: Manual-only, invoked with /ship-review. Commits current changes, has a fresh reviewer check them (fixing confirmed bugs and re-reviewing until clean), pushes, then deploys if the repo has a deploy step. On a feature branch with a GitHub remote, it also opens (or reuses) a PR and merges it into the default branch so it deploys.
argument-hint: "[optional commit message hint]"
disable-model-invocation: true
---

Commit, review, push, and deploy the current repo. Invoking this command is my approval to commit and push to the current branch, including main/master, to merge the current feature branch into the default branch through a PR, and to run the repo's production deploy.

Decide once, up front, whether this run merges. It merges when all of these hold: the current branch is not the default branch (check `git symbolic-ref refs/remotes/<remote>/HEAD`, or `gh repo view --json defaultBranchRef`); the remote is on GitHub and `gh` is installed and authenticated (`gh auth status`); and the branch's PR, if it already has one, is not a draft. Otherwise it doesn't merge: on the default branch it's a plain push; on a feature branch without GitHub/`gh`, or with a draft PR, it pushes the branch and skips the merge (say why in the final reply). "Merge run" below means this decision came out yes.

1. Run `git status -sb`.
   - If HEAD is detached or the repo has no remote at all, stop and tell me.
   - If the tree is clean and not ahead of upstream: on a merge run, skip to step 3b (review, then merge); otherwise skip to step 5 (deploy only, if applicable).
   - If the tree is clean but ahead of upstream, skip to step 3b.
2. Stage all changes (`git add -A`), then skim `git diff --cached` (a quick read, no subagents) for what must never be committed: secrets/credentials, leftover debug code, or files that clearly shouldn't ship (build output, .env, large binaries). Bug-hunting is step 3b's job.
   - Secret: stop and tell me before committing.
   - Files that shouldn't ship: unstage them and list what was left out.
   - Minor nits: one line, don't block.
3. Commit with a concise message matching the repo's existing commit style. Message hint (may be empty): $ARGUMENTS
   - If a pre-commit hook fails, report it and stop. Never use `--no-verify`.
3b. Independent review, before anything leaves the machine. Pick what ships by how this repo ships:
   - PR convention (a merge run, or the branch already has an open PR per `gh pr view`): review the whole PR diff, `<base>...HEAD`, where `<base>` is `<remote>/<default branch>` after a `git fetch`.
   - Direct-push convention (everything else): review the unpushed commits, `@{u}..HEAD`; with no upstream yet, `<remote>/<default branch>..HEAD`.
   - Resolve both ends to full SHAs (`git rev-parse`) so the range can't drift.
   Spawn one reviewer with the Agent tool: `subagent_type: "general-purpose"`, with no `model` or `effort` (so it inherits the current session's). Keep its context minimal so it judges the code, not the story: give it only the repo path and the SHA range. Don't paste the diff, the commit message, a summary, the reason for the change, this conversation, or what you think is risky. Use this prompt, filling in the two values:
   > Review the changes in `git diff <from>..<to>` (use `...` for a PR range) in the git repo at `<path>`. Read-only: don't edit files, run anything that changes state, commit, or push. Read surrounding code as needed. Look for correctness bugs, security problems, data loss, broken edge cases, and changes that break callers or tests. Skip style and taste. For each finding give file:line, what goes wrong, and the concrete input or state that triggers it. Say "no findings" if there are none.
   Then check each finding against the code yourself; drop the ones that don't hold up.
   - Reviewer failed or returned nothing usable: stop and tell me rather than ship unreviewed.
   - Plausible but unconfirmed, or minor: list them in the final reply, one line each; don't block.
   - Confirmed bug or security problem: fix it yourself and re-review (step 3c). Don't stop to report it.
3c. Fix loop, for confirmed findings. Nothing has been pushed yet, so this all stays local.
   - Sort each confirmed finding. Fix it without asking when the right fix is clear from the code and keeps the behavior the change was meant to have: a crash, a wrong condition, a missed edge case, an injection hole, a broken caller. Ask me first, in one `AskUserQuestion` covering all of them, when the fix would change what the feature does as a user sees it, or depends on a requirement I haven't stated: picking between behaviors, dropping or narrowing something I asked for, changing an API or data format others depend on, or a security fix that changes the UX. Then fix per my answers. If I choose to ship a finding as-is, it's no longer blocking; mention it in the final reply.
   - Fix in the working tree, run the repo's typecheck/tests if it has any, and commit the fixes as a new commit (same message style, e.g. "Fix review findings: <short list>"). Step 2's secret skim and step 3's hook rules apply. If tests fail and you can't get them green without weakening them, stop and tell me.
   - Re-review with a fresh reviewer, same prompt and same minimal context, over the full range again: the same `<from>`, with `<to>` set to the new HEAD SHA. Don't tell it what was found or fixed. Check its findings the same way; a finding you already dropped or I already accepted stays settled.
   - Loop until a round has no confirmed findings, then continue to step 4. Cap it at 3 fix rounds: if confirmed findings remain after the third, stop and report them with file:line, saying the commits exist locally and haven't been pushed. Also stop if a round re-raises the same finding you just fixed, since that means the fix isn't working.
4. Push with `git push` (use `git push -u <remote> <branch>` if the branch has no upstream yet). Never force-push.
   - If it's rejected because the remote has new commits: `git fetch`, list them (`git log --oneline HEAD..@{u}`), then `git pull --rebase`. On a conflict, run `git rebase --abort` and stop, naming the conflicting files. If the rebase is clean, rerun the repo's typecheck/tests (if any) and stop if they fail; otherwise push again and mention which remote commits you rebased onto.
   - Any other push failure: stop, don't deploy.
4b. Merge (merge runs only; otherwise skip this step).
   - Reuse the branch's open PR (`gh pr view`), or open one against the default branch with `gh pr create`, using the commit subject as the title and the commit body as the description.
   - If the PR has required checks, wait for them (`gh pr checks --watch`). If any fail, or the PR isn't mergeable (conflicts, review required), stop and report it with the PR URL. Never use `--admin` to bypass.
   - Merge with `gh pr merge` using the method the repo already uses (look at recent default-branch history: merge commits → `--merge`, else `--squash`). Don't delete the remote branch unless the repo's history shows that habit.
   - Then switch to the default branch, `git pull --ff-only`, and delete the local feature branch with `git branch -d` (never `-D`). From here on you are on the default branch, so step 5 applies to it.
5. Deploy, if the repo has a deploy step:
   - Detect it in this order: a deploy command named in the repo's CLAUDE.md; a `deploy` script in `package.json` (`npm run deploy`, or the repo's package manager); a `wrangler.jsonc`/`wrangler.json`/`wrangler.toml` with no deploy script (`npx wrangler deploy`). No deploy step: skip and say so.
   - Deploys that happen on push via CI (e.g. a workflow that deploys on push to the default branch): don't deploy locally. If a run started for the commit you just pushed or merged, wait for it (`gh run list --branch <default> --limit 1`, then `gh run watch <id> --exit-status`) and report its result; on failure, show the failing step and stop.
   - If CLAUDE.md lists tests/checks to run before deploying, run them first; any failure stops the deploy.
   - Only deploy from the default branch (main/master). If you're still on a feature branch (the merge was skipped), skip the deploy and say why the merge didn't happen.
   - If the deploy fails or is blocked, report the error and stop; don't retry with different flags.
   - Afterwards, check it's live if there's a cheap way (e.g. fetch the site and confirm the new build is served).
6. Reply in 2-5 lines: commit hash + message, review result (range reviewed, review rounds, what was fixed and what was dropped or accepted as-is), push result, PR + merge result (or why the merge was skipped, on a feature branch), deploy result (or why it was skipped).
