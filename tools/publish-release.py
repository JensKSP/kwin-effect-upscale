#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Upload and verify a draft before making a release visible."""

import argparse
import json
import os
import shlex
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import ci_targets
from nightly_order import ask, nightly_release, reason_to_keep
from release_assets import digest, validate_version


def run(*command: str) -> str:
    """Propagate API failures; an authorization error is not a missing release."""
    return subprocess.check_output(command, text=True).strip()


def verify_download(tag: str, directory: Path) -> None:
    """Verify every uploaded byte, including the manifest and signing bundle."""
    with tempfile.TemporaryDirectory(dir="build", prefix="release-verify-") as temporary:
        run("gh", "release", "download", tag, "--dir", temporary)
        downloaded = {p.name: digest(p) for p in Path(temporary).iterdir()}
        expected = {p.name: digest(p) for p in directory.iterdir()}
        if downloaded != expected:
            missing = sorted(expected.keys() - downloaded.keys())
            unexpected = sorted(downloaded.keys() - expected.keys())
            changed = sorted(
                name
                for name in expected.keys() & downloaded.keys()
                if expected[name] != downloaded[name]
            )
            message = (
                "Uploaded release contents differ from the validated artifacts: "
                f"missing={missing}, unexpected={unexpected}, changed={changed}"
            )
            raise ValueError(message)


def outdated_workflows(repository: str, commit: str) -> list[str]:
    """Name the commit's workflow files that the default branch does not hold alike.

    GitHub refuses to create or update a release of such a commit unless the
    token may change workflows, which a workflow's own token never may. A file
    that only the default branch holds does not count.
    """
    directory = f"repos/{repository}/contents/.github/workflows"
    query = ".[] | [.name, .sha] | @json"
    built = run("gh", "api", f"{directory}?ref={commit}", "--jq", query)
    current = run("gh", "api", directory, "--jq", query)
    differing = set(built.splitlines()) - set(current.splitlines())
    return sorted(json.loads(line)[0] for line in differing)


def refusal(files: list[str], commit: str, *, nightly: bool) -> str:
    """Say why GitHub refuses the release, and what becomes of it."""
    outcome = (
        "Nothing already published has changed; the next nightly builds the new head."
        if nightly
        else "Publish it with a token that may change workflows."
    )
    return (
        f"Not published: {commit} and the default branch differ in {', '.join(files)}, "
        "and GitHub then refuses a release made with a workflow's token. " + outcome
    )


# The two answers GitHub documents for a token that may not change workflows.
# The status 403 alone would not do: exceeding a rate limit has it as well.
REFUSED = ("Resource not accessible by integration", "HTTP 404")


def change(repository: str, commit: str, *command: str, nightly: bool) -> None:
    """Create or edit a release, and explain a refusal over workflow files."""
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as error:
        # GitHub's own words come first. Any other error is theirs alone to
        # explain, whatever has changed on the default branch.
        print(error.stderr, end="", file=sys.stderr, flush=True)
        if any(answer in error.stderr for answer in REFUSED):
            files = outdated_workflows(repository, commit)
            if files:
                raise SystemExit(refusal(files, commit, nightly=nightly)) from error
        raise


def replaceable_nightly(repository: str, commit: str) -> int | None:
    """Find the release this commit may replace, and stop where it may not."""
    release = nightly_release(repository)
    if release is None:
        return None
    identifier, published = release
    reason = reason_to_keep(repository, commit, published)
    if reason:
        raise SystemExit(reason)
    return identifier


def make_room(repository: str, tag: str, commit: str) -> None:
    """Delete the nightly that was compared, and the tag, for the new one."""
    # The tag may also be left from a release somebody deleted. GitHub would
    # publish under it as it is, naming a commit the packages are not from.
    # Asked first, so that nothing but the two deletions can fail halfway.
    query = f"repos/{repository}/git/matching-refs/tags/{tag}"
    tagged = f"refs/tags/{tag}" in ask(query, ".[].ref").splitlines()
    # Last of all, because the deletion is what cannot be taken back. It names
    # the release that was compared, not whichever has the tag by then.
    replaced = replaceable_nightly(repository, commit)
    if replaced is not None:
        run("gh", "api", "--method", "DELETE", f"repos/{repository}/releases/{replaced}")
    if tagged:
        run("gh", "api", "--method", "DELETE", f"repos/{repository}/git/refs/tags/{tag}")


def promote(repository: str, release_id: int, tag: str, commit: str) -> None:
    """Retry the idempotent final update and report a precise recovery command."""
    # Address the release by ID: a successful update with a lost response has
    # already renamed the draft, so retrying by its former tag would fail.
    command = (
        "gh",
        "api",
        "--method",
        "PATCH",
        f"repos/{repository}/releases/{release_id}",
        "-f",
        f"tag_name={tag}",
        "-f",
        f"target_commitish={commit}",
        "-F",
        "draft=false",
    )
    attempts = 3
    for attempt in range(attempts):
        try:
            run(*command)
        except subprocess.CalledProcessError as error:
            if attempt == attempts - 1:
                message = (
                    "Release promotion failed after three attempts. "
                    "If a workflow file changed on the default branch meanwhile, "
                    "only a token that may change workflows can promote it. "
                    "The assets were verified; retry promotion with: " + shlex.join(command)
                )
                raise RuntimeError(message) from error
            time.sleep(2**attempt)
        else:
            return


# The order a person reads them in, which is not the order a file listing
# produces. Debian Trixie on a 64-bit PC is the one build with an acceptance
# machine behind it, so it comes first; everything below it is offered in
# descending order of how likely someone is to want it.
INSTALLATION = (
    ("trixie_amd64.deb", "Debian Trixie", "64-bit PC (amd64)", "sudo apt install ./{name}"),
    ("trixie_arm64.deb", "Debian Trixie", "ARM64", "sudo apt install ./{name}"),
    ("resolute_amd64.deb", "Kubuntu 26.04 LTS", "64-bit PC (amd64)", "sudo apt install ./{name}"),
    ("resolute_arm64.deb", "Kubuntu 26.04 LTS", "ARM64", "sudo apt install ./{name}"),
    (".fc*.x86_64.rpm", "Fedora", "64-bit PC (x86_64)", "sudo dnf install ./{name}"),
    (".fc*.aarch64.rpm", "Fedora", "ARM64 (aarch64)", "sudo dnf install ./{name}"),
    ("!.x86_64.rpm", "openSUSE Tumbleweed", "64-bit PC (x86_64)", "sudo zypper install ./{name}"),
    ("!.aarch64.rpm", "openSUSE Tumbleweed", "ARM64 (aarch64)", "sudo zypper install ./{name}"),
    ("x86_64.pkg.tar.zst", "Arch", "64-bit PC (x86_64)", "sudo pacman -U ./{name}"),
    # Last, and matched on "amd64.pkg" alone: FreeBSD names its package after
    # the manifest, with no distribution stamp and no debug companion.
    ("amd64.pkg", "FreeBSD", "64-bit PC (amd64)", "sudo pkg add ./{name}"),
)


# The stable download names, which are copies of packages already in the table.
# Matched by name rather than by shape: an Arch or FreeBSD alias ends exactly as
# the package it copies does, so a shape cannot tell them apart, and the table
# would offer the same package twice. The README links to these; the release
# notes name the versioned file, which says what it is.
ALIASES = frozenset(
    ci_targets.download_name(entry.identifier, architecture)
    for entry in ci_targets.TARGETS
    for architecture in entry.architectures
)


def wanted(name: str, shape: str) -> bool:
    """Match one installable package, never its debug, source or stable copy."""
    if name in ALIASES:
        return False
    if any(part in name for part in ("-debuginfo-", "-debugsource-", "-debug-", "-dbgsym_")):
        return False
    if name.endswith((".src.rpm", ".src.tar.gz", ".dsc", ".tar.xz", ".buildinfo", ".changes")):
        return False
    # "!" marks openSUSE, whose names carry no distribution stamp at all and
    # would otherwise also match Fedora's.
    if shape.startswith("!"):
        return name.endswith(shape[1:]) and ".fc" not in name
    if "*" in shape:
        head, tail = shape.split("*", 1)
        return head in name and name.endswith(tail)
    return name.endswith(shape)


# The header plus the table's two rules: a guide with nothing under them has
# found no installable package and is not worth writing.
GUIDE_HEADER_LINES = 4


def installation_guide(repository: str, tag: str, names: list[str]) -> str:
    """Write the part of the release notes a person installing this reads.

    A release carries five distributions, two architectures, debug symbols,
    source packages and Debian's build records. That is a long list to face
    when the question is "which one do I download", so the few files that
    answer it are named first and the rest is folded away.
    """
    base = f"https://github.com/{repository}/releases/download/{tag}"
    rows = [
        "## Which file do I need?",
        "",
        "| System | Architecture | Package |",
        "| --- | --- | --- |",
    ]
    listed: set[str] = set()
    # One command per package manager, keyed by the command itself so the four
    # Debian rows contribute one apt line between them, and in the order the
    # table lists them. Keeping only the first command of all would print apt
    # to a reader who came for the Fedora or Arch package.
    install: dict[str, str] = {}
    for shape, system, architecture, command in INSTALLATION:
        found = sorted(name for name in names if wanted(name, shape))
        for name in found:
            listed.add(name)
            rows.append(f"| {system} | {architecture} | [{name}]({base}/{name}) |")
            install.setdefault(command, command.format(name=name))
    if len(rows) == GUIDE_HEADER_LINES:
        return ""
    rows.extend(
        (
            "",
            "Install a downloaded package with your own package manager:",
            "",
            "```bash",
            *install.values(),
            "```",
            "",
        )
    )
    rows.append(
        "Each package depends on the exact KWin it was built against, so it "
        "refuses to install against a different one rather than letting the "
        "compositor load a plugin built for another ABI. After a KWin upgrade, "
        "take the matching build."
    )
    rest = sorted(set(names) - listed)
    if rest:
        rows.extend(
            (
                "",
                "<details>",
                (
                    "<summary>Stable download names, debug symbols, source"
                    " packages, build records, checksums and the software bill"
                    " of materials</summary>"
                ),
                "",
            )
        )
        rows.extend(f"- [{name}]({base}/{name})" for name in rest)
        rows.extend(("", "</details>"))
    return "\n".join(rows)


def main() -> None:
    """Keep published stable releases unchanged and stage nightly replacements."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version", type=validate_version)
    parser.add_argument("channel", choices=("release", "nightly"))
    parser.add_argument("directory", type=Path)
    arguments = parser.parse_args()
    repository = os.environ["GITHUB_REPOSITORY"]
    commit = os.environ["GITHUB_SHA"]
    inventory = run(
        "gh",
        "api",
        f"repos/{repository}/releases",
        "--paginate",
        "--jq",
        ".[] | [.tag_name, .draft] | @json",
    )
    releases = dict(json.loads(line) for line in inventory.splitlines())
    nightly = arguments.channel == "nightly"
    tag = "nightly" if nightly else f"v{arguments.version}"
    draft = f"nightly-staging-{os.environ['GITHUB_RUN_ID']}" if nightly else tag
    if not nightly and tag in releases and not releases[tag]:
        verify_download(tag, arguments.directory)
        return
    if nightly:
        # Also asked below, where it counts. Here it spares the upload and a
        # draft that nobody would publish.
        replaceable_nightly(repository, commit)
    title = f"{'Nightly' if nightly else 'kwin-effect-upscale'} {arguments.version}"
    if draft not in releases:
        command = [
            "gh",
            "release",
            "create",
            draft,
            "--draft",
            "--title",
            title,
            "--target",
            commit,
        ]
        if nightly:
            command.extend(["--prerelease", "--notes", f"Development build from commit {commit}."])
        else:
            command.extend(["--verify-tag", "--generate-notes"])
        change(repository, commit, *command, nightly=nightly)
    run(
        "gh",
        "release",
        "upload",
        draft,
        "--clobber",
        *(str(path) for path in sorted(arguments.directory.iterdir())),
    )
    verify_download(draft, arguments.directory)
    release_id = int(
        run("gh", "release", "view", draft, "--json", "databaseId", "--jq", ".databaseId")
    )
    # Written after the upload, because it links the assets by name, and
    # against the final tag rather than the staging one a nightly is built in.
    guide = installation_guide(
        repository, tag, [path.name for path in arguments.directory.iterdir()]
    )
    if guide:
        body = run("gh", "release", "view", draft, "--json", "body", "--jq", ".body")
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False) as notes:
            notes.write(guide + ("\n\n" + body if body else "\n"))
            written = notes.name
        edit = ("gh", "release", "edit", draft, "--notes-file", written)
        try:
            change(repository, commit, *edit, nightly=nightly)
        finally:
            Path(written).unlink()
    # The old nightly remains downloadable until the replacement's assets have
    # been uploaded and checked. A failure before here leaves it untouched.
    if nightly:
        # The promotion below is refused like the creation above, and a merge
        # during the upload must not cost the nightly that is still published.
        # One in the moment after this check still does: the old release has
        # to go before its tag is free, and GitHub offers no exchange of the
        # two. The promotion's error then says how to publish the draft.
        files = outdated_workflows(repository, commit)
        if files:
            raise SystemExit(refusal(files, commit, nightly=nightly))
        make_room(repository, tag, commit)
    promote(repository, release_id, tag, commit)


if __name__ == "__main__":
    main()
