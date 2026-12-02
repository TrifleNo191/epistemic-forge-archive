#!/usr/bin/env python3
"""Build one dated snapshot of the Epistemic Forge blog from an untouched Google Takeout zip.

Usage (from the repository root):
    python tools/make_snapshot.py --zip takeout-....zip --date 2026-12-02

Writes archives/EpistemicForge_Archive_<date>/ and adds the snapshot to ARCHIVE.json and to
the table in README.md. An existing snapshot folder is never rebuilt or modified.

export/ receives every file of the Takeout zip byte for byte, under its original path,
except files that carry the author's private contact details (WITHHELD). Those are kept
offline by the author; their SHA-256 is recorded in SNAPSHOT.json, together with the
SHA-256 of the complete original zip, so the full export can be proven later.

derived/ is generated from the posts feed for convenience. The export is the authority.

Standard library only. License: MIT.
"""
import argparse, csv, datetime, hashlib, io, json, os, re, sys, zipfile
from html.parser import HTMLParser
import xml.etree.ElementTree as ET

TOOL_VERSION = "1.1.0"
REPO_URL = "https://github.com/TrifleNo191/epistemic-forge-archive"
WORKING_MIRROR = "https://github.com/TrifleNo191/epistemic-forge"
BLOG_URL = "https://epistemicforge.blogspot.com"
AUTHOR, COUNTRY = "Andraž Đurič", "Slovenia"
WITHHELD = {"profile.csv": "Blogger profile; contains the author's private email address",
            "settings.csv": "blog settings; contain the author's private email address"}
ATOM = "{http://www.w3.org/2005/Atom}"
BLG = "{http://schemas.google.com/blogger/2018}"
SUMS_EXCLUDE = re.compile(r"^SHA256SUMS\.txt(\..+)?$")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def write_text(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


class TextExtractor(HTMLParser):
    BLOCK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "blockquote", "section",
             "article", "header", "footer", "pre", "table", "ul", "ol", "figure", "figcaption", "hr", "details", "summary"}
    SKIP = {"style", "script", "svg"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag in self.BLOCK:
            self.out.append("\n")

    def handle_data(self, d):
        if not self.skip:
            self.out.append(d)

    def text(self):
        t = "".join(self.out).replace("\r", "")
        t = re.sub(r"[ \t ]+", " ", t)
        t = re.sub(r" *\n *", "\n", t)
        return re.sub(r"\n{3,}", "\n\n", t).strip()


def html_to_text(s):
    p = TextExtractor()
    p.feed(s or "")
    p.close()
    return p.text()


def t(el, tag):
    x = el.find(tag) if el is not None else None
    return (x.text or "").strip() if x is not None and x.text else ""


def parse_entries(data):
    root = ET.fromstring(data)
    out = []
    for e in root.findall(ATOM + "entry"):
        c = e.find(ATOM + "content")
        out.append({"id": t(e, ATOM + "id"), "type": t(e, BLG + "type"), "status": t(e, BLG + "status"),
                    "title": t(e, ATOM + "title"), "published": t(e, ATOM + "published"),
                    "updated": t(e, ATOM + "updated"), "filename": t(e, BLG + "filename"),
                    "labels": sorted({x.get("term") for x in e.findall(ATOM + "category") if x.get("term")}),
                    "html": (c.text or "") if c is not None else ""})
    return t(root, ATOM + "id"), t(root, ATOM + "title"), out


def safe_member(name):
    if name.startswith(("/", "\\")) or ".." in name.replace("\\", "/").split("/") or ":" in name:
        sys.exit(f"Refusing unsafe path in zip: {name!r}")
    return name


def build(a):
    repo = os.path.abspath(a.repo)
    date = a.date
    datetime.date.fromisoformat(date)
    author_md = os.path.join(repo, "AUTHOR.md")
    if "@@" in open(author_md, encoding="utf-8").read():
        sys.exit("AUTHOR.md still contains a @@placeholder@@.")
    folder = f"EpistemicForge_Archive_{date}"
    out = os.path.join(repo, "archives", folder)
    if os.path.exists(out):
        sys.exit(f"{out} already exists. Snapshots are never rebuilt or edited.")

    zpath = os.path.abspath(a.zip)
    zname, zsha, zbytes = os.path.basename(zpath), sha_file(zpath), os.path.getsize(zpath)
    z = zipfile.ZipFile(zpath)
    members = [m for m in z.infolist() if not m.is_dir()]

    posts_feed = [m.filename for m in members if re.search(r"(^|/)Blogs/[^/]+/feed\.atom$", m.filename)]
    comments_feed = [m.filename for m in members if re.search(r"(^|/)Comments/[^/]+/feed\.atom$", m.filename)]
    if len(posts_feed) != 1:
        sys.exit(f"Expected exactly one Blogs/<blog>/feed.atom, found: {posts_feed}")

    # ---- export/: byte-for-byte copy -------------------------------------------------------
    os.makedirs(os.path.join(out, "export"))
    copied, withheld = [], []
    for m in sorted(members, key=lambda m: m.filename):
        name = safe_member(m.filename)
        data = z.read(m)
        base = name.rsplit("/", 1)[-1]
        if base in WITHHELD:
            withheld.append({"path": name, "sha256": sha(data), "bytes": len(data), "reason": WITHHELD[base]})
            continue
        dest = os.path.join(out, "export", *name.split("/"))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as f:
            f.write(data)
        if sha_file(dest) != sha(data):
            sys.exit(f"Copy mismatch for {name}. Aborted.")
        copied.append(name)

    # ---- parse -------------------------------------------------------------------------------
    blog_id, blog_title, entries = parse_entries(z.read(posts_feed[0]))
    comment_entries = []
    for cf in comments_feed:
        comment_entries += parse_entries(z.read(cf))[2]
    all_entries = entries + comment_entries
    kinds = {}
    for label, group in (("posts_feed", entries), ("comments_feed", comment_entries)):
        for e in group:
            k = f"{label}: {e['type']}/{e['status']}"
            kinds[k] = kinds.get(k, 0) + 1
    comment_ids = {e["id"] for e in all_entries if e["type"] == "COMMENT"}

    published = sorted([e for e in entries if e["type"] in ("POST", "PAGE") and e["status"] == "LIVE"],
                       key=lambda e: (e["published"], e["title"]))
    jl, rows, words_total, img_hosts = io.StringIO(), [], 0, {}
    for e in published:
        text = html_to_text(e["html"])
        words = len(re.findall(r"\S+", text))
        words_total += words
        url = BLOG_URL + e["filename"] if e["filename"].startswith("/") else ""
        for src in re.findall(r"""<img[^>]+src\s*=\s*["']([^"']+)""", e["html"], re.I):
            mm = re.match(r"https?://([^/]+)", src)
            if mm:
                img_hosts[mm.group(1)] = img_hosts.get(mm.group(1), 0) + 1
        jl.write(json.dumps({"id": e["id"], "type": e["type"], "title": e["title"], "url": url,
                             "published": e["published"], "updated": e["updated"], "labels": e["labels"],
                             "words": words, "content_sha256": sha(e["html"].encode("utf-8")),
                             "html": e["html"], "text": text}, ensure_ascii=False, sort_keys=True) + "\n")
        rows.append([e["published"][:10], e["type"], e["title"], url, words, "; ".join(e["labels"])])
    os.makedirs(os.path.join(out, "derived"))
    write_text(os.path.join(out, "derived", "posts.jsonl"), jl.getvalue())
    cs = io.StringIO()
    w = csv.writer(cs, lineterminator="\n")
    w.writerow(["published", "type", "title", "url", "words", "labels"])
    w.writerows(rows)
    write_text(os.path.join(out, "derived", "index.csv"), cs.getvalue())

    live_posts = [e for e in entries if e["type"] == "POST" and e["status"] == "LIVE"]
    dates = sorted(e["published"] for e in live_posts if e["published"])
    counts = {"posts_published": len(live_posts),
              "pages_published": sum(1 for e in entries if e["type"] == "PAGE" and e["status"] == "LIVE"),
              "posts_draft": sum(1 for e in entries if e["type"] == "POST" and e["status"] == "DRAFT"),
              "posts_trashed": sum(1 for e in entries if e["type"] == "POST" and e["status"] == "SOFT_TRASHED"),
              "comments": len(comment_ids),  # unique ids; a comment may appear in both feeds
              "words_published": words_total,
              "first_published": dates[0] if dates else None, "last_published": dates[-1] if dates else None}
    since = (datetime.date.fromisoformat(date) - datetime.timedelta(days=183)).isoformat()
    recent = sorted((e["published"][:10], e["title"]) for e in live_posts if e["published"][:10] >= since)

    shutil_copy(author_md, os.path.join(out, "AUTHOR.md"))
    feed_rel = "export/" + posts_feed[0]

    manifest = {
        "schema": "epistemic-forge-archive/snapshot/1",
        "snapshot_date": date,
        "author": {"name": AUTHOR, "country": COUNTRY},
        "blog": {"url": BLOG_URL, "title": blog_title, "blogger_id": blog_id},
        "repository": REPO_URL,
        "source": {"takeout_zip_name": zname, "takeout_zip_sha256": zsha, "takeout_zip_bytes": zbytes,
                   "files_in_zip": len(members), "files_published": len(copied),
                   "byte_for_byte": True, "posts_feed": feed_rel,
                   "comments_feed": ["export/" + c for c in comments_feed]},
        "withheld": withheld,
        "withheld_note": "These files are kept offline by the author with the complete original zip. "
                         "Their hashes, and the zip's, are part of this timestamped snapshot.",
        "counts": counts,
        "entry_kinds": dict(sorted(kinds.items())),
        "external_image_references": {"total": sum(img_hosts.values()), "by_host": dict(sorted(img_hosts.items()))},
        "derived": {"posts.jsonl": "one JSON object per published post or page: metadata, original HTML, plain text",
                    "index.csv": "one row per published post or page",
                    "note": "Generated from the posts feed by tools/make_snapshot.py; the export is authoritative."},
        "timestamp": {"method": "OpenTimestamps (Bitcoin)", "proof": "SHA256SUMS.txt.ots", "covers": "SHA256SUMS.txt"},
        "license": {"texts": "CC BY 4.0", "code": "MIT"},
        "tool": {"name": "tools/make_snapshot.py", "version": TOOL_VERSION},
    }
    write_text(os.path.join(out, "SNAPSHOT.json"),
               json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n")

    c = counts
    L = [f"EPISTEMIC FORGE ARCHIVE SNAPSHOT {date}", "",
         f"Author: {AUTHOR}, {COUNTRY}", f"Blog: {BLOG_URL}", f"Blogger id: {blog_id}",
         f"Archive repository: {REPO_URL}",
         f"Working mirror: {WORKING_MIRROR} (maintained by the author, GitHub user TrifleNo191)",
         "License: texts CC BY 4.0; code MIT.", "",
         "CONTENTS",
         "  export/              the Google Takeout export of the blog, every file byte for byte",
         "                       under its original path, except the withheld files listed below",
         f"  {feed_rel}",
         "                       all posts and pages (Atom XML)",
         "  SNAPSHOT.json        machine-readable manifest: source hashes, counts, withheld files",
         "  derived/posts.jsonl  every published post and page: metadata, HTML and plain text (generated)",
         "  derived/index.csv    one row per published post and page (generated)",
         "  AUTHOR.md            the author's statement as it stood on this date",
         "  SHA256SUMS.txt       SHA-256 of every file above",
         "  SHA256SUMS.txt.ots   OpenTimestamps proof for SHA256SUMS.txt", "",
         "SOURCE",
         f"  Takeout zip: {zname}", f"  Zip SHA-256: {zsha}",
         f"  Files in zip: {len(members)}; published here: {len(copied)}; withheld: {len(withheld)}", "",
         "WITHHELD (kept offline by the author with the complete zip; hashes recorded here)"] + \
        [f"  {w_['path']}\n      SHA-256 {w_['sha256']}\n      {w_['reason']}" for w_ in withheld] + ["",
         "COUNTS",
         f"  Published posts: {c['posts_published']} (first {(c['first_published'] or '-')[:10]}, last {(c['last_published'] or '-')[:10]})",
         f"  Published pages: {c['pages_published']}",
         f"  Drafts: {c['posts_draft']}", f"  Trashed posts: {c['posts_trashed']}",
         f"  Comments: {c['comments']}", f"  Words in published posts and pages: {c['words_published']}", "",
         f"POSTS PUBLISHED IN THE SIX MONTHS BEFORE {date}"] + [f"  {d}  {ti}" for d, ti in recent] + ["",
         "WHAT THE TIMESTAMP SHOWS",
         "  SHA256SUMS.txt is timestamped with OpenTimestamps. A complete proof shows that every file",
         "  listed in it, and the withheld files and zip whose hashes SNAPSHOT.json records, existed no",
         "  later than the Bitcoin block recorded in the proof. A timestamp does not by itself prove",
         "  authorship.", "",
         "HOW TO VERIFY",
         "  1. sha256sum -c SHA256SUMS.txt",
         "  2. Check SHA256SUMS.txt.ots against SHA256SUMS.txt at https://opentimestamps.org",
         "  Full instructions: docs/VERIFY.md in the repository.", "",
         "Name the relata.", "Build maps the territory can correct.", "",
         f"— {AUTHOR}, {COUNTRY}", ""]
    write_text(os.path.join(out, "README.txt"), "\n".join(L))

    files = []
    for dp, _, fns in os.walk(out):
        for fn in fns:
            rel = os.path.relpath(os.path.join(dp, fn), out).replace(os.sep, "/")
            if not SUMS_EXCLUDE.match(rel):
                if "\n" in rel or "\\" in rel:
                    sys.exit(f"Unsupported character in file name: {rel!r}")
                files.append(rel)
    files.sort()
    write_text(os.path.join(out, "SHA256SUMS.txt"),
               "".join(f"{sha_file(os.path.join(out, r))}  {r}\n" for r in files))
    sums_sha = sha_file(os.path.join(out, "SHA256SUMS.txt"))

    idx_path = os.path.join(repo, "ARCHIVE.json")
    idx = json.load(open(idx_path, encoding="utf-8")) if os.path.exists(idx_path) else {}
    idx.setdefault("schema", "epistemic-forge-archive/index/1")
    idx.setdefault("author", {"name": AUTHOR, "country": COUNTRY})
    idx.setdefault("blog", BLOG_URL)
    idx.setdefault("snapshots", [])
    if any(s["date"] == date for s in idx["snapshots"]):
        sys.exit(f"ARCHIVE.json already lists {date}.")
    idx["snapshots"].append({"date": date, "folder": f"archives/{folder}", "takeout_zip_sha256": zsha,
                             "sha256sums_sha256": sums_sha, "posts_published": c["posts_published"],
                             "words_published": c["words_published"], "last_published": c["last_published"],
                             "timestamp_complete": False})
    idx["snapshots"].sort(key=lambda s: s["date"])
    write_text(idx_path, json.dumps(idx, ensure_ascii=False, indent=2) + "\n")
    update_readme_table(repo, idx)

    print(f"Snapshot written: {out}")
    print(f"  zip {zname}  {zsha}  ({zbytes:,} bytes)")
    print(f"  files: {len(members)} in zip, {len(copied)} copied and verified, {len(withheld)} withheld")
    print(f"  SHA256SUMS.txt {sums_sha}")
    for k, v in counts.items():
        print(f"  {k}: {v}")
    print(f"  entry kinds: {kinds}")
    print(f"  external image references: {sum(img_hosts.values())} {img_hosts}")
    sizes = sorted(((os.path.getsize(os.path.join(out, r)), r) for r in files), reverse=True)[:3]
    print(f"  largest files: {sizes}")


def shutil_copy(src, dst):
    with open(src, "rb") as f, open(dst, "wb") as g:
        g.write(f.read())


def update_readme_table(repo, idx):
    path = os.path.join(repo, "README.md")
    s = open(path, encoding="utf-8").read()
    start, end = "<!-- SNAPSHOTS:START -->", "<!-- SNAPSHOTS:END -->"
    rows = ["| Snapshot | Published posts | Words | Last post | Timestamp |", "|---|---:|---:|---|---|"]
    for sn in idx["snapshots"]:
        rows.append(f"| [{sn['date']}]({sn['folder']}) | {sn['posts_published']} | {sn['words_published']:,} | "
                    f"{(sn['last_published'] or '')[:10]} | {'complete' if sn['timestamp_complete'] else 'pending'} |")
    write_text(path, s[:s.index(start) + len(start)] + "\n" + "\n".join(rows) + "\n" + s[s.index(end):])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--zip", required=True)
    ap.add_argument("--date", required=True)
    ap.add_argument("--repo", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    build(ap.parse_args())
