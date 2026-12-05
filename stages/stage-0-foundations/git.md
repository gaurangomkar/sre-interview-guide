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
2. Put all your Stage 0 labs in a repo. Use a branch and PR for each lab, even if you're the only reviewer.
3. Create a merge conflict on purpose and resolve it.
4. Lose a commit with `git reset --hard` and get it back with `git reflog`.
5. Add a pre-commit hook that runs ShellCheck on `*.sh`.

## Self-check questions

1. Rebase vs merge. When would you use each?
2. You committed a password. What do you do?
3. `git revert` vs `git reset`?
4. How do you find which commit introduced a bug? (`git bisect`)

## Links

- [Pro Git](https://git-scm.com/book/en/v2) (free).
- [Learn Git Branching](https://learngitbranching.js.org/).
- [School of SRE: Git](https://linkedin.github.io/school-of-sre/).
