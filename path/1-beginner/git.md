# Git

You don't need Git internals for interviews. You do need to work in a team repo without breaking anything, and every lab in this guide should live in Git.

## What to understand

- Commits are snapshots, not diffs. A branch is a pointer to a commit. `HEAD` is where you are.
- `git status`, `add`, `commit`, `log --oneline --graph`, `diff`, `show`.
- Branching and pull requests: branch, commit small, push, open a PR, get review, merge.
- **Merge vs rebase:** merge keeps history as it happened with a merge commit; rebase replays your commits on top of the target so history is linear. Don't rebase commits other people have already pulled.
- Undoing things: `git restore`, `git revert` (safe, makes a new commit), `git reset` (moves the branch; dangerous on shared branches), `git reflog` (how you get things back).
- Hooks (pre-commit) for linting before you commit.
- `.gitignore`. Never commit secrets. If you do, rotate the secret; deleting the commit isn't enough.

## Labs

1. Do [Learn Git Branching](https://learngitbranching.js.org/) up to the rebase levels.
2. Put all your beginner-tier labs in a repo. Use a branch and PR for each lab, even if you're the only reviewer.
3. Create a merge conflict on purpose and resolve it.
4. Lose a commit with `git reset --hard` and get it back with `git reflog`.
5. Add a pre-commit hook that runs ShellCheck on `*.sh`.

## Self-check questions

1. Rebase vs merge. When would you use each?

   <details>
   <summary>Answer</summary>

   Merge keeps the real history and adds a merge commit; it's safe on shared branches. Rebase rewrites your commits on top of the target branch, which gives a linear history but changes commit hashes, so only rebase work nobody else has pulled. A common team rule: rebase your own feature branch to keep it current, merge (or squash-merge) into main.

   </details>

2. You committed a password. What do you do?

   <details>
   <summary>Answer</summary>

   Treat the password as leaked the moment it was pushed. Rotate it first; that's the fix that matters. Then remove it from history if the repo is public or widely cloned (`git filter-repo` or BFG), force-push with the team's agreement, and ask the host to clear caches if needed. Check access logs for use of the credential. Add a secret scanner (pre-commit hook and CI) so it doesn't happen again.

   </details>

3. `git revert` vs `git reset`?

   <details>
   <summary>Answer</summary>

   `git revert <commit>` creates a new commit that undoes an old one. History is kept, so it's safe on shared branches. `git reset` moves the branch pointer back (with `--soft`, `--mixed` or `--hard` deciding what happens to your index and working tree). It rewrites history, so use it only on local or unpublished work.

   </details>

4. How do you find which commit introduced a bug? (`git bisect`)

   <details>
   <summary>Answer</summary>

   `git bisect start`, mark the current commit `git bisect bad`, mark a known good one `git bisect good <sha>`, and git checks out the midpoint. Test and mark each one good or bad until it names the first bad commit. With a test script that exits non-zero on failure you can automate it: `git bisect run ./test.sh`. Finding one commit among 1,000 takes about 10 steps.

   </details>

## Links

- [Pro Git](https://git-scm.com/book/en/v2) (free).
- [Learn Git Branching](https://learngitbranching.js.org/).
- [School of SRE: Git](https://linkedin.github.io/school-of-sre/).
