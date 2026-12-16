#!/usr/bin/env python3
"""Read-only local pre-push check. Manual history and identity review is still required."""
import argparse
import os
import re
import subprocess
import sys

SHA = re.compile(r"[a-f0-9]{40}")
UUID_PATTERN = rb"(?<![0-9a-f])[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}(?![0-9a-f])"
UUID = re.compile(UUID_PATTERN, re.I)
# Public governance references use issue comment anchors, not delivery session IDs.
DECISION = re.compile(rb"https://linear[.]app/ai-reference-library/issue/LLM-[0-9]+(?:/[a-z0-9-]+)?#comment-" + UUID_PATTERN, re.I)
ASSIGNED = re.compile(
    rb"""(?ix)\b(?:attempt|assignment|session|thread|turn|command|invocation|trace|correlation|agent|event|dt)"""
    rb"""(?:[ _-]?id)?["']?\s*[:=]\s*["']?(?:[a-f0-9]{16,}|(?:[a-z]+[-_])[a-z0-9_-]{16,})(?![\w-])"""
)
LOCAL_PATH = re.compile(rb"""(?i)(?:/(?:Users|home)/[^/\s"']+/|[a-z]:[\\/]+Users[\\/]+[^\\/\s"']+[\\/]+)""")
MAX_BYTES = 8 * 1024 * 1024


def git(*args):
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1",
               GIT_TERMINAL_PROMPT="0", GIT_OPTIONAL_LOCKS="0")
    return subprocess.check_output(["git", *args], env=env, stderr=subprocess.PIPE)


def inspect_data(data):
    flags = set()
    if b"\x00" in data:
        flags.add("binary or unsupported encoding")
    try:
        data.decode("utf-8")
    except UnicodeError:
        flags.add("unsupported encoding")
    if UUID.search(DECISION.sub(b"", data)) or ASSIGNED.search(data):
        flags.add("possible operational identifier")
    # The redaction suite uses the literal synthetic home. Review fixtures manually too.
    if LOCAL_PATH.search(data.replace(b"/Users/synthetic/", b"<synthetic-test-root>/")):
        flags.add("possible private path")
    return flags


def check(base, head):
    if not SHA.fullmatch(base) or not SHA.fullmatch(head) or base == head:
        raise ValueError("use distinct full lowercase commit SHAs")
    if git("rev-parse", "--is-shallow-repository").strip() != b"false":
        raise ValueError("complete history required")
    if git("rev-parse", "HEAD").decode().strip() != head or git("status", "--porcelain=v1", "--untracked-files=normal"):
        raise ValueError("expected clean checkout at the specified candidate")
    for sha in (base, head):
        if git("cat-file", "-t", sha).strip() != b"commit":
            raise ValueError("commit required")
    git("merge-base", "--is-ancestor", base, head)
    commits = git("rev-list", "--reverse", "--topo-order", base + ".." + head).decode().splitlines()
    if not commits:
        raise ValueError("no outgoing commits")
    seen = set()
    identities = set()
    flagged = 0

    def report(rev, where, flags):
        nonlocal flagged
        if flags:
            flagged += 1
            # Do not echo paths, commit messages, names, email addresses or matched data.
            print(f"HOLD {rev[:12]} {where}: {', '.join(sorted(flags))}", file=sys.stderr)

    for rev in commits:
        raw = git("cat-file", "commit", rev)
        headers, _, message = raw.partition(b"\n\n")
        report(rev, "message", inspect_data(message))
        for field in (b"author", b"committer"):
            line = next(s for s in headers.splitlines() if s.startswith(field + b" "))
            person = line[len(field) + 1:].rsplit(b" ", 2)[0]
            identities.add(person)
            report(rev, field.decode(), inspect_data(person))
        # Walk each complete tree, including merged work and versions deleted before HEAD.
        for index, entry in enumerate(git("ls-tree", "-r", "-z", rev).split(b"\0"), start=1):
            if not entry:
                continue
            desc, name = entry.split(b"\t", 1)
            _, kind, oid = desc.split()
            report(rev, f"path #{index}", inspect_data(name))
            if oid in seen:
                continue
            seen.add(oid)
            label = f"object {oid[:12].decode('ascii')}"
            if kind != b"blob" or int(git("cat-file", "-s", oid)) > MAX_BYTES:
                report(rev, label, {"uninspected object"})
                continue
            data = git("cat-file", "blob", oid)
            if data.startswith(b"version https://git-lfs.github.com/spec/"):
                report(rev, label, {"uninspected LFS content"})
            report(rev, label, inspect_data(data))

    if git("rev-parse", "HEAD").decode().strip() != head or git("status", "--porcelain=v1", "--untracked-files=normal"):
        raise ValueError("checkout changed during review")
    print(f"Reviewed {len(commits)} commits, {len(seen)} unique objects. "
          f"Manually verify {len(identities)} distinct Git identities.")
    if flagged:
        print("HOLD: inspect findings privately. Do not publish this range.", file=sys.stderr)
        return 1
    print("No matching patterns. Manual review of every outgoing revision, its metadata, "
          "and all proposed public evidence remains mandatory. No push authorized.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, help="verified target tip, full SHA")
    parser.add_argument("--head", required=True, help="candidate HEAD, full SHA")
    args = parser.parse_args()
    try:
        return check(args.base, args.head)
    except (OSError, ValueError, subprocess.CalledProcessError, StopIteration):
        print("HOLD: incomplete check. Verify the clean checkout, full history, "
              "commit pair, ancestry and access to every object privately.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
