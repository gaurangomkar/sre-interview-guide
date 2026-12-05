# Lab 02: Disk full and inode exhaustion

**Runs on:** docker compose. **Time:** 30-45 minutes. **Practises:** `df` vs `du`, deleted-but-open files, inodes.

The data volume is a 64 MB tmpfs with 2,048 inodes, so it fills in seconds and never touches your real disk.

## The story

An app writes a temp file for every request and appends to a log. At 3am it starts failing with "No space left on device". Someone already deleted the big rotated log file. It didn't help.

## Part 1: start

```bash
./setup.sh
docker compose logs -f app
```

### Symptoms

- `ERROR request N: sh: write error: No space left on device`
- `docker compose exec app df -h /data` says 100% used.
- `docker compose exec app du -sh /data` says a few KB.

### Your task

Find where the space went, free it without deleting the volume, and run `./check.sh`.

<details>
<summary>Hint</summary>

`df` asks the filesystem how many blocks are in use. `du` walks the directory tree and adds up the files it can see. A file that has been deleted but is still open by a process has no name any more, so `du` can't see it, but its blocks are still allocated until the last file descriptor is closed.

Look at the open file descriptors of every process that shares the volume:

```bash
docker compose exec shipper sh -c 'ls -l /proc/[0-9]*/fd 2>/dev/null | grep deleted'
```

On a normal host you'd use `lsof +L1` or `lsof | grep deleted`.

</details>

<details>
<summary>Solution</summary>

The `shipper` container (standing in for a log shipper) opened `/data/app.log.1`, wrote 100 MB to it, and the file was then deleted. The shipper still holds file descriptor 3, so the blocks stay allocated.

```text
l-wx------ 1 root root 64 ... 3 -> /data/app.log.1 (deleted)
```

Two ways to free it:

- Restart the process holding it: `docker compose restart shipper`. This is what `./solution.sh` does.
- If you can't restart it, truncate through the fd: `: > /proc/<pid>/fd/3`. The space comes back and the process keeps running.

The real fix is upstream: log rotation must tell the writer to reopen its file (a `postrotate` signal), or use `copytruncate`, so the old file is actually released.

</details>

## Part 2: start

Once part 1 passes:

```bash
./setup.sh inodes
docker compose logs -f app
```

### Symptoms

- `ERROR request N: sh: can't create /data/uploads/req-N.tmp: No space left on device`
- But `df -h /data` shows almost all of the space free.
- Appends to the existing `app.log` still work.

<details>
<summary>Hint</summary>

Every file needs an inode, whatever its size. Check `df -i`. Then find the directory with the most entries:

```bash
docker compose exec app sh -c 'df -i /data; for d in /data/*/ /data/*/*/; do echo "$(find "$d" | wc -l) $d"; done | sort -n | tail'
```

</details>

<details>
<summary>Solution</summary>

`df -i` shows 100% of inodes used. `/data/cache/sessions` holds about 2,000 empty files written by a session cache that never cleans up. Appending to an existing file needs blocks but no new inode, so the log keeps working while every new file fails.

Fix now: delete the stale files. `find /data/cache -type f -delete` copes with directories too big for `rm *` (which fails with "argument list too long" once there are enough files). That's what `./solution.sh` does.

Fix properly: give the cache an expiry (a cron job with `find -mmin +60 -delete`, or move sessions to something built for it, like Redis), alert on inode usage as well as bytes, and on ext4 pick the inode ratio at `mkfs` time if you know you'll have many small files.

</details>

## Cleanup

```bash
./cleanup.sh
```

## Take it further

- Practise the same thing on a real Linux VM with a loop-mounted ext4 image: `truncate -s 50M disk.img && mkfs.ext4 -N 1000 disk.img && sudo mount -o loop disk.img /mnt`.
- Related scenario: [disk is 100% full but `du` doesn't add up](../../interview/troubleshooting-scenarios.md#3-disk-is-100-full-but-du-doesnt-add-up).
