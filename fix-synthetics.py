#!/usr/bin/env python3
"""Run the Universal Agent's synthetic tests on an older lab host, such as linux-server-gns3 (Ubuntu 14.04).

When you turn on the agent's capability for synthetic tests, the agent downloads ksynth, which needs a newer C
library (glibc 2.28, Ubuntu 20.04 or later) than Ubuntu 14.04 has (2.19). ksynth stops as soon as it starts, the
agent starts it again and again, and the agent shows as degraded in the portal. Flow, SNMP, traps and syslog keep
working. This script makes ksynth run there:

  1. it downloads Ubuntu 20.04's C and C++ libraries (libc6, libstdc++6, libgcc-s1) from the Ubuntu archive,
     checks them the way apt does (the archive's signature, then each file's SHA256), and unpacks them into
     /opt/ksynth-compat, apart from the host's own libraries, which stay as they are,
  2. points ksynth and the scamper it brings at those libraries' loader (the path inside each program, nothing
     else in the file changes), and puts a short script in front of ksynth that hands it the libraries,
  3. turns off ksynth's browser tests (page load, transaction): they need a Chromium that 14.04 can't run,
  4. adds /etc/cron.d/klab-synthetics, which does the same for a new ksynth version within five minutes.

The agent still runs ksynth itself, as one of its capabilities. On a host with glibc 2.28 or later there's
nothing to fix, and it says so. It's safe to run again.

  sudo python3 fix-synthetics.py            after turning on the synthetics capability in your portal
  sudo python3 fix-synthetics.py --remove   puts ksynth back as it came and takes the rest off again
"""
import gzip
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

ROOT = os.environ.get("KLAB_ROOT", "")      # the tests point this at a scratch folder; on a host it stays empty
COMPAT = "/opt/ksynth-compat"               # the path written into the programs, so never under ROOT
CDIR = ROOT + COMPAT
KSYNTH = ROOT + "/opt/kentik/components/ksynth"
CRON = ROOT + "/etc/cron.d/klab-synthetics"
SELF = CDIR + "/fix-synthetics.py"          # the copy cron runs
KEYRING = "/usr/share/keyrings/ubuntu-archive-keyring.gpg"
GLIBC_NEEDED = (2, 28)

OLD_INTERP = b"/lib64/ld-linux-x86-64.so.2\0"
NEW_INTERP = (COMPAT + "/ld.so").encode() + b"\0"
SLOT = len(OLD_INTERP)                      # the new path must fit where the old one was
assert len(NEW_INTERP) <= SLOT

MIRRORS = ["http://archive.ubuntu.com/ubuntu", "http://mirrors.edge.kernel.org/ubuntu"]
SUITES = ["focal-updates", "focal"]         # Ubuntu 20.04: the newest of each package, else the release's
PACKAGES = ["libc6", "libstdc++6", "libgcc-s1"]
# The Ubuntu archive's signing keys: 14.04's keyring has the 2012 one, and the archive still signs with it too.
ARCHIVE_KEYS = {"790BC7277767219C42C86F933B4FE6ACC0B21F32",    # Ubuntu Archive Automatic Signing Key (2012)
                "F6ECB3762474EDA9D21B7022871920D1991BC93C"}    # Ubuntu Archive Automatic Signing Key (2018)

WRAPPER = """#!/bin/sh
# Added by the training labs' fix-synthetics.py: ksynth needs glibc 2.28 or later and this host has an older one.
# ksynth-agent.real and scamper load their libraries through {compat}/ld.so (Ubuntu 20.04's loader).
# Work out paths before LD_LIBRARY_PATH is set: the host's own programs (dirname, ...) crash with it.
D=${{0%/*}}
export LD_LIBRARY_PATH={compat}/lib/x86_64-linux-gnu:{compat}/usr/lib/x86_64-linux-gnu
export K_AGENT_DISABLE=${{K_AGENT_DISABLE:-browser}}
exec "$D/ksynth-agent.real" "$@"
""".format(compat=COMPAT)
MARK = b"fix-synthetics.py"                 # how a wrapper of ours is recognised

CRONTAB = ("# Added by the training labs' fix-synthetics.py: fix a new ksynth version too. Remove it with\n"
           "#   sudo python3 fix-synthetics.py --remove\n"
           "*/5 * * * * root /usr/bin/python3 " + COMPAT + "/fix-synthetics.py --quiet\n")

VERIFY = not ROOT                           # run the fixed ksynth once to check it (not in the tests)
QUIET = False


class Stop(Exception):
    pass


def slurp(path, mode="r"):
    with open(path, mode) as f:
        return f.read()


def say(msg=""):
    if not QUIET:
        print(msg)


def note(msg):
    """Something changed: always say it, even with --quiet (cron mails it, if the host sends mail)."""
    print(msg)


# ---- the host's C library

def glibc():
    forced = os.environ.get("KLAB_GLIBC")                       # the tests set it
    text = forced or (os.confstr("CS_GNU_LIBC_VERSION") if hasattr(os, "confstr") else "") or ""
    m = re.search(r"(\d+)\.(\d+)", text)
    return (int(m.group(1)), int(m.group(2))) if m else None


# ---- the Ubuntu archive

def fetch(path):
    """One file from the first mirror that has it."""
    errors = []
    for base in MIRRORS:
        url = base + "/" + path
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                return r.read()
        except Exception as e:                                  # try the next mirror
            errors.append("%s: %s" % (url, e))
    raise Stop("couldn't download %s from the Ubuntu archive:\n  %s\nCheck this host's internet access, "
               "then run this again." % (path.rsplit("/", 1)[-1], "\n  ".join(errors)))


def signed_text(inrelease):
    """The signed part of a clearsigned InRelease file."""
    text = inrelease.decode("utf-8", "replace")
    head, sep, rest = text.partition("-----BEGIN PGP SIGNED MESSAGE-----\n")
    armour, blank, rest = rest.partition("\n\n")              # the Hash: lines, then a blank line
    body, end, _ = rest.partition("\n-----BEGIN PGP SIGNATURE-----")
    if head or not sep or not blank or not end:
        raise Stop("the Ubuntu archive's release file isn't signed the way it should be. Run this again later.")
    return body


def check_signature(path):
    """True when gpgv finds a good signature by one of the archive's keys, and no bad one."""
    p = subprocess.Popen(["gpgv", "--status-fd", "1", "--keyring", KEYRING, path],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True)
    status, _ = p.communicate()
    return signature_ok(status)


def signature_ok(status):
    # gpgv exits 2 on 14.04 because the archive signs with two keys and the host knows only the older one, so
    # read what it found rather than how it exited. The missing key shows as ERRSIG with code 9 (no public key):
    # that one is fine, as long as the other signature is valid. Any other trouble is not.
    if re.search(r"^\[GNUPG:\] (BADSIG|EXPKEYSIG|REVKEYSIG)", status, re.M):
        return False
    if any(m.group(1) != "9" for m in re.finditer(r"^\[GNUPG:\] ERRSIG .* (\d+)$", status, re.M)):
        return False
    return any(m.group(1) in ARCHIVE_KEYS for m in re.finditer(r"^\[GNUPG:\] VALIDSIG (\w+)", status, re.M))


def release_sums(text):
    """{path: (sha256, size)} from the SHA256 section of a release file."""
    sums, inside = {}, False
    for line in text.splitlines():
        if not line.startswith(" "):
            inside = line.strip() == "SHA256:"
            continue
        if inside:
            parts = line.split()
            if len(parts) == 3:
                sums[parts[2]] = (parts[0], int(parts[1]))
    return sums


def packages(text, wanted):
    """{name: (filename, sha256)} for the wanted amd64 packages in a Packages index (the newest, if several)."""
    found = {}
    for stanza in text.split("\n\n"):
        fields = dict(re.findall(r"^([\w-]+): (.*)$", stanza, re.M))
        name = fields.get("Package")
        if name in wanted and fields.get("Architecture") == "amd64" and "Filename" in fields and "SHA256" in fields:
            if name not in found or newer(fields.get("Version", ""), found[name][2]):
                found[name] = (fields["Filename"], fields["SHA256"], fields.get("Version", ""))
    return dict((k, v[:2]) for k, v in found.items())


def newer(a, b):
    def key(v):
        return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", v)]
    try:
        return key(a) > key(b)
    except TypeError:
        return a > b


def download_libs():
    """Ubuntu 20.04's libc6, libstdc++6 and libgcc-s1, checked, unpacked into /opt/ksynth-compat."""
    if not os.path.exists(KEYRING):
        raise Stop("this host has no Ubuntu archive keyring (%s), so the download can't be checked." % KEYRING)
    tmp = tempfile.mkdtemp(prefix="klab-synth-")
    try:
        debs = {}
        for suite in SUITES:
            missing = [p for p in PACKAGES if p not in debs]
            if not missing:
                break
            ir = os.path.join(tmp, suite + "-InRelease")
            with open(ir, "wb") as f:
                f.write(fetch("dists/%s/InRelease" % suite))
            if not check_signature(ir):
                raise Stop("the Ubuntu archive's signature on %s didn't check out, so nothing was installed. "
                           "Run this again later." % suite)
            sums = release_sums(signed_text(slurp(ir, "rb")))
            index = "main/binary-amd64/Packages.gz"
            if index not in sums:
                raise Stop("the Ubuntu archive's %s release file doesn't list %s." % (suite, index))
            data = fetch("dists/%s/%s" % (suite, index))
            if hashlib.sha256(data).hexdigest() != sums[index][0]:
                raise Stop("the package list for %s didn't match its checksum. Run this again later." % suite)
            for name, entry in packages(gzip.decompress(data).decode("utf-8", "replace"), missing).items():
                debs[name] = entry
        missing = [p for p in PACKAGES if p not in debs]
        if missing:
            raise Stop("the Ubuntu archive has no %s for Ubuntu 20.04." % ", ".join(missing))
        os.makedirs(CDIR, exist_ok=True)
        for name in PACKAGES:
            filename, sha = debs[name]
            data = fetch(filename)
            if hashlib.sha256(data).hexdigest() != sha:
                raise Stop("%s didn't match its checksum, so it wasn't installed. Run this again later." % name)
            deb = os.path.join(tmp, filename.rsplit("/", 1)[-1])
            with open(deb, "wb") as f:
                f.write(data)
            subprocess.check_call(["dpkg-deb", "-x", deb, CDIR])
            say("  %s" % filename.rsplit("/", 1)[-1])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def loader():
    """/opt/ksynth-compat/ld.so, the 20.04 loader, by a short name that fits in the programs."""
    found = sorted(n for n in os.listdir(CDIR + "/lib/x86_64-linux-gnu") if re.match(r"ld-2\.\d+\.so$", n))
    if not found:
        raise Stop("Ubuntu 20.04's loader isn't in %s/lib/x86_64-linux-gnu. Remove %s and run this again."
                   % (COMPAT, COMPAT))
    link = CDIR + "/ld.so"
    target = COMPAT + "/lib/x86_64-linux-gnu/" + found[-1]
    if os.path.islink(link) and os.readlink(link) == target:
        return
    if os.path.lexists(link):
        os.remove(link)
    os.symlink(target, link)


def libs_ready():
    return os.path.exists(CDIR + "/lib/x86_64-linux-gnu/libc.so.6") and \
        os.path.exists(CDIR + "/usr/lib/x86_64-linux-gnu/libstdc++.so.6")


# ---- ksynth's programs

def is_elf(path):
    with open(path, "rb") as f:
        return f.read(4) == b"\x7fELF"


def interp(path):
    """'old', 'new' or None: which loader the program asks for, from the path in its first 4 KB."""
    with open(path, "rb") as f:
        head = f.read(4096)
    if NEW_INTERP in head:
        return "new"
    if OLD_INTERP in head:
        return "old"
    return None


def swap_interp(path, old, new):
    """Write new over old, in place, padded to the same length: nothing else in the file moves.
    (patchelf moves the file's sections, and ksynth, a Node program with its code attached, then crashes.)"""
    with open(path, "rb") as f:
        head = f.read(4096)
    at = head.find(old)
    if at < 0:
        return False
    # Change a copy, then rename it over the program: a program that's running can't be written to.
    tmp = path + ".klab-new"
    shutil.copy2(path, tmp)
    with open(tmp, "r+b") as f:
        f.seek(at)
        f.write(new.ljust(SLOT, b"\0"))
    os.replace(tmp, path)
    return True


def ours(path):
    try:
        with open(path, "rb") as f:
            return MARK in f.read(4096)
    except OSError:
        return False


def versions():
    if not os.path.isdir(KSYNTH):
        return []
    return sorted(os.path.join(KSYNTH, d) for d in os.listdir(KSYNTH)
                  if d.startswith("v") and os.path.isdir(os.path.join(KSYNTH, d, "bin")))


def fix_version(vdir):
    """Fix one ksynth version. Returns what it changed, [] if it was fixed already."""
    changed = []
    agent = os.path.join(vdir, "bin", "ksynth-agent")
    real = agent + ".real"
    if os.path.exists(agent) and not ours(agent):
        if not is_elf(agent):
            raise Stop("%s isn't the program this script knows. Nothing changed there." % agent)
        os.replace(agent, real)                     # the agent's own copy (again, if it was downloaded again)
        changed.append("moved ksynth-agent to ksynth-agent.real")
    if not os.path.exists(real):
        raise Stop("%s is missing. Turn the synthetics capability off and on again in your portal, "
                   "then run this again." % real)
    for prog in (real, os.path.join(vdir, "dependencies", "bin", "scamper")):
        if not os.path.exists(prog):
            continue
        state = interp(prog)
        if state == "old":
            swap_interp(prog, OLD_INTERP, NEW_INTERP)
            changed.append("pointed %s at %s/ld.so" % (os.path.basename(prog), COMPAT))
        elif state is None:
            raise Stop("%s doesn't name the loader this script expects. Nothing changed there." % prog)
    current = slurp(agent, "rb") if os.path.exists(agent) else None
    if current != WRAPPER.encode():
        with open(agent, "w") as f:
            f.write(WRAPPER)
        os.chmod(agent, 0o755)
        changed.append("put the script in front of ksynth-agent")
    if VERIFY and changed:
        p = subprocess.Popen([agent, "--version"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             universal_newlines=True, cwd="/")
        try:
            out, _ = p.communicate(timeout=120)
        except subprocess.TimeoutExpired:
            p.kill()
            out = "(no answer in two minutes)"
        if p.returncode != 0:
            raise Stop("ksynth still doesn't start: %s" % out.strip()[-300:])
        say("  ksynth %s starts" % out.strip())
    return changed


def unfix_version(vdir):
    changed = []
    agent = os.path.join(vdir, "bin", "ksynth-agent")
    real = agent + ".real"
    for prog in (real if os.path.exists(real) else agent, os.path.join(vdir, "dependencies", "bin", "scamper")):
        if os.path.exists(prog) and interp(prog) == "new":
            swap_interp(prog, NEW_INTERP, OLD_INTERP)
            changed.append("put back %s's own loader" % os.path.basename(prog))
    if os.path.exists(real):
        os.replace(real, agent)
        changed.append("put back ksynth-agent")
    return changed


# ---- the commands

def fix():
    have = glibc()
    if have and have >= GLIBC_NEEDED:
        say("This host has glibc %d.%d, new enough for the agent's synthetic tests: nothing to fix." % have)
        return 0
    if not os.path.isdir(ROOT + "/opt/kentik"):
        if QUIET:                                       # cron, after install-agent.sh --remove: nothing to say
            return 0
        raise Stop("the Universal Agent isn't on this host. Install it first: sudo bash install-agent.sh")
    found = versions()
    if not found:
        say("The agent hasn't downloaded ksynth yet. In your portal, turn on your agent's capability for "
            "synthetic tests, wait a minute, then run this again.")
        return 0 if QUIET else 1

    if not libs_ready():
        say("Downloading Ubuntu 20.04's C libraries for ksynth, into %s:" % COMPAT)
        download_libs()
        note("Unpacked Ubuntu 20.04's C libraries into %s." % COMPAT)
    loader()

    for vdir in found:
        changed = fix_version(vdir)
        for c in changed:
            note("ksynth %s: %s" % (os.path.basename(vdir), c))
        if not changed:
            say("ksynth %s is fixed already." % os.path.basename(vdir))

    me = os.path.abspath(__file__)
    if not os.path.exists(SELF) or slurp(SELF, "rb") != slurp(me, "rb"):
        shutil.copyfile(me, SELF)
    if not os.path.exists(CRON) or slurp(CRON) != CRONTAB:
        os.makedirs(os.path.dirname(CRON), exist_ok=True)
        with open(CRON, "w") as f:
            f.write(CRONTAB)
        note("Added /etc/cron.d/klab-synthetics: it fixes a new ksynth version within five minutes.")

    say("")
    say("Done. The agent starts ksynth again by itself within a minute.")
    say("Next, in your portal: your agent should show the synthetics capability as running. Your host also shows up")
    say("as a private agent for synthetic tests: authorize it there if it asks. Browser tests (page load,")
    say("transaction) won't run on this host; every other test type does.")
    return 0


def remove():
    changed = []
    for vdir in versions():
        changed += ["ksynth %s: %s" % (os.path.basename(vdir), c) for c in unfix_version(vdir)]
    if os.path.exists(CRON):
        os.remove(CRON)
        changed.append("removed /etc/cron.d/klab-synthetics")
    if os.path.isdir(CDIR):
        shutil.rmtree(CDIR)
        changed.append("removed " + COMPAT)
    if not changed:
        say("Nothing of fix-synthetics.py on this host: nothing to remove.")
        return 0
    for c in changed:
        say((c if c.startswith("ksynth") else c[0].upper() + c[1:]) + ".")
    say("")
    say("ksynth is as the agent downloaded it, so it won't run on this host. Turn its capability off in your portal.")
    return 0


def main(argv):
    global QUIET
    args = list(argv)
    if "--help" in args or "-h" in args:
        print(__doc__.strip())
        return 0
    QUIET = "--quiet" in args
    unknown = [a for a in args if a not in ("--quiet", "--remove")]
    if unknown:
        print("fix-synthetics: no such option: %s (see: python3 fix-synthetics.py --help)" % unknown[0],
              file=sys.stderr)
        return 1
    if not ROOT and os.geteuid() != 0:
        print("fix-synthetics: run it as root: sudo python3 fix-synthetics.py" +
              (" --remove" if "--remove" in args else ""), file=sys.stderr)
        return 1
    try:
        return remove() if "--remove" in args else fix()
    except Stop as e:
        print("fix-synthetics: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
