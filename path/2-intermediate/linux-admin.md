# Linux system administration

Part of the [Linux track](../../tracks/linux.md). **Prerequisites:** the tier 1 Linux pages, ending with [Linux fundamentals](../1-beginner/linux.md). This page covers running a server: services and logs, scheduled jobs, how the machine boots, disks and filesystems, and remote access with SSH. It's the bridge between knowing commands and the [Linux internals](../4-staff/linux-internals.md) page, and most of it shows up in practical troubleshooting rounds ("the service won't start", "the disk is full", "the box didn't come back after a reboot").

**Time:** 15-20 hours with a VM you can break.

## systemd: services

On almost every current distribution, PID 1 is **systemd**. It starts everything else, restarts what crashes, and collects logs. The things it manages are **units**: `.service` (a program), `.timer` (a schedule), `.mount`, `.socket`, `.target` (a group of units, like `multi-user.target`).

```bash
systemctl status nginx          # state, main PID, recent log lines
systemctl start|stop|restart|reload nginx
systemctl enable --now nginx    # start at boot, and start now
systemctl disable nginx
systemctl is-active nginx; systemctl is-enabled nginx
systemctl list-units --failed   # what's broken right now
systemctl cat nginx             # the unit file(s) actually in use, including overrides
systemctl edit nginx            # create an override in /etc/systemd/system/nginx.service.d/
systemctl daemon-reload         # re-read unit files after editing them by hand
```

A unit file for your own service:

```ini
# /etc/systemd/system/myapp.service
[Unit]
Description=My app
After=network-online.target
Wants=network-online.target

[Service]
User=myapp
WorkingDirectory=/opt/myapp
ExecStart=/opt/myapp/bin/server --port 8080
Restart=on-failure
RestartSec=2
Environment=LOG_LEVEL=info
# hardening: read-only system, private /tmp, no privilege gain
ProtectSystem=strict
ReadWritePaths=/var/lib/myapp
PrivateTmp=yes
NoNewPrivileges=yes

[Install]
WantedBy=multi-user.target
```

What the important settings mean ([systemd.service(5)](https://man7.org/linux/man-pages/man5/systemd.service.5.html), [systemd.unit(5)](https://man7.org/linux/man-pages/man5/systemd.unit.5.html)):

- `Restart=` takes `no` (the default), `on-success`, `on-failure`, `on-abnormal`, `on-watchdog`, `on-abort` or `always`. Most services want `on-failure`.
- **Start rate limiting:** by default a unit that starts more than 5 times in 10 seconds is refused further starts ([systemd-system.conf(5)](https://man7.org/linux/man-pages/man5/systemd-system.conf.5.html)). A crash-looping service ends up `failed` with "start request repeated too quickly"; fix the cause, then `systemctl reset-failed myapp`.
- `Wants=`/`Requires=` say what else to start; `After=`/`Before=` say in what order. They're independent: `Wants=` without `After=` starts both at the same time.
- `Type=` tells systemd when the service counts as started: `simple`/`exec` (as soon as it's launched), `notify` (when it says so), `forking` (old-style daemons), `oneshot` (scripts that run and exit).
- Never edit files in `/usr/lib/systemd/system/` (or `/lib/systemd/system/`); package upgrades overwrite them. Use `systemctl edit`, which writes a drop-in in `/etc`.

## Logs: journald, syslog and logrotate

```bash
journalctl -u nginx                  # one unit's logs
journalctl -u nginx -f               # follow
journalctl -u nginx --since "10 min ago"
journalctl -p err -b                 # errors and worse since this boot
journalctl -b -1                     # the previous boot (needs persistent storage)
journalctl -k                        # kernel messages, like dmesg
journalctl --disk-usage
journalctl _PID=1234                 # by field
```

- journald keeps logs in `/run/log/journal` (memory, lost at reboot) or `/var/log/journal` (disk). With the default `Storage=auto`, logs persist only if `/var/log/journal` exists ([journald.conf(5)](https://man7.org/linux/man-pages/man5/journald.conf.5.html)). If `journalctl -b -1` says there's no previous boot, that's why. Create the directory (`mkdir -p /var/log/journal`, restart journald) before you need it.
- Many systems also run rsyslog, writing text files to `/var/log/syslog` or `/var/log/messages`, and `/var/log/auth.log` or `/var/log/secure`.
- Applications writing their own log files need **logrotate**. The default is rename-and-signal (the app reopens its log). `copytruncate` copies the file then truncates it, for apps that can't reopen logs, and can lose the lines written between the copy and the truncate ([logrotate(8)](https://man7.org/linux/man-pages/man8/logrotate.8.html)).
- Deleting a log file that a process still has open doesn't free space (see [Linux fundamentals](../1-beginner/linux.md#filesystems)). Truncate it instead: `: > /var/log/app.log`.

## Scheduled jobs: cron and systemd timers

**cron** lines have five time fields, then the command ([crontab(5)](https://man7.org/linux/man-pages/man5/crontab.5.html)):

```text
# min hour day-of-month month day-of-week  command
  30  2    *            *     *            /usr/local/bin/backup.sh >> /var/log/backup.log 2>&1
  */5 *    *            *     *            /usr/local/bin/check.sh
  0   9    *            *     1-5          /usr/local/bin/report.sh      # weekdays at 09:00
```

- `crontab -e` edits your own; `/etc/crontab` and `/etc/cron.d/*` have an extra user field; `/etc/cron.daily/` and friends hold scripts.
- If both day-of-month and day-of-week are set (not `*`), cron runs when **either** matches: `30 4 1,15 * 5` runs on the 1st, the 15th and every Friday.
- cron runs with a minimal environment: short `PATH`, no profile, `sh` not bash. Use absolute paths and log output, or failures vanish. `%` must be escaped as `\%`.

**systemd timers** do the same with better logging and catch-up for missed runs:

```ini
# /etc/systemd/system/backup.timer          (pairs with backup.service)
[Timer]
OnCalendar=*-*-* 02:30:00
Persistent=true
RandomizedDelaySec=10m

[Install]
WantedBy=timers.target
```

`Persistent=true` runs the job right away at boot if the machine was off when it should have run ([systemd.timer(5)](https://man7.org/linux/man-pages/man5/systemd.timer.5.html)). `RandomizedDelaySec` spreads a fleet's jobs so 5,000 servers don't hit the backup store at 02:30:00 exactly. `systemctl list-timers` shows the next and last runs; the job's output is in `journalctl -u backup`.

## How Linux boots

1. **Firmware** (UEFI on modern machines, BIOS on old ones) tests hardware and finds a boot loader. UEFI loads it from a small FAT partition, the EFI system partition, usually mounted at `/boot/efi`.
2. The **boot loader** (usually GRUB 2) shows a menu, loads the kernel and the initramfs into memory, and passes the kernel its command line (`cat /proc/cmdline` shows it).
3. The **kernel** initialises hardware and mounts the **initramfs**, a small temporary root filesystem with the drivers and tools needed to find the real root (disk controllers, LVM, RAID, encryption). It's rebuilt by `update-initramfs` (Debian) or `dracut` (Red Hat).
4. The initramfs mounts the real root filesystem and hands over to **PID 1**, systemd.
5. **systemd** reads `/etc/fstab`, mounts filesystems, and starts units until it reaches the default target (`systemctl get-default`, usually `multi-user.target` on servers).

Debugging a slow or broken boot:

```bash
systemd-analyze                     # total boot time
systemd-analyze blame               # slowest units
systemd-analyze critical-chain      # the chain that actually delayed boot
journalctl -b -1 -p warning         # what went wrong last boot
```

When a machine doesn't come back at all, you need a console: the cloud provider's serial console or screenshot, or a physical/IPMI console. The most common causes are a bad `/etc/fstab` entry (systemd waits for a disk that isn't there, then drops to emergency mode), a full root filesystem, a kernel or initramfs that's missing a driver, and network configuration that stopped the host being reachable.

## Disks, filesystems and mounts

```bash
lsblk -f                    # disks, partitions, filesystems, UUIDs, mount points
blkid                       # UUIDs and filesystem types
df -hT                      # usage per mounted filesystem, with type
df -i                       # inode usage
findmnt                     # mount tree
sudo fdisk -l               # partition tables (or parted -l, gdisk)
```

Making a new disk usable:

```bash
sudo parted /dev/sdb --script mklabel gpt mkpart data ext4 0% 100%
sudo mkfs.ext4 /dev/sdb1                     # or mkfs.xfs
sudo mkdir /data && sudo mount /dev/sdb1 /data
```

To mount it at every boot, add it to `/etc/fstab` by **UUID** (device names like `/dev/sdb` can change between boots):

```text
# device                                  mount  type  options          dump pass
UUID=3f1c...-9a2e                          /data  ext4  defaults,nofail  0    2
```

- The sixth field is the fsck order: 1 for the root filesystem, 2 for others, 0 to skip ([fstab(5)](https://man7.org/linux/man-pages/man5/fstab.5.html)).
- `nofail` means "don't fail the boot if this device is missing". Use it for anything that isn't needed to boot, such as a data disk or a network share. Without it, a missing disk can drop the machine into emergency mode.
- Test before you reboot: `sudo findmnt --verify` checks fstab, and `sudo mount -a` mounts everything in it. If `mount -a` fails, the reboot would have failed too.

**ext4 or XFS?** Both are mature. ext4 can be shrunk and grown; XFS can only grow, but handles very large filesystems and parallel I/O well and is the default on RHEL. Grow ext4 with `resize2fs`, XFS with `xfs_growfs`.

### LVM: flexible volumes

LVM puts a layer between disks and filesystems so you can resize and add disks without repartitioning:

- **Physical volumes** (PVs): disks or partitions given to LVM.
- **Volume group** (VG): a pool made of one or more PVs.
- **Logical volumes** (LVs): slices of the pool that you format and mount, like partitions you can resize.

```bash
sudo pvcreate /dev/sdb /dev/sdc
sudo vgcreate data /dev/sdb /dev/sdc
sudo lvcreate -n app -L 50G data
sudo mkfs.xfs /dev/data/app
sudo lvextend -r -L +20G /dev/data/app     # grow the LV and its filesystem together (-r)
sudo vgextend data /dev/sdd                # add a disk to the pool
pvs; vgs; lvs                              # summaries
```

`lvextend -r` ([lvextend(8)](https://man7.org/linux/man-pages/man8/lvextend.8.html)) resizes the filesystem as well; forgetting it is the classic "I extended the volume but `df` didn't change". LVM snapshots are useful for a quick consistent copy before an upgrade, but they slow writes while they exist and fill up; they're not backups.

### RAID

RAID combines disks for redundancy, speed or both. Linux software RAID is managed with `mdadm`, which supports linear, RAID 0, 1, 4, 5, 6 and 10 ([mdadm(8)](https://man7.org/linux/man-pages/man8/mdadm.8.html)).

| Level | How | Usable space with n disks | Survives |
|---|---|---|---|
| RAID 0 | striping | n | no failures; any disk loss loses everything |
| RAID 1 | mirroring | 1 disk's worth | n-1 failures |
| RAID 5 | striping with one parity | n-1 | 1 failure |
| RAID 6 | striping with two parity | n-2 | 2 failures |
| RAID 10 | mirrored pairs, striped | n/2 | 1 per mirror pair |

```bash
sudo mdadm --create /dev/md0 --level=1 --raid-devices=2 /dev/sdb /dev/sdc
cat /proc/mdstat                     # status and rebuild progress
sudo mdadm --detail /dev/md0
```

Rebuilding a large RAID 5 array reads every remaining disk in full, and a second failure or unreadable sector during that time loses the array; that's why RAID 6 or RAID 10 is preferred for big disks. **RAID is not a backup:** it faithfully mirrors an accidental `rm -rf` or a corrupted file. In the cloud you rarely build RAID yourself; block volumes are already replicated, and redundancy is handled across machines.

### Swap

Swap is disk space the kernel can move rarely used memory to. A little swap lets it push out truly idle pages; heavy swapping makes everything slow. Many Kubernetes nodes run without swap. Check with `swapon --show` and `free -h`; watch `si`/`so` in `vmstat 1`.

## SSH

### Keys

SSH logs in with a key pair: a **private key** that never leaves your machine and a **public key** you put on servers.

```bash
ssh-keygen -t ed25519 -C "alice@laptop"      # creates ~/.ssh/id_ed25519 and id_ed25519.pub
ssh-copy-id alice@server                     # appends the public key to ~/.ssh/authorized_keys there
ssh alice@server
```

- Protect the private key with a passphrase, and use **ssh-agent** so you type it once per session (`ssh-add`).
- On the server, `~/.ssh` should be `700` and `authorized_keys` `600`. With `StrictModes` on (the default), sshd refuses keys if the home directory or these files are writable by others ([sshd_config(5)](https://man7.org/linux/man-pages/man5/sshd_config.5.html)). "Key refused for no reason" is very often this; the server's auth log says so.
- `ssh -v` shows which keys are offered and why authentication fails.

### Client config

`~/.ssh/config` saves typing and makes jump hosts easy:

```text
Host bastion
    HostName bastion.example.com
    User alice
    IdentityFile ~/.ssh/id_ed25519

Host 10.0.*
    User alice
    ProxyJump bastion
```

Now `ssh 10.0.3.7` goes through the bastion automatically (`ProxyJump`, or `ssh -J bastion 10.0.3.7` on the command line, per [ssh(1)](https://man7.org/linux/man-pages/man1/ssh.1.html)).

### Tunnels

| Command | What it does | Example use |
|---|---|---|
| `ssh -L 5432:db.internal:5432 bastion` | **Local forward**: a port on your machine reaches a host and port on the far side | connect your local `psql` to a database only the bastion can reach |
| `ssh -R 8080:localhost:3000 server` | **Remote forward**: a port on the server reaches a port on your machine | show a colleague a dev server running on your laptop |
| `ssh -D 1080 bastion` | **Dynamic forward**: a SOCKS proxy through the server | browse internal web UIs through the bastion |
| `ssh -N -f ...` | no remote command, go to background | keep a tunnel open without a shell |

Tunnels bypass network controls, so many organisations restrict them (`AllowTcpForwarding` in sshd_config) and prefer a proper bastion or identity-aware proxy.

### Hardening the server

In `/etc/ssh/sshd_config` (or a file in `/etc/ssh/sshd_config.d/`):

```text
PasswordAuthentication no        # keys only; stops password guessing
PermitRootLogin no               # the default is prohibit-password (keys only for root)
AllowGroups ssh-users            # only these groups may log in
```

Check the syntax with `sudo sshd -t` before restarting, and keep your current session open while you test a new one in another window. Locking yourself out of a remote server is a rite of passage you can skip. At scale, teams replace long-lived keys with **SSH certificates** signed by a central CA with short lifetimes, or with session managers that don't open port 22 at all.

## Exercises

1. Write a systemd service for a script `/opt/hello/run.sh` that should restart if it crashes, run as user `hello`, and start at boot. Then make it crash in a loop and see what systemd does.

   <details>
   <summary>Solution</summary>

   ```ini
   [Unit]
   Description=Hello
   [Service]
   User=hello
   ExecStart=/opt/hello/run.sh
   Restart=on-failure
   RestartSec=1
   [Install]
   WantedBy=multi-user.target
   ```

   Save as `/etc/systemd/system/hello.service`, then `systemctl daemon-reload` and `systemctl enable --now hello`. If `run.sh` is just `exit 1`, systemd restarts it until it hits the start limit (5 starts in 10 seconds by default), then marks it `failed` with "start request repeated too quickly". `journalctl -u hello` shows each attempt. Raise `RestartSec` or the limits if a slow-starting dependency is the cause, but fix the real problem first.

   </details>

2. You need a job that runs every 15 minutes and must not run twice at the same time if one run is slow. How would you do it with cron, and with a systemd timer?

   <details>
   <summary>Solution</summary>

   cron: `*/15 * * * * flock -n /run/lock/job.lock /usr/local/bin/job.sh`. `flock -n` exits immediately if the lock is held, so overlapping runs are skipped. systemd timer: `OnCalendar=*:0/15` with a matching service; systemd won't start a service that's already running, so overlap is prevented for free, and output goes to the journal.

   </details>

3. After adding a disk to `/etc/fstab`, how do you check you won't break the next boot?

   <details>
   <summary>Solution</summary>

   Use the UUID, not `/dev/sdX`. Add `nofail` if the machine can boot without it. Then run `sudo findmnt --verify` and `sudo mount -a`; if either complains, fix it now. Optionally `systemctl daemon-reload` so systemd regenerates its mount units, then check with `systemctl status data.mount`.

   </details>

4. `/var` is 95% full on an LVM volume and the volume group has 30 GB free. Grow it without downtime.

   <details>
   <summary>Solution</summary>

   `vgs` to confirm the free space, `lvs` to find the LV (say `vg0/var`), then `sudo lvextend -r -L +20G /dev/vg0/var`. `-r` grows the filesystem online (ext4 and XFS both grow while mounted). Check with `df -h /var`. Then find out what filled it, because growing it only buys time.

   </details>

5. You can reach `bastion` but not `db.internal:5432`, which only the bastion can reach. Connect your local `psql` to it.

   <details>
   <summary>Solution</summary>

   `ssh -N -L 15432:db.internal:5432 bastion` in one terminal, then `psql -h localhost -p 15432 -U app` in another. Using a different local port (15432) avoids clashing with a local PostgreSQL.

   </details>

6. A user's SSH key works on every server except one, where it's refused. What do you check?

   <details>
   <summary>Solution</summary>

   Client side: `ssh -v` to see which key is offered. Server side: the auth log (`journalctl -u ssh` or `-u sshd`, or `/var/log/auth.log` / `/var/log/secure`). Common causes: permissions on the home directory, `~/.ssh` or `authorized_keys` too open (StrictModes), the key in the wrong user's file or with a broken line, `AllowGroups`/`AllowUsers` excluding the user, an unsupported key type, or SELinux labels on a restored home directory (`restorecon -R ~/.ssh`).

   </details>

7. A server rebooted for a kernel update and isn't reachable. You have a serial console. Walk through what you check.

   <details>
   <summary>Solution</summary>

   Look at the console first: is it at a login prompt, in emergency mode, or stuck in the boot loader or a kernel panic? Emergency mode usually means fstab: a disk that's missing or renamed; fix the entry (or add `nofail`) and reboot. A kernel panic or missing root device points at the new kernel or initramfs; boot the previous kernel from the GRUB menu, then rebuild the initramfs. If it booted fine, check the network (`ip addr`, `ip route`, `systemctl status systemd-networkd` or NetworkManager) and sshd (`systemctl status ssh`), and the firewall. Afterwards `journalctl -b -1` shows what happened if the journal is persistent.

   </details>

## Checkpoint: you can now

- write, override, debug and harden systemd services, and read their logs with journalctl
- schedule jobs with cron and systemd timers, and avoid overlapping runs
- explain each stage of the boot and recover a machine that won't boot
- partition, format and mount disks, use fstab safely, and grow LVM volumes online
- explain RAID levels and why RAID isn't a backup
- set up SSH keys, client config, jump hosts and tunnels, and harden sshd

**Next:** practise on the [troubleshooting scenarios](../../interview/troubleshooting-scenarios.md) and the [Linux labs](../../labs/README.md), then go deeper with [Linux internals](../4-staff/linux-internals.md).
