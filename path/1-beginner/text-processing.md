# Text processing: grep, regex, sed, awk and friends

Third page of the [Linux track](../../tracks/linux.md). **Prerequisite:** [the shell and the filesystem](linux-command-line.md), especially pipes. Most of what an SRE reads is text: logs, config files, command output, CSV and JSON. These tools let you answer "how many 500s per minute since the deploy?" in one line instead of opening a spreadsheet, and they come up in nearly every Linux interview round.

**Time:** 8-10 hours, mostly practice.

## Sample data

Create this file and use it for every example on the page:

```bash
cat > access.log <<'LOG'
10.0.0.1 - - [06/Dec/2026:10:00:01 +0000] "GET /index.html HTTP/1.1" 200 512 0.004
10.0.0.2 - - [06/Dec/2026:10:00:02 +0000] "GET /api/users HTTP/1.1" 500 87 1.250
10.0.0.1 - - [06/Dec/2026:10:00:02 +0000] "POST /api/login HTTP/1.1" 200 64 0.090
10.0.0.3 - - [06/Dec/2026:10:01:05 +0000] "GET /api/users HTTP/1.1" 503 0 5.001
10.0.0.2 - - [06/Dec/2026:10:01:09 +0000] "GET /health HTTP/1.1" 200 2 0.001
10.0.0.4 - - [06/Dec/2026:10:02:00 +0000] "GET /api/orders HTTP/1.1" 404 19 0.010
10.0.0.1 - - [06/Dec/2026:10:02:30 +0000] "GET /api/users HTTP/1.1" 500 87 1.300
LOG
```

Fields, split on spaces: 1 is the client IP, 4 the timestamp, 6-8 the request, 9 the status, 10 the bytes, 11 the response time in seconds.

## grep: find lines

```bash
grep 'api/users' access.log        # lines containing the text
grep -v health access.log          # lines NOT containing it
grep -c ' 500 ' access.log         # count matching lines
grep -i error app.log              # ignore case
grep -n POST access.log            # show line numbers
grep -r 'max_connections' /etc/    # search a directory tree
grep -l TODO *.py                  # only the names of files that match
grep -A2 -B1 'Traceback' app.log   # 2 lines after and 1 before each match (context)
grep -o '"[A-Z]* [^ ]*' access.log # print only the matching part
```

`grep -c` counts lines, not matches. `grep -o pattern | wc -l` counts matches.

## Regular expressions

A regular expression (regex) describes a pattern of text. The core is the same everywhere; the details differ by tool ([regex(7)](https://man7.org/linux/man-pages/man7/regex.7.html)).

| Pattern | Matches |
|---|---|
| `abc` | the literal text abc |
| `.` | any one character |
| `[abc]` / `[0-9]` / `[^0-9]` | one of a, b, c / one digit / one non-digit |
| `^` / `$` | start / end of the line |
| `*` | zero or more of the previous thing |
| `+` | one or more (extended regex) |
| `?` | zero or one (extended regex) |
| `{3}` / `{2,4}` | exactly 3 / between 2 and 4 (extended regex) |
| `(a\|b)` | a or b, as a group (extended regex) |
| `\.` | a literal dot (escape special characters with `\`) |

**Basic vs extended:** plain `grep` and `sed` use basic regex, where `+ ? { } ( ) |` are literal unless escaped. `grep -E` and `sed -E` use extended regex, where they're special. Use `-E` and save yourself the backslashes. `awk` always uses extended regex.

```bash
grep -E ' 5[0-9]{2} ' access.log            # any 5xx status
grep -E '^10\.0\.0\.(1|2) ' access.log      # two specific IPs
grep -E '"(POST|PUT|DELETE) ' access.log    # write requests
grep -E '[0-9]+\.[0-9]{3}$' access.log      # lines ending in a time like 1.250
```

Regex matches text, not meaning: `'^10\.0\.0\.1 '` (with a trailing space inside the quotes) matches 10.0.0.1 but not 10.0.0.10. Without the space it would match both. Being precise about where a match ends is most of the skill.

## cut, sort, uniq, tr, wc

```bash
cut -d' ' -f1 access.log                   # first space-separated field
cut -d: -f1,7 /etc/passwd                  # fields 1 and 7, colon-separated
sort file                                  # alphabetical
sort -n / sort -h / sort -r                # numeric / human sizes (1K, 2M) / reverse
sort -t, -k3,3n data.csv                   # by the third comma-separated column, numerically
sort -u                                    # sort and remove duplicates
uniq -c                                    # count ADJACENT duplicates; sort first
tr 'a-z' 'A-Z'                             # translate characters
tr -s ' '                                  # squeeze repeated spaces into one
wc -l                                      # count lines
```

The pattern `... | sort | uniq -c | sort -rn | head` ("what are the most common values?") is worth knowing by heart:

```bash
cut -d' ' -f9 access.log | sort | uniq -c | sort -rn      # requests per status code
```

## sed: edit streams

`sed` reads lines, applies editing commands, and prints the result. It doesn't change the file unless you ask it to.

```bash
sed 's/HTTP\/1.1/HTTP1/' access.log         # substitute the first match on each line
sed 's/10\.0\.0\./host-/g' access.log       # g = every match on the line
sed -n '3,5p' access.log                    # print only lines 3-5 (-n turns off automatic printing)
sed '/health/d' access.log                  # delete lines matching a pattern
sed -E 's/^([0-9.]+) .*" ([0-9]{3}) .*/\1 \2/' access.log   # capture groups: print IP and status
sed -i.bak 's/^Port 22$/Port 2222/' sshd_config             # edit in place, keep a .bak copy
```

- You can use another delimiter when the pattern has slashes: `s#/api/v1#/api/v2#g`.
- `-i` edits the file in place. GNU sed writes to a temporary file and replaces the original ([GNU sed manual](https://www.gnu.org/software/sed/manual/sed.html)). On macOS (BSD sed) `-i` needs an argument, so `sed -i '' ...`; scripts that must run on both should use `-i.bak`.
- Test without `-i` first, look at the output, then add `-i`.

## awk: fields and arithmetic

`awk` splits each line into fields (`$1`, `$2`, ... and `$0` for the whole line) and runs a small program on each line. It's the tool for "sum", "average", "group by" and "filter by a column".

```bash
awk '{print $1, $9}' access.log                       # IP and status
awk '$9 >= 500' access.log                            # lines where status is 500 or more
awk '$11 > 1 {print $7, $11}' access.log              # slow requests: path and time
awk -F: '$3 >= 1000 {print $1}' /etc/passwd           # -F sets the separator: regular users
awk '{sum += $10} END {print sum}' access.log         # total bytes
awk '{n++; t += $11} END {printf "%.3f\n", t/n}' access.log   # average response time
awk '{c[$9]++} END {for (s in c) print s, c[s]}' access.log   # count by status (an associative array)
awk 'NR > 1' data.csv                                 # skip the header line (NR = line number)
awk '/api/ && $9 == 500 {print $4}' access.log        # regex and a condition together
```

A program is `pattern { action }`. Leave out the pattern and the action runs for every line; leave out the action and matching lines are printed. `BEGIN { }` runs before the first line, `END { }` after the last.

## xargs and find

`xargs` turns lines of input into arguments for another command:

```bash
find /var/log -name '*.gz' -mtime +30 | xargs rm               # breaks on names with spaces
find /var/log -name '*.gz' -mtime +30 -print0 | xargs -0 rm    # safe: NUL-separated
find . -name '*.py' -exec grep -l 'import os' {} +             # find can do it by itself
grep -l TODO *.go | xargs -n1 wc -l                            # one file per wc call
```

## jq: JSON

Many tools and APIs output JSON. `jq` is to JSON what awk is to text.

```bash
echo '{"name":"web","replicas":3,"ports":[80,443]}' | jq '.replicas'      # 3
kubectl get pods -o json | jq -r '.items[].metadata.name'                 # every pod name
kubectl get pods -o json | jq -r '.items[] | select(.status.phase != "Running") | .metadata.name'
curl -s https://api.github.com/repos/torvalds/linux | jq '{stars: .stargazers_count, forks}'
```

`-r` prints raw strings without quotes, which you want when piping into other commands.

## Exercises

All use `access.log` from the top of the page. Write each one yourself before opening the solution.

1. Count requests per client IP, most active first.

   <details>
   <summary>Solution</summary>

   `awk '{print $1}' access.log | sort | uniq -c | sort -rn`. Result: 10.0.0.1 with 3, 10.0.0.2 with 2, then 10.0.0.3 and 10.0.0.4 with 1 each.

   </details>

2. Print the path of every request that returned a 5xx status.

   <details>
   <summary>Solution</summary>

   `awk '$9 ~ /^5/ {print $7}' access.log` prints `/api/users` three times. The `~` operator means "matches this regex". Add `| sort | uniq -c` to count them.

   </details>

3. What's the error rate (5xx as a share of all requests)?

   <details>
   <summary>Solution</summary>

   `awk '$9 >= 500 {e++} END {printf "%.1f%%\n", 100*e/NR}' access.log` prints 42.9% (3 of 7). `NR` in the `END` block is the total number of lines read.

   </details>

4. Count requests per minute.

   <details>
   <summary>Solution</summary>

   The timestamp looks like `[06/Dec/2026:10:00:01`. Cut it down to the minute: `awk '{print substr($4, 2, 17)}' access.log | uniq -c`. That gives 3 at 10:00, 2 at 10:01 and 2 at 10:02. `uniq -c` works here without sorting because a log is already in time order.

   </details>

5. Find the slowest request and print its time and path.

   <details>
   <summary>Solution</summary>

   `sort -k11,11nr access.log | head -1 | awk '{print $11, $7}'` gives `5.001 /api/users`. Or entirely in awk: `awk '$11 > max {max = $11; p = $7} END {print max, p}' access.log`.

   </details>

6. Replace every IP address with `x.x.x.x` (to share the log without client details) and save the result to a new file.

   <details>
   <summary>Solution</summary>

   `sed -E 's/^[0-9]{1,3}(\.[0-9]{1,3}){3}/x.x.x.x/' access.log > access.redacted.log`. Anchoring with `^` makes sure only the client field is replaced, not numbers elsewhere on the line.

   </details>

7. In `/etc/ssh/sshd_config`, show the settings that are actually active (not comments or blank lines).

   <details>
   <summary>Solution</summary>

   `grep -Ev '^\s*(#|$)' /etc/ssh/sshd_config`. `-v` inverts the match; the regex matches lines that are only optional whitespace followed by `#` or the end of the line. On newer systems also check included files in `/etc/ssh/sshd_config.d/`, or ask sshd itself: `sudo sshd -T` prints the effective configuration.

   </details>

8. A file has Windows line endings and your script fails with `$'\r': command not found`. Fix the file.

   <details>
   <summary>Solution</summary>

   Remove the carriage returns: `sed -i 's/\r$//' script.sh`, or `tr -d '\r' < script.sh > fixed.sh`, or `dos2unix script.sh` if installed. `cat -A script.sh` shows them as `^M` before the `$` at line ends.

   </details>

9. Print the average response time per path, slowest first.

   <details>
   <summary>Solution</summary>

   ```bash
   awk '{t[$7] += $11; n[$7]++} END {for (p in t) printf "%.3f %s\n", t[p]/n[p], p}' access.log | sort -rn
   ```

   `/api/users` averages 2.517 s, far above everything else. Two associative arrays keyed by path hold the sum and the count.

   </details>

## Checkpoint: you can now

- write a regex to match IPs, status codes and timestamps, and explain basic vs extended regex
- filter and count log lines with grep, and get the top values of any field with `sort | uniq -c | sort -rn`
- substitute and delete text with sed, including in place, safely
- sum, average, filter and group by a column with awk
- pull fields out of JSON with jq

**Next:** [shell scripting](shell.md): turning these one-liners into scripts you can trust.
