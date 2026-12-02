# Verifying a snapshot

A snapshot is checked in two independent steps. Neither depends on trusting the author, GitHub or Google.

Work inside the snapshot folder, for example `archives/EpistemicForge_Archive_2026-12-02/`.

## 1. Nothing has changed: checksums

`SHA256SUMS.txt` lists the SHA-256 of every file in the snapshot except itself and its timestamp proof.

Linux or macOS:

```
sha256sum -c SHA256SUMS.txt          # macOS: shasum -a 256 -c SHA256SUMS.txt
```

Windows PowerShell:

```
Get-Content -Encoding UTF8 SHA256SUMS.txt | ForEach-Object {
  $h, $f = $_ -split '  ', 2
  if ((Get-FileHash -Algorithm SHA256 -LiteralPath $f).Hash.ToLower() -eq $h) { "ok    $f" } else { "FAIL  $f" }
}
```

A file that was opened and re-saved, even with no visible change, will not match. Only the original bytes verify.

## 2. It existed by a date: the timestamp

`SHA256SUMS.txt.ots` is an [OpenTimestamps](https://opentimestamps.org) proof. A complete proof links the SHA-256 of `SHA256SUMS.txt` to a Bitcoin block. Because that file lists the hash of every file in the snapshot, the proof shows that all of them existed no later than the block's time.

- **Website:** open https://opentimestamps.org, drop `SHA256SUMS.txt.ots`, then `SHA256SUMS.txt` when asked.
- **Command line:** with the OpenTimestamps client (`pip install opentimestamps-client`), run `ots verify SHA256SUMS.txt.ots`. See the client's documentation for how it reaches the Bitcoin chain.

On the day a snapshot is made its proof is **pending**. Once Bitcoin confirms it, usually within hours, the proof is upgraded to **complete** and replaces the pending one.

## The withheld files

`SNAPSHOT.json` lists the SHA-256 of the complete original Takeout zip and of the two files kept offline because they contain the author's private email address. Those hashes are inside `SNAPSHOT.json`, which is inside `SHA256SUMS.txt`, which is timestamped. Anyone later given the author's offline copy can confirm it is the exact export by computing its SHA-256.

## All at once

```
python tools/verify_snapshot.py archives/EpistemicForge_Archive_2026-12-02
```

The script checks every hash, reports unlisted files, and checks that the `.ots` proof belongs to `SHA256SUMS.txt` and whether it is complete. It does not contact the Bitcoin network; use step 2 for the full timestamp check.

## What is not proven

A timestamp proves existence by a date, not authorship. Authorship rests on the blog, this repository, the author's GitHub account and `AUTHOR.md`. None of the proofs says anything about whether the texts are true.
