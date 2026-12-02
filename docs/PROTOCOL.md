# How a snapshot is made

Snapshots are made every six months, on 29 March and 29 September, and whenever else the author chooses. Each takes about fifteen minutes over two days.

## Rules

1. The whole Blogger export, never a partial one.
2. Folder name: `archives/EpistemicForge_Archive_YYYY-MM-DD`, using the date the export was made.
3. A published snapshot folder is never edited or deleted. The only permitted change is replacing the pending `.ots` with its completed version.
4. Never open and re-save a snapshot file. Any change, including line endings, breaks its checksum.
5. The complete original Takeout zip is kept offline in at least two places, because it alone contains the withheld files.

## Day 1

1. **Export.** At https://takeout.google.com choose *Deselect all*, tick only *Blogger*, then *Next step › Export once › .zip › Create export*. Download the zip and do not open it.
2. **Build.** From the repository root run `python tools/make_snapshot.py --zip <takeout.zip> --date YYYY-MM-DD`. The script copies every file byte for byte, verifies each copy, withholds the files with private contact details while recording their hashes, writes the manifest, README, derived dataset and `SHA256SUMS.txt`, and adds the snapshot to `ARCHIVE.json` and the README table.
3. **Timestamp.** At https://opentimestamps.org drop `SHA256SUMS.txt` from the new snapshot folder onto *Drop here a file to stamp*. Move the downloaded `SHA256SUMS.txt.ots` into the snapshot folder.
4. **Publish.** In GitHub Desktop, commit everything with the message `Snapshot YYYY-MM-DD` and push.
5. **Witness.** Submit `https://github.com/TrifleNo191/epistemic-forge-archive` at https://archive.softwareheritage.org/save/ (origin type *git*), and save the repository page, the blog home page and each new post at https://web.archive.org/save.
6. **Keep the original.** Store the untouched Takeout zip in two places outside GitHub, for example Google Drive and a USB drive.

## Day 2

1. **Complete the timestamp.** At https://opentimestamps.org drop `SHA256SUMS.txt.ots`, then `SHA256SUMS.txt` when asked. Replace the pending `.ots` in the folder with the completed one it downloads. If it still says pending, try again a few hours later.
2. **Check.** Run `python tools/verify_snapshot.py archives/EpistemicForge_Archive_YYYY-MM-DD --update-index`. It should end with *all checks passed | timestamp complete*, and it marks the snapshot complete in `ARCHIVE.json` and the README.
3. **Publish.** Commit with the message `Complete timestamp YYYY-MM-DD` and push. Submit the repository to Software Heritage again so its copy holds the completed proof.
