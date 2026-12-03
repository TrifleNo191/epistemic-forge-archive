# Epistemic Forge — Archive

The complete, dated record of [Epistemic Forge](https://epistemicforge.blogspot.com), the philosophical corpus written by **Andraž Đurič** (Slovenia) from November 2025 onward. Each snapshot is a full export of the blog as Google delivered it, with checksums and an OpenTimestamps proof anchored in the Bitcoin blockchain.

The archive keeps everything the export contains: posts, comments, images, the blog's theme, superseded positions and retracted claims. Its purpose is to let a future reader establish what was written, by whom, and no later than when.

## Snapshots

<!-- SNAPSHOTS:START -->
| Snapshot | Published posts | Words | Last post | Timestamp |
|---|---:|---:|---|---|
| [2026-12-02](archives/EpistemicForge_Archive_2026-12-02) | 157 | 605,473 | 2026-12-02 | complete |
<!-- SNAPSHOTS:END -->

The same list, with hashes, is in [`ARCHIVE.json`](ARCHIVE.json).

## Layout

```
README.md            this file
AUTHOR.md            the author's statement
ARCHIVE.json         machine-readable index of every snapshot
CITATION.cff         citation metadata
LICENSE.md           CC BY 4.0 for the texts, MIT for the code
docs/VERIFY.md       how to check a snapshot, on any system
docs/RECOVER.md      how to read or rebuild the corpus from a snapshot
docs/PROTOCOL.md     how each snapshot is made
tools/               the scripts that build and verify snapshots
archives/
  EpistemicForge_Archive_YYYY-MM-DD/
    export/Takeout/Blogger/...   the Google Takeout export, every file byte for byte
      Blogs/Epistemic Forge/feed.atom        all posts and pages
      Comments/Epistemic Forge/feed.atom     all comments
      Blogs/Epistemic Forge/theme-layouts.xml  the blog's theme
      Albums/...                              images uploaded to the blog
    SNAPSHOT.json            manifest: source hashes, counts, withheld files
    README.txt               plain-text description
    AUTHOR.md                the statement as it stood that day
    derived/posts.jsonl      every published post: metadata, HTML, text
    derived/index.csv        one row per published post
    SHA256SUMS.txt           SHA-256 of every file above
    SHA256SUMS.txt.ots       OpenTimestamps proof
```

Two export files, the Blogger profile and the blog settings, contain the author's private email address. They are kept offline with the complete original zip. Their SHA-256, and the zip's, are recorded in each `SNAPSHOT.json` and covered by the timestamp, so the full export can be proven later.

## Rules

1. Every snapshot is the **whole** blog export, never a partial one.
2. A snapshot folder is **never edited or deleted** after it is published. The only permitted change is replacing the pending `.ots` proof with its completed version, which proves the same thing.
3. The oldest snapshot that contains a post is that post's earliest proof of existence.
4. Files in `derived/` are generated from the export for convenience. The `.atom` file is the authority.
5. Root files (this README, `ARCHIVE.json`) are living indexes and are updated with each snapshot.

## Verifying

```
cd archives/EpistemicForge_Archive_YYYY-MM-DD
sha256sum -c SHA256SUMS.txt
```

Then check `SHA256SUMS.txt.ots` at [opentimestamps.org](https://opentimestamps.org). Windows commands and details are in [`docs/VERIFY.md`](docs/VERIFY.md). `python tools/verify_snapshot.py <folder>` runs the checks at once.

## What the proofs establish

- **Checksums** show that a file is unchanged since the snapshot was made.
- **The timestamp** shows that the checksummed files existed no later than the Bitcoin block recorded in the proof.
- **Authorship** rests on the blog itself, this repository and the author's GitHub account, [TrifleNo191](https://github.com/TrifleNo191), and on the statement in [`AUTHOR.md`](AUTHOR.md), which is part of every timestamped snapshot.

None of these establishes that the content is correct. That is left to the reader.

## Citing

See [`CITATION.cff`](CITATION.cff). Cite a specific snapshot by its folder name and the SHA-256 of its `SHA256SUMS.txt`, listed in `ARCHIVE.json`.

## License

Texts: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Code in `tools/`: MIT. See [`LICENSE.md`](LICENSE.md).

The working copy of the corpus used for day-to-day analysis is a separate repository, [TrifleNo191/epistemic-forge](https://github.com/TrifleNo191/epistemic-forge). This repository changes only by adding snapshots.

— Andraž Đurič, Slovenia
