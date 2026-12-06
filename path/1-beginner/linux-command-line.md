# Linux from zero: the shell and the filesystem

This is the first page of the [Linux track](../../tracks/linux.md). It assumes nothing: if you've never opened a terminal, start here. By the end you'll be able to move around a Linux system, create and inspect files, combine commands with pipes, and find your own answers in the manual.

**Time:** 6-10 hours spread over a week, most of it typing commands.
**You need:** any Linux machine. A free cloud VM, a local VM (VirtualBox, UTM, Multipass), WSL on Windows, or a Docker container (`docker run -it --rm ubuntu bash`) all work. A Mac terminal is similar but not identical; use a Linux VM if you can.

## What a shell is

- The **kernel** is the core of the operating system. It runs programs, manages memory and talks to hardware. You never talk to it directly.
- A **shell** is a program that reads a line you type, works out what program you mean, asks the kernel to run it, and shows you the output. Bash is the most common shell on Linux; zsh is the default on macOS. Everything on this page works in both.
- A **terminal** (or terminal emulator) is the window the shell runs in. Over the network, SSH gives you a shell on another machine in the same way.
- The **prompt** is the shell telling you it's ready, for example `alice@web1:~$`. That's user `alice` on host `web1`, in directory `~` (her home directory). `$` means a normal user; `#` usually means root, the administrator.

A command line has a command, options and arguments:

```bash
ls -l /etc
# ls   = the program (list directory contents)
# -l   = an option (long format)
# /etc = an argument (which directory)
```

Options usually come in a short form (`-l`) and sometimes a long form (`--all`). Short options can be combined: `ls -l -a` is the same as `ls -la`.

## Getting help

You don't need to memorise options. You need to know where to look:

```bash
man ls          # the manual page; press / to search, n for next match, q to quit
ls --help       # short summary, built into most GNU tools
type cd         # is it a program, a shell builtin, or an alias?
which python3   # where is the program on disk?
apropos copy    # search manual page descriptions for a word
```

Manual pages have numbered sections: 1 is user commands, 5 is file formats, 8 is admin commands. `man 5 crontab` shows the file format; `man crontab` shows the command. The [man7.org](https://man7.org/linux/man-pages/) site has the same pages online.

## The filesystem tree

Linux has one tree of directories, starting at `/` (called "root", not to be confused with the root user). Disks, USB sticks and network shares are attached ("mounted") somewhere in this tree rather than getting drive letters. The layout follows the [Filesystem Hierarchy Standard](https://refspecs.linuxfoundation.org/FHS_3.0/fhs/index.html):

| Directory | What lives there |
|---|---|
| `/etc` | system configuration files (text) |
| `/home` | users' home directories, e.g. `/home/alice` |
| `/root` | the root user's home directory |
| `/usr` | installed programs and libraries (`/usr/bin`, `/usr/lib`) |
| `/var` | data that changes: logs in `/var/log`, caches, spools, databases |
| `/tmp` | temporary files, often cleared on reboot |
| `/opt` | optional, self-contained software packages |
| `/dev` | device files: disks (`/dev/sda`, `/dev/nvme0n1`), `/dev/null` |
| `/proc`, `/sys` | not real files: windows into the kernel's view of processes and hardware |
| `/boot` | the kernel and boot loader files |

Paths come in two kinds:

- **Absolute** paths start at `/`: `/var/log/syslog`.
- **Relative** paths start where you are: if you're in `/var`, then `log/syslog` means the same file.
- `.` is the current directory, `..` the parent, `~` your home directory, `-` (with `cd`) the previous directory.

## Moving around and looking

```bash
pwd                 # print working directory: where am I?
ls                  # list files here
ls -la              # long format, including hidden files (names starting with .)
ls -lh /var/log     # human-readable sizes
cd /etc             # change directory
cd ..               # up one level
cd                  # back home
cd -                # back to where you were
tree -L 2 /etc      # a tree view, if the tree package is installed
```

Reading `ls -l` output:

```text
-rw-r--r-- 1 alice staff  4096 Dec  6 10:15 notes.txt
│└──┬────┘ │ └─┬─┘ └─┬─┘  └┬─┘ └────┬─────┘ └───┬───┘
│ permissions │  owner group size   modified     name
type           link count
```

The first character is the type: `-` regular file, `d` directory, `l` symbolic link. Permissions are covered on the [next page](linux-users-permissions-packages.md).

## Working with files

```bash
touch notes.txt              # create an empty file (or update its timestamp)
mkdir -p projects/demo       # make a directory; -p makes parents as needed
cp notes.txt projects/       # copy
cp -r projects backup        # copy a directory recursively
mv notes.txt todo.txt        # move or rename
rm todo.txt                  # delete; there's no recycle bin
rm -r backup                 # delete a directory and everything in it
rmdir projects/demo          # delete an empty directory
ln -s /var/log/syslog sl     # symbolic link (a shortcut)
file /bin/ls                 # what kind of file is this?
stat notes.txt               # all the metadata
```

`rm -rf` deletes without asking and can't be undone. Before running it, run `ls` with the same path to see what you're about to delete. A space in the wrong place (`rm -rf / tmp/x` instead of `rm -rf /tmp/x`) has destroyed many systems.

## Reading files

```bash
cat file.txt            # print the whole file
less /var/log/syslog    # page through: space, b, /search, n, G (end), q
head -n 20 file.txt     # first 20 lines
tail -n 50 file.txt     # last 50 lines
tail -f /var/log/syslog # follow new lines as they're written (Ctrl-C to stop)
wc -l file.txt          # count lines
```

To edit files you need an editor. `nano` is the easiest to start with (the shortcuts are shown at the bottom). Learn the basics of `vim` too, because it's on every server: `vim file` opens it, `i` starts inserting text, `Esc` stops, `:wq` saves and quits, `:q!` quits without saving. Running `vimtutor` teaches the rest in 30 minutes.

## Wildcards (globbing)

The shell expands wildcards before the command runs:

```bash
ls *.log          # every name ending in .log
ls file?.txt      # ? matches exactly one character: file1.txt, fileA.txt
ls report[0-9].pdf
echo /etc/*.conf  # see what the shell expands it to
```

If nothing matches, Bash passes the pattern through unchanged, which is why `rm *.bak` in an empty directory complains about a file literally called `*.bak`.

## Input, output and pipes

Every program starts with three streams: **standard input** (0), **standard output** (1) and **standard error** (2). By default input comes from the keyboard and both outputs go to the terminal. You can redirect them:

```bash
ls /etc > files.txt          # stdout to a file (overwrites)
ls /etc >> files.txt         # append
ls /nope 2> errors.txt       # stderr to a file
ls /etc /nope > all.txt 2>&1 # both to the same file
command > /dev/null 2>&1     # throw all output away
sort < names.txt             # stdin from a file
```

A **pipe** (`|`) connects one program's output to the next one's input. This is the most important idea in the Unix shell: small tools, each doing one thing, combined.

```bash
ls /usr/bin | wc -l                      # how many programs?
cat /etc/passwd | cut -d: -f1 | sort     # sorted list of user names
ps aux | grep nginx                      # is nginx running?
history | tail -20                       # your last 20 commands
du -sh /var/* 2>/dev/null | sort -h      # biggest things in /var
```

## Finding things

```bash
find /etc -name '*.conf'               # by name
find /var/log -mtime -1                # modified in the last day
find / -size +100M 2>/dev/null         # bigger than 100 MB
grep -r 'listen' /etc/nginx/           # search file contents
grep -i error app.log | wc -l          # count lines containing "error", any case
locate sshd_config                     # fast, from a database (if installed)
```

## Environment and variables

```bash
echo $HOME $USER $SHELL
echo $PATH        # directories the shell searches for programs, separated by :
name=alice        # a shell variable (no spaces around =)
echo "hi $name"
export EDITOR=vim # make it visible to programs you start
env | sort        # all exported variables
```

When you type `ls`, the shell looks through each directory in `$PATH` in order and runs the first `ls` it finds. "Command not found" means it isn't in any of them, or isn't installed.

Quotes matter: double quotes expand variables (`"$HOME"`), single quotes don't (`'$HOME'` is literally those five characters). Quote variables that might contain spaces.

## Processes, briefly

```bash
ps aux | less      # every process
top                # live view; q to quit (htop is friendlier if installed)
sleep 300 &        # run in the background
jobs               # background jobs of this shell
fg                 # bring the last one to the foreground
kill 12345         # ask process 12345 to exit
```

Ctrl-C stops the foreground program, Ctrl-Z pauses it (`bg` resumes it in the background), Ctrl-D ends input (and logs you out of a shell). Processes get their own page later: [Linux fundamentals](linux.md).

## Shell productivity

- **Tab** completes commands and file names. Press it twice to see the choices. Use it constantly; it prevents typos.
- **Up arrow** and **Ctrl-R** (reverse search) find earlier commands.
- **Ctrl-A / Ctrl-E** jump to the start or end of the line; **Ctrl-U** clears it.
- `!!` repeats the last command (`sudo !!` reruns it as root).
- `alias ll='ls -lah'` creates a shortcut. Put aliases in `~/.bashrc` to keep them.

## Exercises

Do these in order. Try each before opening the solution.

1. Find out which directory you start in after logging in, then list everything in it including hidden files.

   <details>
   <summary>Solution</summary>

   `pwd` shows your home directory, such as `/home/alice`. `ls -la` lists it including hidden files like `.bashrc` and `.profile`; `.` and `..` are the directory itself and its parent.

   </details>

2. Create `~/lab/a/b/c` in one command, put a file called `hello.txt` containing the word `hello` in `c`, then copy the whole `lab` tree to `~/lab-backup`.

   <details>
   <summary>Solution</summary>

   ```bash
   mkdir -p ~/lab/a/b/c
   echo hello > ~/lab/a/b/c/hello.txt
   cp -r ~/lab ~/lab-backup
   cat ~/lab-backup/a/b/c/hello.txt
   ```

   </details>

3. How many lines are in `/etc/passwd`? How many of those users have `/bin/bash` as their shell?

   <details>
   <summary>Solution</summary>

   `wc -l /etc/passwd` counts lines. `grep -c '/bin/bash$' /etc/passwd` counts lines ending in `/bin/bash` (`-c` counts, `$` anchors the end of the line).

   </details>

4. List the five largest files in `/var/log` (you may need `sudo`).

   <details>
   <summary>Solution</summary>

   `sudo ls -lS /var/log | head -6` sorts by size (`-S`); the first line is the total. A version that looks in subdirectories too: `sudo find /var/log -type f -exec du -h {} + | sort -h | tail -5`.

   </details>

5. Run `ls /etc /does-not-exist`. Send the normal output to `out.txt` and the error to `err.txt`. Then do it again sending both to one file.

   <details>
   <summary>Solution</summary>

   ```bash
   ls /etc /does-not-exist > out.txt 2> err.txt
   ls /etc /does-not-exist > both.txt 2>&1
   ```

   The order matters in the second one: `2>&1` means "send stderr wherever stdout is going now", so it must come after `> both.txt`.

   </details>

6. Find every file under `/etc` whose name ends in `.conf` and that was changed in the last 30 days.

   <details>
   <summary>Solution</summary>

   `sudo find /etc -name '*.conf' -mtime -30`. The quotes stop the shell expanding `*.conf` itself before `find` sees it.

   </details>

7. Explain what `cat /etc/passwd | cut -d: -f7 | sort | uniq -c | sort -rn` prints.

   <details>
   <summary>Solution</summary>

   It takes the seventh colon-separated field of each line (the login shell), sorts them so identical ones are together, counts each distinct value (`uniq -c` only merges adjacent lines, hence the first sort), and sorts by that count, highest first. The result is a list of shells and how many users have each.

   </details>

8. You typed `ls` and got `command not found`. List three possible reasons and how you'd check each.

   <details>
   <summary>Solution</summary>

   The program isn't installed (check with your package manager, or look for it: `ls /usr/bin/ls`). Your `PATH` is broken, for example overwritten by a script (`echo $PATH`; run `/usr/bin/ls` directly to prove it). You're in a minimal container or rescue shell that doesn't have it (`cat /etc/os-release`, `type ls`).

   </details>

## Checkpoint: you can now

- explain the difference between the kernel, a shell and a terminal
- navigate the filesystem with absolute and relative paths and say what lives in `/etc`, `/var`, `/usr` and `/tmp`
- create, copy, move, find and delete files safely
- redirect output and errors, and build a pipeline of three or four commands
- look up any command's options in `man` without searching the web

**Next:** [users, permissions and packages](linux-users-permissions-packages.md).
