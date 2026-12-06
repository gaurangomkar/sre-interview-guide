# Git

Part of the [Git track](../../tracks/git.md). **Prerequisites:** [the shell and the filesystem](linux-command-line.md). **Time:** 6-8 hours with the walkthrough and labs.

You don't need Git internals for interviews. You do need to work in a team repo without breaking anything, and every lab in this guide should live in Git. Infrastructure as code, GitOps and CI all assume you're fluent with it.

## Git from zero

Git records snapshots of a directory over time, so you can see what changed, when and why, go back, and work on several changes at once without them interfering. Every outage review that starts with "what changed?" ends up in Git history.

The walkthrough below was run with Git 2.47 in an empty directory. Your commit IDs will differ, because they're hashes of the content, the author and the time.

### Setup, once per machine

```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
git config --global init.defaultBranch main
```

### The three places a change lives

- The **working tree**: the files you edit.
- The **staging area** (or index): what you've marked to go into the next commit, with `git add`.
- The **repository**: commits, stored in `.git/`.

Start a repository and look at its state:

```text
$ git init -b main .
$ echo "# deploy scripts" > README.md
$ printf '#!/bin/sh\necho "deploying $1"\n' > deploy.sh
$ git status
On branch main

No commits yet

Untracked files:
  (use "git add <file>..." to include in what will be committed)
        README.md
        deploy.sh

nothing added to commit but untracked files present (use "git add" to track)
```

`git status` is the command you'll type most. It always tells you where you are and what the next sensible command is.

### Commits

```text
$ git add README.md deploy.sh
$ git commit -m "Add deploy script"
$ git log --oneline
d110f2c Add deploy script
```

A **commit** is a snapshot of every tracked file, plus the author, the time, a message and a pointer to its parent commit. The ID (`d110f2c`, short for a 40-character hash) is computed from all of that, so a commit can't change without getting a new ID.

Write messages that say why, in the imperative: "Raise API timeout to 60s; p99 is 41s at peak", not "fix". Someone will read it during an incident.

### Branches

A **branch** is a movable pointer to a commit. `main` moves forward each time you commit on it. Making a branch is instant and costs nothing:

```text
$ echo 'TIMEOUT=30' > config.env && git add config.env && git commit -m "Add config"
$ git switch -c raise-timeout
$ sed -i 's/30/60/' config.env
$ git diff
diff --git a/config.env b/config.env
index 0676286..9c6cc68 100644
--- a/config.env
+++ b/config.env
@@ -1 +1 @@
-TIMEOUT=30
+TIMEOUT=60
$ git commit -am "Raise timeout to 60s"
```

`git diff` shows unstaged changes: `-` lines removed, `+` lines added. `git diff --staged` shows what's about to be committed. `commit -a` stages every modified tracked file first.

Meanwhile someone changes the same line on `main`:

```text
$ git switch main
$ sed -i 's/30/45/' config.env && git commit -am "Raise timeout to 45s"
$ git log --oneline --graph --all
* ad71c21 Raise timeout to 45s
| * df58a48 Raise timeout to 60s
|/
* 3cb43b8 Add config
* d110f2c Add deploy script
```

The graph shows the two lines of work splitting from `3cb43b8`. `HEAD` is the branch you're on now.

### Merging and conflicts

```text
$ git merge raise-timeout
Auto-merging config.env
CONFLICT (content): Merge conflict in config.env
Automatic merge failed; fix conflicts and then commit the result.
$ cat config.env
<<<<<<< HEAD
TIMEOUT=45
=======
TIMEOUT=60
>>>>>>> raise-timeout
```

Both branches changed the same line, so Git can't choose. Between `<<<<<<<` and `=======` is your side (`HEAD`, which is `main`); between `=======` and `>>>>>>>` is the incoming branch. Edit the file to what it should be, delete the markers, then:

```text
$ echo 'TIMEOUT=60' > config.env
$ git add config.env
$ git commit --no-edit
$ git log --oneline --graph
*   02f7564 Merge branch 'raise-timeout'
|\
| * df58a48 Raise timeout to 60s
* | ad71c21 Raise timeout to 45s
|/
* 3cb43b8 Add config
```

A conflict isn't an error, it's Git asking a question. The danger is answering it carelessly: talk to whoever made the other change if you're not sure which value is right. `git merge --abort` puts everything back if you want to start again.

### Undoing things

Three different tools for three different situations:

```text
$ git revert --no-edit HEAD~3
 delete mode 100644 README.md
 delete mode 100644 deploy.sh
$ git log --oneline -3
c4b021d Revert "Add deploy script"
02f7564 Merge branch 'raise-timeout'
ad71c21 Raise timeout to 45s
```

`git revert` adds a new commit that undoes an old one. History stays intact, so it's the safe way to undo something on a shared branch, and it's how you roll back a bad change in a GitOps repo.

```text
$ git reset --hard HEAD~2
$ git log --oneline -2
ad71c21 Raise timeout to 45s
3cb43b8 Add config
```

`git reset --hard` moves the branch pointer back and throws away the working tree changes. The two newer commits are no longer on `main`. Never do this to commits other people have pulled.

They aren't gone, though. The **reflog** records every position `HEAD` has had:

```text
$ git reflog | head -5
ad71c21 HEAD@{0}: reset: moving to HEAD~2
c4b021d HEAD@{1}: revert: Revert "Add deploy script"
02f7564 HEAD@{2}: commit (merge): Merge branch 'raise-timeout'
ad71c21 HEAD@{3}: commit: Raise timeout to 45s
3cb43b8 HEAD@{4}: checkout: moving from raise-timeout to main
$ git reset --hard HEAD@{1}
$ git log --oneline -1
c4b021d Revert "Add deploy script"
```

Anything you committed can be recovered from the reflog for weeks (unreachable entries expire after 30 days by default). Uncommitted changes destroyed by `reset --hard` cannot, which is a good reason to commit early. For a single file, `git restore <file>` discards working tree changes and `git restore --staged <file>` unstages.

### Finding the commit that broke something

Twenty commits ago the service worked; now it doesn't. `git bisect` does a binary search. With a script that exits non-zero when the bug is present, it runs unattended:

```text
$ cat check-timeout.sh
#!/bin/sh
# exits non-zero when the timeout is zero
! grep -q "TIMEOUT=0" config.env
$ git bisect start HEAD HEAD~19
Bisecting: 9 revisions left to test after this (roughly 3 steps)
$ git bisect run ./check-timeout.sh
...
ee2448dabd5c91c5e756f1b6b98cf96c4b776430 is the first bad commit
commit ee2448dabd5c91c5e756f1b6b98cf96c4b776430
Author: Sam <sam@example.com>
Date:   Tue Dec 1 10:00:00 2026 +0000

    Change 13
$ git bisect reset
```

Four or five test runs to search 20 commits; about 10 for 1,000.

### Remotes and pull requests

A **remote** is a copy of the repository somewhere else, usually GitHub or GitLab, named `origin` by default. The daily loop in a team:

```bash
git switch main && git pull            # get the latest
git switch -c fix-timeout              # one branch per change
# edit, test
git add -p                             # stage hunk by hunk, reviewing each
git commit -m "Raise API timeout to 60s; p99 is 41s at peak"
git push -u origin fix-timeout         # publish the branch
# open a pull request, get review, let CI run, merge
```

`git fetch` downloads new commits without changing your branches; `git pull` is fetch plus merge (or rebase, if you set `pull.rebase true`). Keep pull requests small: a 50-line change gets a real review, a 2,000-line one gets "looks good".

## Summary of what to understand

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

## Exercises

1. You staged a file by mistake. Unstage it without losing your edits.

   <details>
   <summary>Solution</summary>

   `git restore --staged <file>`. The change stays in your working tree; `git status` shows it as modified but not staged.

   </details>

2. Your feature branch is 30 commits behind `main` and nobody else uses it. Bring it up to date with a linear history.

   <details>
   <summary>Solution</summary>

   ```bash
   git fetch origin
   git rebase origin/main
   # resolve any conflicts, git add, git rebase --continue
   git push --force-with-lease
   ```

   `--force-with-lease` refuses to overwrite the remote branch if someone else pushed to it since your last fetch, which plain `--force` would silently destroy.

   </details>

3. A bad commit was merged to `main` an hour ago and deployed. Others have pulled since. Undo it.

   <details>
   <summary>Solution</summary>

   `git revert <sha>` (add `-m 1` if it's a merge commit, to say which parent is the mainline), then push and let the pipeline deploy the revert. Don't reset and force-push a shared branch: everyone who pulled would have diverged history.

   </details>

4. You ran `git reset --hard HEAD~3` on your local branch and realise you needed those commits. Get them back.

   <details>
   <summary>Solution</summary>

   `git reflog` and find the entry before the reset (for example `HEAD@{1}`), then `git reset --hard HEAD@{1}`. Or create a branch at it to inspect first: `git branch rescue HEAD@{1}`.

   </details>

5. Find who last changed the line that sets `TIMEOUT` in `config.env`, and in which commit.

   <details>
   <summary>Solution</summary>

   `git blame -L '/TIMEOUT/,+1' config.env` shows the commit, author and date for that line. `git log -p -S TIMEOUT -- config.env` lists every commit that added or removed the string, with its diff, which helps when the line has moved around.

   </details>

6. Set up a `.gitignore` so that `.env` files, `__pycache__` directories and Terraform's `.terraform/` are never committed, and check one file is ignored.

   <details>
   <summary>Solution</summary>

   ```text
   .env
   __pycache__/
   .terraform/
   ```

   `git check-ignore -v .env` prints the rule that matches. A `.gitignore` doesn't affect files already tracked; untrack one with `git rm --cached <file>` (and rotate it if it was a secret).

   </details>

## Self-check questions

1. Rebase vs merge. When would you use each? `easy`

   <details>
   <summary>Answer</summary>

   Merge keeps the real history and adds a merge commit; it's safe on shared branches. Rebase rewrites your commits on top of the target branch, which gives a linear history but changes commit hashes, so only rebase work nobody else has pulled. A common team rule: rebase your own feature branch to keep it current, merge (or squash-merge) into main.

   </details>

2. You committed a password. What do you do? `medium`

   <details>
   <summary>Answer</summary>

   Treat the password as leaked the moment it was pushed. Rotate it first; that's the fix that matters. Then remove it from history if the repo is public or widely cloned (`git filter-repo` or BFG), force-push with the team's agreement, and ask the host to clear caches if needed. Check access logs for use of the credential. Add a secret scanner (pre-commit hook and CI) so it doesn't happen again.

   </details>

3. `git revert` vs `git reset`? `easy`

   <details>
   <summary>Answer</summary>

   `git revert <commit>` creates a new commit that undoes an old one. History is kept, so it's safe on shared branches. `git reset` moves the branch pointer back (with `--soft`, `--mixed` or `--hard` deciding what happens to your index and working tree). It rewrites history, so use it only on local or unpublished work.

   </details>

4. How do you find which commit introduced a bug? (`git bisect`) `medium`

   <details>
   <summary>Answer</summary>

   `git bisect start`, mark the current commit `git bisect bad`, mark a known good one `git bisect good <sha>`, and git checks out the midpoint. Test and mark each one good or bad until it names the first bad commit. With a test script that exits non-zero on failure you can automate it: `git bisect run ./test.sh`. Finding one commit among 1,000 takes about 10 steps.

   </details>

## Checkpoint: you can now

- Explain the working tree, staging area and repository, and read `git status` and `git log --graph`.
- Branch, merge, resolve a conflict and open a pull request.
- Undo safely with `revert`, recover with `reflog`, and know when `reset` is dangerous.
- Find a bad commit with `bisect` and a line's history with `blame` and `log -S`.

**Next:** use it every day: put your labs in a repo, then follow the [Git track](../../tracks/git.md) into CI/CD and GitOps.

## Links

- [Pro Git](https://git-scm.com/book/en/v2) (free).
- [Learn Git Branching](https://learngitbranching.js.org/).
- [School of SRE: Git](https://linkedin.github.io/school-of-sre/).
