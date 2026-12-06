# Shell scripting

Fourth page of the [Linux track](../../tracks/linux.md). **Prerequisites:** [the shell and the filesystem](linux-command-line.md) and [text processing](text-processing.md). This page takes you from your first script to scripts you'd trust on a production box.

You'll use Bash every day and in most troubleshooting rounds. It's fine for one-liners and glue. It's a poor choice for a full coding interview problem; use Python or Go for that ([TechScreen 2026](https://techscreen.app/articles/site-reliability-engineer-interview-guide-2026) makes the same point).

**Time:** 10-12 hours.

## Scripting from scratch

### Your first script

```bash
cat > hello.sh <<'EOF'
#!/usr/bin/env bash
echo "Hello, $USER. Today is $(date +%A)."
EOF
chmod +x hello.sh
./hello.sh
```

- The first line, the **shebang**, tells the kernel which interpreter runs the file. `#!/usr/bin/env bash` finds `bash` on the `PATH`, which works across systems where it lives in different places.
- `chmod +x` makes it executable. Without it, run it as `bash hello.sh`.
- `./` is needed because the current directory isn't on `PATH` (deliberately, so a file called `ls` in a shared directory can't hijack you).
- `$(...)` is **command substitution**: it runs the command and puts its output in the line.

### Variables and arguments

```bash
name="web1"                 # no spaces around =
echo "$name"                # always quote when you use it
count=$((3 + 4))            # arithmetic
echo "${name}-backup"       # braces separate the name from following text
echo "${missing:-default}"  # use a default if unset or empty
```

Inside a script, arguments are `$1`, `$2` and so on. `$#` is how many there are, `"$@"` is all of them as separate words, and `$0` is the script's name.

```bash
#!/usr/bin/env bash
echo "script: $0, got $# arguments"
for arg in "$@"; do
  echo "argument: $arg"
done
```

Run it as `./args.sh one "two words" three` and notice that `"two words"` stays one argument because of the quotes around `"$@"`.

### Exit codes and conditions

Every command returns an **exit code**: 0 means success, anything else means failure. `$?` holds the last one. `if` runs a command and checks its exit code:

```bash
if grep -q nginx /etc/passwd; then
  echo "nginx user exists"
else
  echo "no nginx user"
fi

[[ -f /etc/hosts ]] && echo "file exists"       # [[ ]] is Bash's test command
[[ -d /data ]] || mkdir /data                     # || runs if the first part failed
```

Common tests inside `[[ ]]`:

| Test | True when |
|---|---|
| `-f path` / `-d path` / `-e path` | regular file / directory / anything exists |
| `-r` / `-w` / `-x path` | readable / writable / executable by you |
| `-z "$s"` / `-n "$s"` | string is empty / not empty |
| `"$a" == "$b"` / `"$a" != "$b"` | strings equal / different (`==` also does glob matching) |
| `"$s" =~ ^[0-9]+$` | string matches a regex |
| `$a -eq $b`, `-lt`, `-gt`, `-le`, `-ge` | numeric comparison (or use `(( a < b ))`) |

End your own scripts with a meaningful exit code: `exit 0` for success, `exit 1` for failure, `exit 2` for "you called me wrongly" is a common convention.

### Loops

```bash
for host in web1 web2 web3; do
  ping -c1 -W1 "$host" >/dev/null && echo "$host up" || echo "$host DOWN"
done

for f in /var/log/*.log; do
  echo "$f: $(wc -l < "$f") lines"
done

for i in {1..5}; do echo "$i"; done

while read -r user _ uid _; do              # read a file line by line, splitting on whitespace
  echo "$user has UID $uid"
done < <(awk -F: '{print $1, $2, $3, $4}' /etc/passwd)

until curl -sf http://localhost:8080/health; do sleep 2; done   # wait for a service
```

`while read -r line` is the right way to loop over lines. `for line in $(cat file)` splits on every space, not every line.

### case and functions

```bash
case "$1" in
  start)   echo "starting" ;;
  stop)    echo "stopping" ;;
  status)  echo "running" ;;
  *)       echo "usage: $0 {start|stop|status}" >&2; exit 2 ;;
esac

log() { echo "$(date '+%F %T') $*" >&2; }     # functions take arguments like scripts do
die() { log "ERROR: $*"; exit 1; }
check_disk() {
  local mount=$1 limit=$2                      # local keeps variables inside the function
  local used
  used=$(df --output=pcent "$mount" | tail -1 | tr -dc '0-9')
  (( used < limit )) || die "$mount is ${used}% full"
}
check_disk / 90
```

Send messages meant for humans to stderr (`>&2`) so they don't mix with output another program might be reading.

### Making scripts safe

- `set -euo pipefail` at the top: exit on the first failed command, treat unset variables as errors, and fail a pipeline if any part of it fails. Read the self-check question below for its gaps.
- `trap 'cleanup' EXIT` runs cleanup however the script ends.
- `mktemp` for temporary files, never a fixed name in `/tmp` (another user could create it first).
- Quote every variable: `rm -rf "$dir/"*` with an empty `$dir` is `rm -rf /*` if unquoted and unchecked. `set -u` catches the unset case; `${dir:?}` makes the script stop with an error if it's empty.
- Run [ShellCheck](https://www.shellcheck.net/) on everything. It catches most of these mistakes.
- Make scripts **idempotent**: running them twice should be safe (`mkdir -p`, check before you create, `ln -sf`).

### A complete example: a backup script

This is the kind of script you might be asked to write or review. It was run and checked with ShellCheck while writing this page.

```bash
#!/usr/bin/env bash
# backup.sh SOURCE_DIR DEST_DIR [KEEP]
# Makes a timestamped tar.gz of SOURCE_DIR in DEST_DIR and keeps the newest KEEP (default 7).
set -euo pipefail

usage() { echo "usage: $0 SOURCE_DIR DEST_DIR [KEEP]" >&2; exit 2; }
log()   { echo "$(date '+%F %T') $*" >&2; }

[[ $# -ge 2 && $# -le 3 ]] || usage
src=$1
dest=$2
keep=${3:-7}

[[ -d "$src" ]] || { log "source $src is not a directory"; exit 1; }
[[ "$keep" =~ ^[0-9]+$ ]] || { log "KEEP must be a number"; exit 2; }
mkdir -p "$dest"

name="$(basename "$src")-$(date +%Y%m%dT%H%M%S).tar.gz"
tmp=$(mktemp "$dest/.partial.XXXXXX")
trap 'rm -f "$tmp"' EXIT          # never leave a half-written archive behind

tar -czf "$tmp" -C "$(dirname "$src")" "$(basename "$src")"
mv "$tmp" "$dest/$name"
log "wrote $dest/$name ($(du -h "$dest/$name" | cut -f1))"

# delete all but the newest $keep archives; the timestamp in the name sorts by age
mapfile -t old < <(printf '%s\n' "$dest/$(basename "$src")"-*.tar.gz | sort -r | tail -n +"$((keep + 1))")
for f in "${old[@]}"; do
  rm -f -- "$f"
  log "removed old backup $f"
done
```

Things worth noticing: it checks its arguments before touching anything, writes to a temporary file and renames it at the end (so a half-written archive never looks like a good backup), cleans up the temporary file on any exit, logs to stderr with timestamps, and quotes every expansion. To run it nightly at 02:30 from cron: `30 2 * * * /usr/local/bin/backup.sh /srv/data /backups 7 >> /var/log/backup.log 2>&1`.

### Exercises

1. Write `retry.sh N CMD...` that runs a command up to N times, waiting 1, 2, 4... seconds between attempts, and exits with the command's last exit code.

   <details>
   <summary>Solution</summary>

   ```bash
   #!/usr/bin/env bash
   set -uo pipefail                 # no -e: we expect the command to fail sometimes
   [[ $# -ge 2 ]] || { echo "usage: $0 N CMD..." >&2; exit 2; }
   n=$1; shift
   delay=1
   for ((i = 1; i <= n; i++)); do
     "$@" && exit 0
     rc=$?
     echo "attempt $i/$n failed with $rc" >&2
     (( i < n )) && sleep "$delay" && delay=$((delay * 2))
   done
   exit "$rc"
   ```

   `shift` drops the first argument so `"$@"` is the command. Leaving out `-e` is deliberate; with it, the first failure would end the script.

   </details>

2. Write a script that prints a warning for every mounted filesystem over 80% full, and exits 1 if any were found.

   <details>
   <summary>Solution</summary>

   ```bash
   #!/usr/bin/env bash
   set -euo pipefail
   found=0
   while read -r use mount; do
     use=${use%\%}
     if (( use > 80 )); then
       echo "WARNING: $mount is ${use}% full"
       found=1
     fi
   done < <(df --output=pcent,target -x tmpfs -x devtmpfs | tail -n +2)
   exit "$found"
   ```

   `${use%\%}` strips the trailing `%`. Excluding tmpfs avoids noise from memory-backed filesystems.

   </details>

3. What's wrong with this, and how would you fix it? `for f in $(ls *.txt); do mv $f ${f%.txt}.bak; done`

   <details>
   <summary>Solution</summary>

   `$(ls ...)` splits on spaces, so `my file.txt` becomes two words, and the unquoted `$f` splits again in `mv`. Use the glob directly and quote: `for f in *.txt; do mv -- "$f" "${f%.txt}.bak"; done`. The `--` stops a file named `-rf.txt` being read as options. Add `shopt -s nullglob` so the loop doesn't run once with a literal `*.txt` when nothing matches.

   </details>

## Summary: what to understand

- **Pipes and redirection:** `|`, `>`, `>>`, `2>&1`, `<`, here-docs. Know that `cmd > file 2>&1` and `cmd 2>&1 > file` are different.
- **Exit codes:** 0 is success. `$?` holds the last one. `&&` and `||` chain on them.
- **Quoting:** double quotes expand variables, single quotes don't. Quote your variables (`"$file"`), always.
- **Text tools:** `grep`, `sed`, `awk`, `sort`, `uniq -c`, `cut`, `tr`, `xargs`, `find`, `jq` for JSON.
- **Safe scripts:**
  - `set -euo pipefail`: exit on error, on unset variables, and when any command in a pipeline fails.
  - `trap 'cleanup' EXIT` to remove temp files even when the script fails.
  - `mktemp` for temp files, never fixed paths in `/tmp`.
  - Make scripts idempotent: safe to run twice.
- **Job control and processes:** `&`, `jobs`, `fg`, `nohup`, `wait`, `timeout`.
- **cron and systemd timers:** cron runs with a minimal environment. Most "works in my shell, fails in cron" bugs are `PATH` or missing env vars.

## Useful one-liners to be able to write from scratch

```bash
# top 10 client IPs in an nginx access log
awk '{print $1}' access.log | sort | uniq -c | sort -rn | head

# count HTTP status codes
awk '{print $9}' access.log | sort | uniq -c | sort -rn

# lines with 5xx in the last 1000 lines
tail -n 1000 access.log | awk '$9 ~ /^5/'

# biggest directories under /var, one level deep
du -xh --max-depth=1 /var 2>/dev/null | sort -h | tail

# files deleted but still open
lsof +L1
```

## Labs

1. Do OverTheWire Bandit up to level 20 or so.
2. Write a backup script: tar a directory into a timestamped file, keep the last 7, log what it did. Use `set -euo pipefail`, `trap`, `mktemp`. Run it from cron. Break it (remove write permission on the target) and make sure it fails loudly.
3. Run [ShellCheck](https://www.shellcheck.net/) on every script you write. Fix what it finds.
4. Take your Nginx log from the beginner-tier lab and answer five questions with one-liners: requests per minute, top paths, 5xx count, slowest requests, unique user agents.

A LinkedIn post by Sai Chowdary Kukkapalli put it well: type the scripts, run them, break them, fix them. Reading scripts doesn't teach you much.

## Self-check questions

1. What does `set -euo pipefail` do, and what can still go wrong with it on? `easy`

   <details>
   <summary>Answer</summary>

   `-e` exits when a command fails, `-u` treats unset variables as errors, and `-o pipefail` makes a pipeline fail if any part fails, not only the last. Still wrong with it on: `-e` is ignored inside `if` conditions, `&&`/`||` lists and functions called from them; a failure inside `$(...)` in a `local` declaration is swallowed (`local x=$(false)` succeeds); `grep` returning 1 for "no match" kills the script; and a pipeline into `head` can fail with SIGPIPE. It's a safety net, not error handling.

   </details>

2. Why does a script work in your terminal but fail in cron? `easy`

   <details>
   <summary>Answer</summary>

   cron runs with a minimal environment: a short `PATH`, no shell profile or aliases, a different working directory (usually home), often `sh` instead of `bash`, no terminal, and none of your environment variables. Use absolute paths, set `PATH` and `SHELL` at the top of the crontab or script, `cd` explicitly, and redirect output to a log so you can see errors. Also check that `%` is escaped in the crontab line.

   </details>

3. Difference between `$*` and `"$@"`? `easy`

   <details>
   <summary>Answer</summary>

   Unquoted, both split every argument on whitespace and expand globs. Quoted, `"$*"` joins all arguments into one string (separated by the first character of `IFS`), while `"$@"` expands to each argument as its own word, preserved exactly. Use `"$@"` when passing arguments through to another command.

   </details>

4. How do you make sure a temp file is removed even if the script crashes? `easy`

   <details>
   <summary>Answer</summary>

   Create it with `mktemp`, then set a trap right away: `tmp=$(mktemp); trap 'rm -f "$tmp"' EXIT`. The EXIT trap runs on normal exit and on `set -e` failures; add `INT TERM` if you also want it on Ctrl-C and kill. Nothing runs on SIGKILL, so for important cleanup also put temp files somewhere that gets cleared (like a tmpfs `/tmp`).

   </details>

5. Write a one-liner to count 500s per minute from an access log. `easy`

   <details>
   <summary>Answer</summary>

   For the common nginx/Apache combined format, where field 4 is `[05/Dec/2026:10:15:32` and field 9 is the status:

   ```bash
   awk '$9 == 500 { print substr($4, 2, 17) }' access.log | sort | uniq -c
   ```

   `substr($4, 2, 17)` keeps `05/Dec/2026:10:15`, so each line counts one minute. Check the format before trusting field numbers; a quoted user agent with spaces doesn't move them, but a custom log format will.

   </details>

## Links

- [Greg's Wiki BashGuide](https://mywiki.wooledge.org/BashGuide) and [BashPitfalls](https://mywiki.wooledge.org/BashPitfalls).
- [ShellCheck](https://www.shellcheck.net/).
- [OverTheWire Bandit](https://overthewire.org/wargames/bandit/).
- [School of SRE](https://linkedin.github.io/school-of-sre/): Linux and shell modules.
