# Users, permissions, sudo and packages

Second page of the [Linux track](../../tracks/linux.md). **Prerequisite:** [the shell and the filesystem](linux-command-line.md). Here you learn who is allowed to do what on a Linux system, how to act as the administrator safely, and how software gets installed and updated. These are the first things that go wrong on a real server ("permission denied", "sudo: command not found", a broken package upgrade).

**Time:** 6-8 hours.

## Users and groups

- Every process runs as a **user**, identified by a number, the **UID**. Names are only for humans; the kernel checks numbers.
- **UID 0 is root**, the superuser. The kernel skips most permission checks for it ([passwd(5)](https://man7.org/linux/man-pages/man5/passwd.5.html)).
- **System users** (for services like `www-data`, `postgres`, `sshd`) have low UIDs and usually can't log in. Regular users created by `useradd` get UIDs from 1000 upwards by default ([login.defs(5)](https://man7.org/linux/man-pages/man5/login.defs.5.html)).
- A user has one **primary group** and can be in many **supplementary groups**. Groups let several users share access to files.

Where it's stored:

```text
/etc/passwd   name:x:UID:GID:comment:home:shell    readable by everyone
/etc/shadow   name:password-hash:...               readable only by root
/etc/group    group-name:x:GID:member1,member2
```

The `x` in `/etc/passwd` means the password hash is in `/etc/shadow`. Moving hashes out of a world-readable file stopped anyone on the box from copying them to crack offline.

```bash
id                       # your UID, GID and groups
id postgres              # someone else's
whoami
getent passwd alice      # works with LDAP/SSSD users too, unlike grep /etc/passwd
sudo useradd -m -s /bin/bash bob     # create a user with a home directory
sudo passwd bob                      # set their password
sudo usermod -aG docker bob          # add to a supplementary group (-a = append!)
sudo userdel -r bob                  # delete, with home directory
groups bob
```

`usermod -G docker bob` without `-a` replaces all of bob's supplementary groups with just `docker`. That's a classic way to lock someone out of `sudo`. Group changes only apply to new logins; the user has to log out and back in (or run `newgrp`).

## File permissions

Every file has an owner, a group, and three sets of permissions: for the **owner** (u), the **group** (g) and **others** (o).

```text
-rwxr-x--- 1 alice devs 1234 Dec 6 app.sh
 └┬┘└┬┘└┬┘
  u  g  o
```

| Letter | On a file | On a directory |
|---|---|---|
| `r` read | read the contents | list the names in it |
| `w` write | change the contents | create, delete or rename entries in it |
| `x` execute | run it as a program | enter it (`cd`) and reach files inside it |

The directory rules surprise people:

- Deleting a file needs write permission on the **directory**, not on the file. You can delete a read-only file in your own directory.
- To read `/a/b/c.txt` you need `x` on `/a` and `/a/b` and `r` on `c.txt`. "Permission denied" on a file you can read often means a parent directory is missing `x`.

### Numbers

Each permission is a bit: r = 4, w = 2, x = 1. Add them per set:

| Mode | Meaning | Typical use |
|---|---|---|
| `644` | rw-r--r-- | ordinary files |
| `755` | rwxr-xr-x | programs, directories |
| `600` | rw------- | private files: SSH private keys, secrets |
| `700` | rwx------ | private directories, like `~/.ssh` |
| `775` / `664` | group-writable | shared project directories |

```bash
chmod 640 config.yml          # numeric
chmod u+x script.sh           # symbolic: add execute for the owner
chmod -R g+w /srv/shared      # recursive
chmod o-rwx secret.txt        # remove everything for others
sudo chown alice:devs file    # change owner and group
sudo chgrp devs file
```

Avoid `chmod 777`. It lets every user and every compromised service on the box change the file. When something only works with 777, the real problem is the owner or group; fix that instead.

### umask: the default permissions

New files start from 666 (rw for everyone) and directories from 777, then the **umask** removes bits. The typical default umask is 022, which removes write for group and others, giving files 644 and directories 755 ([umask(2)](https://man7.org/linux/man-pages/man2/umask.2.html)). A umask of 077 makes everything private.

```bash
umask          # show it, e.g. 0022
umask 027      # files 640, directories 750 for this shell
```

### Special bits

- **setuid** (`chmod u+s`, shows as `s` in the owner's execute slot): the program runs as the file's **owner**, not as the user who started it. `/usr/bin/passwd` is setuid root so ordinary users can change their own password in `/etc/shadow`. A setuid-root binary with a bug is a privilege escalation, so audit them: `find / -perm -4000 -type f 2>/dev/null`.
- **setgid** on a directory (`chmod g+s`): new files inside inherit the directory's group. That's how you make a shared team directory work.
- **sticky bit** on a directory (`chmod +t`, shows as `t`): users can only delete or rename files they own, even though everyone can write to the directory. `/tmp` is `1777` for this reason ([chmod(1)](https://man7.org/linux/man-pages/man1/chmod.1.html)).

### ACLs, briefly

When owner/group/other isn't enough (two groups need different access), use ACLs:

```bash
setfacl -m u:carol:r report.csv     # give carol read access
getfacl report.csv                  # a + at the end of ls -l's mode means ACLs exist
```

## Becoming root: sudo

Logging in as root is risky: every typo runs with full power, and there's no record of who did what. **sudo** runs one command as root (or another user), asks for *your* password, and logs it.

```bash
sudo apt update            # one command as root
sudo -u postgres psql      # as another user
sudo -i                    # a root login shell; use sparingly
sudo -l                    # what am I allowed to run?
```

Who can use sudo is set in `/etc/sudoers` and files in `/etc/sudoers.d/`. **Always edit them with `visudo`**, which locks the file and checks the syntax before saving ([visudo](https://www.sudo.ws/docs/man/visudo.man/)). A syntax error in sudoers can leave nobody able to use sudo.

```text
# /etc/sudoers.d/devs  (edit with: sudo visudo -f /etc/sudoers.d/devs)
%devs   ALL=(ALL) ALL                                  # members of devs can run anything
deploy  ALL=(root) NOPASSWD: /usr/bin/systemctl restart myapp   # one command, no password
```

On Debian and Ubuntu the admin group is usually `sudo`; on Red Hat family systems it's `wheel`. Logs of sudo use go to the auth log (`/var/log/auth.log` or `/var/log/secure`) or the journal (`journalctl _COMM=sudo`).

`sudo echo hi > /root/x` fails, because the redirect is done by your shell, not by sudo. Use `echo hi | sudo tee /root/x`.

## Packages

Software on Linux is installed from **packages**: archives with the files, metadata and a list of dependencies. A **package manager** downloads them from **repositories**, resolves dependencies, and tracks what's installed so it can upgrade or remove it cleanly.

| | Debian, Ubuntu | RHEL, Fedora, Rocky, Amazon Linux |
|---|---|---|
| Package format | `.deb` | `.rpm` |
| Low-level tool | `dpkg` | `rpm` |
| High-level tool | `apt` | `dnf` (older: `yum`) |
| Refresh the package list | `apt update` | (automatic) `dnf makecache` |
| Install | `apt install nginx` | `dnf install nginx` |
| Upgrade everything | `apt upgrade` | `dnf upgrade` |
| Remove | `apt remove nginx` | `dnf remove nginx` |
| Search | `apt search nginx` | `dnf search nginx` |
| Which package owns a file? | `dpkg -S /usr/sbin/nginx` | `rpm -qf /usr/sbin/nginx` |
| List a package's files | `dpkg -L nginx` | `rpm -ql nginx` |
| Repository config | `/etc/apt/sources.list.d/` | `/etc/yum.repos.d/` |

Things that matter on servers:

- **Pin versions** of the things your service depends on, and upgrade on purpose, not by accident in the middle of the night.
- **Security updates:** `unattended-upgrades` (Debian/Ubuntu) or `dnf-automatic` apply them automatically. Decide whether reboots for kernel updates are automatic or scheduled.
- **Repositories are trust.** Adding a third-party repository lets its owner run code as root on your machine at the next upgrade. Only add signed repositories you trust.
- **Kernel updates need a reboot** to take effect. `uname -r` shows the running kernel; compare it with the installed one.
- Other ways software arrives: language package managers (`pip`, `npm`), containers, `snap`/`flatpak`, and plain tarballs in `/opt`. Know which one installed a given program before you upgrade or remove it.

## Exercises

1. Create a group `devs`, two users `ann` and `ben` in it, and a directory `/srv/project` where both can create files, new files belong to group `devs`, and nobody else can see inside.

   <details>
   <summary>Solution</summary>

   ```bash
   sudo groupadd devs
   sudo useradd -m -G devs ann
   sudo useradd -m -G devs ben
   sudo mkdir /srv/project
   sudo chown root:devs /srv/project
   sudo chmod 2770 /srv/project      # 2 = setgid, 770 = rwx for owner and group, nothing for others
   ls -ld /srv/project               # drwxrws---
   ```

   Test with `sudo -u ann touch /srv/project/a` and `ls -l /srv/project`: the file's group is `devs` because of setgid. If `ann`'s umask is 022, `ben` can read but not edit her files; a umask of 002 for both, or a default ACL (`setfacl -d -m g:devs:rw /srv/project`), fixes that.

   </details>

2. What does `chmod 4755 /usr/local/bin/tool` do, and why should it worry you?

   <details>
   <summary>Solution</summary>

   It sets rwxr-xr-x plus setuid. If the file is owned by root, anyone who runs it gets root's privileges for the duration of that program. Any bug in it, or any way to make it run another command, gives users root. Only a few audited programs (like `passwd`) should be setuid root.

   </details>

3. User `carol` gets "Permission denied" reading `/data/reports/q3.csv`, which is `-rw-r--r--`. What do you check?

   <details>
   <summary>Solution</summary>

   The parent directories: she needs `x` on `/data` and `/data/reports` (`namei -l /data/reports/q3.csv` shows the permissions of every component). Then ACLs (`getfacl`), mandatory access control like SELinux or AppArmor (`ls -Z` shows SELinux labels; see [security basics](../2-intermediate/security-basics.md#selinux-and-apparmor)), and whether the filesystem is mounted with restrictive options.

   </details>

4. You added `deploy` to the `docker` group but `docker ps` still says permission denied for that user. Why?

   <details>
   <summary>Solution</summary>

   Group membership is read at login. Existing sessions keep the old group list. The user needs to log out and in again (or `newgrp docker` in the current shell). Note too that membership of the `docker` group is effectively root on that host, because the Docker daemon will start privileged containers for any member.

   </details>

5. Find which package installed `/usr/bin/curl` and list the other files it installed.

   <details>
   <summary>Solution</summary>

   Debian/Ubuntu: `dpkg -S /usr/bin/curl`, then `dpkg -L curl`. RHEL family: `rpm -qf /usr/bin/curl`, then `rpm -ql curl`.

   </details>

6. A colleague edited `/etc/sudoers` with `nano` and now `sudo` prints a parse error for everyone. There's no root password. How do you recover?

   <details>
   <summary>Solution</summary>

   With no working sudo and no root password, you need another way in: `pkexec visudo` if polkit is set up, the cloud provider's serial console or recovery mode, or booting into single-user/rescue mode and fixing the file. On a cloud VM you can also detach the root volume, attach it to another instance, fix the file and reattach. The lesson is to use `visudo` (which checks syntax first) and to put changes in a separate file under `/etc/sudoers.d/`.

   </details>

7. Why is `sudo cat secret > /root/copy` going to fail, and what's the fix?

   <details>
   <summary>Solution</summary>

   The redirection `> /root/copy` is performed by your own, unprivileged shell before `sudo` runs, so the shell can't open `/root/copy` for writing. Use `sudo cat secret | sudo tee /root/copy > /dev/null`, or `sudo sh -c 'cat secret > /root/copy'`.

   </details>

## Checkpoint: you can now

- read `ls -l` output and work out exactly who can read, write or enter a file or directory
- set permissions with numbers and letters, and explain umask, setuid, setgid and the sticky bit
- create users and groups and grant narrow sudo rights with `visudo`
- install, upgrade, query and remove packages on both Debian and Red Hat family systems

**Next:** [text processing: grep, sed, awk and regex](text-processing.md), then [shell scripting](shell.md).
