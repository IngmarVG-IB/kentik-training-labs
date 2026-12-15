"""fix-synthetics.py: the agent's synthetic tests (ksynth) on a host with an older glibc (Ubuntu 14.04).

The script runs on a scratch folder (KLAB_ROOT) with made-up ksynth programs: an ELF header and the loader's
path, as ksynth and scamper have them. The Ubuntu archive and gpgv are stand-ins, so these tests check what it
writes and what it checks, without the network or a real agent."""
import gzip
import hashlib
import io
import os
import shutil
import sys
import tempfile
import time
import types
import unittest

LABS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(LABS, "fix-synthetics.py")

# What gpgv says on Ubuntu 14.04 about focal-updates' InRelease (Dec 15, 2026): good by the 2012 key, and the
# 2018 key isn't in the host's keyring.
GOOD = ("[GNUPG:] SIG_ID aiamnvUMmN61I4MV/DNG6Oio+WE 2026-12-15 1797306926\n"
        "[GNUPG:] GOODSIG 3B4FE6ACC0B21F32 Ubuntu Archive Automatic Signing Key (2012) <ftpmaster@ubuntu.com>\n"
        "[GNUPG:] VALIDSIG 790BC7277767219C42C86F933B4FE6ACC0B21F32 2026-12-15 1797306926 0 4 0 1 10 01 "
        "790BC7277767219C42C86F933B4FE6ACC0B21F32\n"
        "[GNUPG:] ERRSIG 871920D1991BC93C 1 10 01 1797306926 9\n"
        "[GNUPG:] NO_PUBKEY 871920D1991BC93C\n")
BAD = "[GNUPG:] BADSIG 3B4FE6ACC0B21F32 Ubuntu Archive Automatic Signing Key (2012)\n"
STRANGER = "[GNUPG:] VALIDSIG 0123456789ABCDEF0123456789ABCDEF01234567 2026-12-15 1\n"


def load(root):
    os.environ["KLAB_ROOT"] = root
    try:
        mod = types.ModuleType("fix_synthetics")
        mod.__file__ = SCRIPT
        with open(SCRIPT) as f:
            exec(compile(f.read(), SCRIPT, "exec"), mod.__dict__)
        return mod
    finally:
        del os.environ["KLAB_ROOT"]


def program(path, interp=b"/lib64/ld-linux-x86-64.so.2\0"):
    """A made-up ELF program: header, the loader's path where .interp would be, then the rest."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    body = b"\x7fELF\x02\x01\x01" + b"\0" * 57 + b"\x01" * 100 + interp + b"payload " * 2000
    with open(path, "wb") as f:
        f.write(body)
    os.chmod(path, 0o755)
    return body


def deb_entry(name, version, data):
    return ("Package: %s\nArchitecture: amd64\nVersion: %s\nFilename: pool/main/x/%s_%s_amd64.deb\n"
            "SHA256: %s\n" % (name, version, name, version, hashlib.sha256(data).hexdigest()))


class Archive:
    """Stands in for the Ubuntu archive: InRelease, Packages.gz and the three packages."""

    def __init__(self, tamper=None):
        self.debs = dict((n, ("deb of " + n).encode()) for n in ("libc6", "libstdc++6", "libgcc-s1"))
        stanzas = [deb_entry("libc6", "2.31-0ubuntu9.17", b"older"),
                   deb_entry("libc6", "2.31-0ubuntu9.18", self.debs["libc6"]),
                   deb_entry("libstdc++6", "10.5.0-1ubuntu1~20.04", self.debs["libstdc++6"]),
                   deb_entry("libgcc-s1", "10.5.0-1ubuntu1~20.04", self.debs["libgcc-s1"]),
                   "Package: libc6\nArchitecture: i386\nFilename: pool/i386.deb\nSHA256: 00\n"]
        self.packages = gzip.compress("\n".join(stanzas).encode())
        sha = hashlib.sha256(self.packages).hexdigest()
        if tamper == "index":
            sha = "0" * 64
        self.inrelease = ("-----BEGIN PGP SIGNED MESSAGE-----\nHash: SHA512\n\nOrigin: Ubuntu\nSuite: focal-updates\n"
                          "SHA256:\n %s %d main/binary-amd64/Packages.gz\n %s 10 main/binary-i386/Packages.gz\n"
                          "-----BEGIN PGP SIGNATURE-----\n\nabc\n-----END PGP SIGNATURE-----\n"
                          % (sha, len(self.packages), "1" * 64)).encode()
        if tamper == "deb":
            self.debs["libstdc++6"] = b"something else"
        self.got = []

    def fetch(self, path):
        self.got.append(path)
        if path.endswith("InRelease"):
            return self.inrelease
        if path.endswith("Packages.gz"):
            return self.packages
        for name, data in self.debs.items():
            if "/%s_" % name in path:
                return data
        raise AssertionError("unexpected download: " + path)


class FixSynthTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="klab-synth-")
        self.m = load(self.root)
        self.unpacked = []
        self.m.subprocess = FakeSubprocess(self)
        self.m.KEYRING = os.path.join(self.root, "keyring.gpg")
        open(self.m.KEYRING, "w").close()
        self.status = GOOD
        self.archive = Archive()
        self.m.fetch = self.archive.fetch
        os.environ["KLAB_GLIBC"] = "glibc 2.19"
        self.v = os.path.join(self.root, "opt", "kentik", "components", "ksynth", "v1.0.19")
        self.agent_body = program(os.path.join(self.v, "bin", "ksynth-agent"))
        self.scamper_body = program(os.path.join(self.v, "dependencies", "bin", "scamper"))

    def tearDown(self):
        os.environ.pop("KLAB_GLIBC", None)
        shutil.rmtree(self.root, ignore_errors=True)

    def run_main(self, *args):
        out, saved = io.StringIO(), (sys.stdout, sys.stderr)    # contextlib's redirect_stderr is Python 3.5+
        sys.stdout = sys.stderr = out
        try:
            rc = self.m.main(list(args))
        finally:
            sys.stdout, sys.stderr = saved
        return rc, out.getvalue()

    def path(self, *parts):
        return os.path.join(self.root, *parts)

    def read(self, *parts):
        with open(self.path(*parts), "rb") as f:
            return f.read()

    # ---- what it changes

    def test_fixes_ksynth(self):
        rc, out = self.run_main()
        self.assertEqual(rc, 0, out)
        agent = os.path.join(self.v, "bin", "ksynth-agent")
        with open(agent) as f:
            wrapper = f.read()
        self.assertTrue(wrapper.startswith("#!/bin/sh\n"))
        self.assertIn('exec "$D/ksynth-agent.real" "$@"', wrapper)
        self.assertIn("K_AGENT_DISABLE=${K_AGENT_DISABLE:-browser}", wrapper)
        # The path is worked out before LD_LIBRARY_PATH is set: the host's own programs crash with it.
        self.assertLess(wrapper.index("D=${0%/*}"), wrapper.index("export LD_LIBRARY_PATH"))
        self.assertNotIn("dirname", wrapper.split("export LD_LIBRARY_PATH", 1)[1])
        self.assertTrue(os.access(agent, os.X_OK))
        for prog, before in ((agent + ".real", self.agent_body),
                             (os.path.join(self.v, "dependencies", "bin", "scamper"), self.scamper_body)):
            with open(prog, "rb") as f:
                after = f.read()
            self.assertEqual(len(after), len(before))                 # nothing moved
            self.assertIn(b"/opt/ksynth-compat/ld.so\0\0\0\0", after)
            self.assertNotIn(b"/lib64/ld-linux-x86-64.so.2", after)
            diff = [i for i in range(len(before)) if before[i] != after[i]]
            self.assertLess(diff[-1] - diff[0], 28)                   # only the loader's path changed
        self.assertEqual(os.readlink(self.path("opt", "ksynth-compat", "ld.so")),
                         "/opt/ksynth-compat/lib/x86_64-linux-gnu/ld-2.31.so")
        self.assertIn(b"*/5 * * * * root /usr/bin/python3 /opt/ksynth-compat/fix-synthetics.py --quiet",
                      self.read("etc", "cron.d", "klab-synthetics"))
        with open(SCRIPT, "rb") as f:
            self.assertEqual(self.read("opt", "ksynth-compat", "fix-synthetics.py"), f.read())
        self.assertIn("authorize it there if it asks", out)

    def test_downloads_the_newest_packages_and_checks_them(self):
        self.run_main()
        debs = [p for p in self.archive.got if p.endswith(".deb")]
        self.assertEqual(debs, ["pool/main/x/libc6_2.31-0ubuntu9.18_amd64.deb",
                                "pool/main/x/libstdc++6_10.5.0-1ubuntu1~20.04_amd64.deb",
                                "pool/main/x/libgcc-s1_10.5.0-1ubuntu1~20.04_amd64.deb"])
        self.assertEqual([p for p in self.archive.got if "dists" in p],
                         ["dists/focal-updates/InRelease", "dists/focal-updates/main/binary-amd64/Packages.gz"])
        self.assertEqual(len(self.unpacked), 3)

    def test_again_changes_nothing_and_downloads_nothing(self):
        self.run_main()
        before = dict((p, self.read(*p)) for p in (("opt", "kentik", "components", "ksynth", "v1.0.19", "bin", n)
                                                   for n in ("ksynth-agent", "ksynth-agent.real")))
        got = len(self.archive.got)
        rc, out = self.run_main()
        self.assertEqual(rc, 0, out)
        self.assertIn("fixed already", out)
        self.assertEqual(len(self.archive.got), got)
        for p, data in before.items():
            self.assertEqual(self.read(*p), data)
        rc, out = self.run_main("--quiet")                            # what cron runs: silent when nothing changed
        self.assertEqual((rc, out), (0, ""))

    def test_fixes_a_new_version_the_agent_downloads(self):
        self.run_main()
        v2 = self.path("opt", "kentik", "components", "ksynth", "v1.0.20")
        program(os.path.join(v2, "bin", "ksynth-agent"))
        rc, out = self.run_main("--quiet")
        self.assertEqual(rc, 0, out)
        self.assertIn("v1.0.20: pointed ksynth-agent.real", out)
        self.assertNotIn("v1.0.19", out)
        self.assertTrue(os.path.exists(os.path.join(v2, "bin", "ksynth-agent.real")))

    def test_the_agent_downloading_ksynth_again(self):
        self.run_main()
        program(os.path.join(self.v, "bin", "ksynth-agent"))         # a fresh copy over the wrapper
        rc, out = self.run_main()
        self.assertEqual(rc, 0, out)
        self.assertIn("moved ksynth-agent to ksynth-agent.real", out)
        self.assertIn(b"/opt/ksynth-compat/ld.so", self.read(self.v, "bin", "ksynth-agent.real"))

    def test_remove_puts_everything_back(self):
        self.run_main()
        rc, out = self.run_main("--remove")
        self.assertEqual(rc, 0, out)
        self.assertEqual(self.read(self.v, "bin", "ksynth-agent"), self.agent_body)
        self.assertEqual(self.read(self.v, "dependencies", "bin", "scamper"), self.scamper_body)
        self.assertFalse(os.path.exists(os.path.join(self.v, "bin", "ksynth-agent.real")))
        self.assertFalse(os.path.exists(self.path("opt", "ksynth-compat")))
        self.assertFalse(os.path.exists(self.path("etc", "cron.d", "klab-synthetics")))
        self.assertIn("Turn its capability off", out)
        rc, out = self.run_main("--remove")
        self.assertEqual(rc, 0, out)
        self.assertIn("nothing to remove", out)

    # ---- when there's nothing to do

    def test_a_new_enough_host_needs_no_fix(self):
        os.environ["KLAB_GLIBC"] = "glibc 2.35"
        rc, out = self.run_main()
        self.assertEqual(rc, 0, out)
        self.assertIn("nothing to fix", out)
        self.assertEqual(self.read(self.v, "bin", "ksynth-agent"), self.agent_body)
        self.assertEqual(self.archive.got, [])

    def test_before_the_capability_is_on(self):
        shutil.rmtree(self.path("opt", "kentik", "components", "ksynth"))
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out)
        self.assertIn("turn on your agent's capability for synthetic tests", out)
        self.assertEqual(self.run_main("--quiet"), (0, ""))           # cron, after the capability went off
        self.assertEqual(self.archive.got, [])

    def test_without_the_agent(self):
        shutil.rmtree(self.path("opt", "kentik"))
        rc, out = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("install-agent.sh", out)
        self.assertEqual(self.run_main("--quiet"), (0, ""))           # cron, after install-agent.sh --remove

    # ---- what it refuses

    def test_refuses_a_bad_signature(self):
        for status in (BAD, STRANGER, ""):
            self.status = status
            rc, out = self.run_main()
            self.assertEqual(rc, 1, out)
            self.assertIn("signature", out)
        self.assertEqual([p for p in self.archive.got if p.endswith(".deb")], [])
        self.assertEqual(self.read(self.v, "bin", "ksynth-agent"), self.agent_body)

    def test_refuses_a_package_list_or_package_that_doesnt_match(self):
        for tamper, says in (("index", "package list"), ("deb", "libstdc++6 didn't match")):
            self.archive = Archive(tamper)
            self.m.fetch = self.archive.fetch
            rc, out = self.run_main()
            self.assertEqual(rc, 1, out)
            self.assertIn(says, out)
            self.assertEqual(self.read(self.v, "bin", "ksynth-agent"), self.agent_body)

    def test_leaves_a_program_it_doesnt_know(self):
        with open(os.path.join(self.v, "bin", "ksynth-agent"), "wb") as f:
            f.write(b"#!/bin/sh\necho something else\n")
        rc, out = self.run_main()
        self.assertEqual(rc, 1, out)
        self.assertIn("isn't the program this script knows", out)
        self.assertFalse(os.path.exists(os.path.join(self.v, "bin", "ksynth-agent.real")))

    def test_options(self):
        rc, out = self.run_main("--help")
        self.assertEqual(rc, 0)
        self.assertIn("--remove", out)
        rc, out = self.run_main("--rmove")
        self.assertEqual(rc, 1)
        self.assertIn("no such option: --rmove", out)

    # ---- the pieces

    def test_signature_status(self):
        self.assertTrue(self.m.signature_ok(GOOD))
        self.assertFalse(self.m.signature_ok(GOOD + BAD))
        self.assertFalse(self.m.signature_ok(GOOD + "[GNUPG:] ERRSIG 3B4FE6ACC0B21F32 1 10 01 1797306926 4\n"))
        self.assertFalse(self.m.signature_ok(STRANGER))
        self.assertFalse(self.m.signature_ok(""))

    def test_signed_text_and_sums(self):
        text = self.m.signed_text(self.archive.inrelease)
        self.assertTrue(text.startswith("Origin: Ubuntu"))
        self.assertNotIn("PGP", text)
        sums = self.m.release_sums(text)
        self.assertEqual(sorted(sums), ["main/binary-amd64/Packages.gz", "main/binary-i386/Packages.gz"])
        with self.assertRaises(self.m.Stop):
            self.m.signed_text(b"Origin: Ubuntu\n")

    def test_reads_a_release_file_as_big_as_the_real_one(self):
        # focal-updates' InRelease is about 130 KB: reading it must not take longer for being big.
        body = "Origin: Ubuntu\nSHA256:\n" + "".join(" %064x %d main/f%d\n" % (i, i, i) for i in range(3000))
        signed = ("-----BEGIN PGP SIGNED MESSAGE-----\nHash: SHA512\n\n" + body.rstrip("\n") +
                  "\n-----BEGIN PGP SIGNATURE-----\n\nabc\n-----END PGP SIGNATURE-----\n").encode()
        start = time.time()
        self.assertEqual(len(self.m.release_sums(self.m.signed_text(signed))), 3000)
        self.assertLess(time.time() - start, 2)

    def test_the_new_loader_path_fits(self):
        self.assertLessEqual(len(self.m.NEW_INTERP), len(self.m.OLD_INTERP))

    def test_runs_on_python_34(self):
        with open(SCRIPT) as f:
            src = f.read()
        for newer in ("subprocess.run(", 'f"', "f'", "capture_output", "text=True"):
            self.assertNotIn(newer, src)


class FakeSubprocess:
    """gpgv answers with the test's status lines; dpkg-deb unpacks a made-up loader and libraries."""
    DEVNULL = PIPE = STDOUT = None
    TimeoutExpired = Exception

    def __init__(self, test):
        self.test = test

    def Popen(self, cmd, **kw):
        assert cmd[0] == "gpgv", cmd
        test = self.test

        class P:
            returncode = 2

            def communicate(self, timeout=None):
                return test.status, None
        return P()

    def check_call(self, cmd):
        assert cmd[:2] == ["dpkg-deb", "-x"], cmd
        self.test.unpacked.append(os.path.basename(cmd[2]))
        dest = cmd[3]
        for rel in ("lib/x86_64-linux-gnu/ld-2.31.so", "lib/x86_64-linux-gnu/libc.so.6",
                    "usr/lib/x86_64-linux-gnu/libstdc++.so.6"):
            p = os.path.join(dest, rel)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "w").close()
        return 0


if __name__ == "__main__":
    unittest.main()
