"""E6: `take_snapshot`'s method ladder.

The four methods, in the order `take_snapshot` tries them, with the reference for each call:

- `apfs-dir-clone`: `clonefile(2)` on the directory. man 2 clonefile (macOS); APFS.
- `reflink`: per-file `FICLONE` ioctl. Linux `include/uapi/linux/fs.h` (the encoding of
  0x40049409), `Documentation/filesystems/reflink.rst`; btrfs and XFS with reflink.
- `apfs-clone`: per-file `clonefile(2)`. man 2 clonefile.
- `copy`: `shutil.copy2`, i.e. `copy_file_range(2)` then metadata; any filesystem.

Each unavailable call is simulated by patching the module's own wrapper, which is where the syscall's
result is read. The real calls are exercised where the host supports them (macOS: `apfs-dir-clone` and
`apfs-clone`; Linux with a reflink-capable filesystem: `reflink`).
"""
import errno
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from toolkit.sandbox import snapshot
from toolkit.sandbox.snapshot import restore_snapshot, take_snapshot

MTIME = (1_000_000_000 * 10**9, 2_000_000_000 * 10**9)  # ns: 2001 and 2033, far from "now"


def make_tree(root: Path) -> Path:
    """A tree with nesting, a symlink, an empty directory, permissions and an old mtime."""
    (root / "sub" / "deeper").mkdir(parents=True)
    (root / "empty").mkdir()
    (root / "a.txt").write_text("a")
    (root / "sub" / "b.txt").write_text("b")
    (root / "sub" / "deeper" / "c.md").write_text("c")
    (root / "script.sh").write_text("#!/bin/sh\necho hi\n")
    os.chmod(root / "script.sh", 0o750)
    os.chmod(root / "a.txt", 0o640)
    os.symlink("a.txt", root / "link-to-a")
    os.symlink("../a.txt", root / "sub" / "up-link")
    os.utime(root / "a.txt", ns=MTIME)
    os.utime(root / "sub", ns=MTIME)
    return root


def reflink_double(*results):
    """A stand-in for `_reflink_file` that creates the destination when it reports success, as FICLONE does.

    `results` are the answers in order; the last repeats. A successful call writes the source's bytes, so the
    completeness checks see a real file rather than a claimed one.
    """
def reflink_double(*results):
    """A stand-in for `_reflink_file` that creates the destination when it reports success, as FICLONE does.

    `results` are the answers in order; the last repeats. A successful call writes the source's bytes at the
    source's mode, as `_reflink_file` does (`O_CREAT|O_EXCL` with `st.st_mode`), so the completeness checks
    see a real file rather than a claimed one.
    """
    answers = list(results)
    def link(src, dst, st=None):
        ok = answers.pop(0) if len(answers) > 1 else answers[0]
        if ok:
            st = st or os.stat(src)
            fd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_EXCL, stat.S_IMODE(st.st_mode))
            with os.fdopen(fd, "wb") as out, open(src, "rb") as fin:
                out.write(fin.read())
            os.utime(dst, ns=(st.st_atime_ns, st.st_mtime_ns))  # what a clone gives for free
        return ok
    return link


class EveryMethod(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.source = make_tree(self.base / "work")

    def tearDown(self):
        self.tmp.cleanup()

    def snap(self, name="snap", **patches):
        """Take a snapshot with the named module functions replaced.

        Pass the values rather than pre-made `Mock` objects: `with` unbinds a `Mock` once the patch ends,
        and a `return_value` read afterwards is then a different `Mock`.
        """
        destination = self.base / name
        if not patches:
            return take_snapshot(self.source, destination)
        with mock.patch.multiple(snapshot, **{name: (mock.Mock(return_value=value) if not callable(value)
                                                   else value) for name, value in patches.items()}):
            return take_snapshot(self.source, destination)

    def assert_complete(self, snap):
        """Every file, byte for byte, plus the symlinks, the empty directory and the metadata."""
        path = Path(snap["path"])
        for src in self.source.rglob("*"):
            dst = path / src.relative_to(self.source)
            self.assertTrue(dst.exists() or dst.is_symlink(), f"missing {src.relative_to(self.source)}")
            if src.is_symlink():
                self.assertTrue(dst.is_symlink(), f"{dst} is not a symlink")
                self.assertEqual(os.readlink(dst), os.readlink(src))
            elif src.is_file():
                self.assertEqual(dst.read_bytes(), src.read_bytes(), f"content differs: {dst}")
                self.assertEqual(stat.S_IMODE(dst.stat().st_mode), stat.S_IMODE(src.stat().st_mode), f"mode: {dst}")
                self.assertEqual(dst.stat().st_mtime_ns, src.stat().st_mtime_ns, f"mtime: {dst}")
        self.assertTrue((path / "empty").is_dir())
        self.assertEqual((path / "empty").stat().st_mode & 0o400, 0o400)

    def test_apfs_dir_clone_is_tried_first(self):
        snap = self.snap()
        self.assert_complete(snap)
        if sys.platform == "darwin":
            # clonefile(2) exists: the directory call wins outright.
            self.assertEqual((snap["method"], snap["methods"]), ("apfs-dir-clone", ["apfs-dir-clone"]))
        else:
            # No clonefile off macOS, so neither APFS rung exists (the directory call reports ENOSYS and
            # per-file clonefile does too): a Linux host builds the tree with reflink if its filesystem has
            # it, else with copy. Asserted against the filesystem, not assumed.
            self.assertNotIn(snap["method"], {"apfs-dir-clone", "apfs-clone"})
            self.assertIn(snap["methods"][0], {"reflink", "copy"})
            if snap["methods"][0] == "reflink":
                self.assertEqual(snap["method"], "reflink")

    def test_reflink_is_used_when_the_directory_clone_is_unavailable(self):
        # The FICLONE result is supplied directly: on this host the ioctl would answer ENOTTY, and patching
        # `os` to fake Linux would also fake `utime`, hiding exactly the metadata bugs these tests check.
        snap = self.snap(_clone_dir=False, _reflink_file=reflink_double(True))
        self.assertEqual((snap["method"], snap["methods"]), ("reflink", ["reflink"]))
        self.assert_complete(snap)

    def test_a_tree_split_between_methods_reports_both(self):
        # One file reflinks, the rest fall through (a filesystem boundary inside the tree, say). On macOS
        # the next rung, per-file clonefile, takes them; elsewhere they are copied. Either way both methods
        # are listed and the last one that wrote a file is the reported method.
        snap = self.snap(_clone_dir=False, _reflink_file=reflink_double(True, False, False, False))
        second = "apfs-clone" if sys.platform == "darwin" else "copy"
        self.assertEqual(snap["methods"], ["reflink", second])
        self.assertEqual(snap["method"], second)
        self.assert_complete(snap)

    def test_per_file_clone_is_used_when_dir_clone_and_reflink_fail(self):
        # On macOS only the directory clone needs forcing (FICLONE does not exist there). On Linux the real
        # reflink is stubbed off with the APFS rungs, since the filesystem may or may not have reflink.
        patches = {"_clone_dir": False} if sys.platform == "darwin" else {
            "_clone_dir": False, "_reflink_file": False, "_clone_file": False}
        snap = self.snap(**patches)
        expected = ("apfs-clone", ["apfs-clone"]) if sys.platform == "darwin" else ("copy", ["copy"])
        self.assertEqual((snap["method"], snap["methods"]), expected)
        self.assert_complete(snap)

    def test_copy_is_used_when_every_link_method_fails(self):
        snap = self.snap(_clone_dir=False, _clone_file=False)
        self.assertEqual((snap["method"], snap["methods"]), ("copy", ["copy"]))
        self.assert_complete(snap)

    def test_a_destination_on_another_volume_falls_back(self):
        # Same HFS/APFS volume or not, a clonefile across volumes fails with EXDEV; make that the only
        # failure and check the fallback still produces a complete snapshot.
        def exdev(src, dst):
            return False, 18  # errno.EXDEV
        with mock.patch.object(snapshot, "_clonefile", side_effect=exdev):
            snap = take_snapshot(self.source, self.base / "other-volume-snap")
        self.assertEqual(snap["method"], "copy")
        self.assert_complete(snap)

    def test_an_existing_destination_is_a_caller_error_not_a_fallback(self):
        (self.base / "taken").mkdir()
        with self.assertRaises(FileExistsError):
            take_snapshot(self.source, self.base / "taken")

    def test_a_destination_inside_the_source_is_refused(self):
        with self.assertRaises(ValueError):
            take_snapshot(self.source, self.source / "inside")


class Restore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.source = make_tree(self.base / "work")

    def tearDown(self):
        self.tmp.cleanup()

    def restore_check(self, snap):
        self.assertEqual((self.source / "a.txt").read_text(), "a")
        self.assertEqual((self.source / "a.txt").stat().st_mtime_ns, MTIME[1])
        self.assertEqual((self.source / "sub" / "b.txt").read_text(), "b")
        self.assertFalse((self.source / "new.txt").exists())
        self.assertEqual(os.readlink(self.source / "link-to-a"), "a.txt")
        self.assertEqual(os.readlink(self.source / "sub" / "up-link"), "../a.txt")

    def damage(self):
        (self.source / "a.txt").write_text("changed")
        (self.source / "sub" / "b.txt").unlink()
        (self.source / "new.txt").write_text("new")
        os.unlink(self.source / "link-to-a")
        os.symlink("elsewhere", self.source / "link-to-a")

    def test_restore_after_a_directory_clone(self):
        snap = take_snapshot(self.source, self.base / "snap-dir")
        self.damage()
        restore_snapshot(snap)
        self.restore_check(snap)

    def test_restore_after_a_copy(self):
        with mock.patch.multiple(snapshot, _clone_dir=mock.Mock(return_value=False),
                                 _clone_file=mock.Mock(return_value=False)):
            snap = take_snapshot(self.source, self.base / "snap-copy")
        self.assertEqual(snap["method"], "copy")
        self.damage()
        restore_snapshot(snap)
        self.restore_check(snap)

    def test_restore_from_a_directory_clone_on_this_host(self):
        # The method this host really uses, restored in place, byte for byte and with its mtimes.
        snap = take_snapshot(self.source, self.base / "snap-real")
        (self.source / "a.txt").write_bytes(b"tampered")
        restore_snapshot(snap)
        self.assertEqual((self.source / "a.txt").read_text(), "a")
        self.assertEqual((self.source / "a.txt").stat().st_mtime_ns, MTIME[1])


class Syscalls(unittest.TestCase):
    def test_clonefile_reports_enosys_off_darwin(self):
        with mock.patch.object(snapshot.os, "uname", return_value=mock.Mock(sysname="Linux")):
            self.assertEqual(snapshot._clonefile("/a", "/b"), (False, errno.ENOSYS))

    def test_reflink_is_refused_off_linux_without_touching_the_file(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "s"
            src.write_text("x")
            with mock.patch.object(snapshot.os, "uname", return_value=mock.Mock(sysname="Darwin")):
                self.assertFalse(snapshot._reflink_file(str(src), str(Path(td) / "d")))
            self.assertFalse((Path(td) / "d").exists())

    def test_reflink_removes_a_partial_destination_when_the_ioctl_fails(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "s"
            src.write_text("x")
            linux = mock.Mock(sysname="Linux")
            with mock.patch.object(snapshot.os, "uname", return_value=linux), \
                    mock.patch.object(snapshot.fcntl, "ioctl", side_effect=OSError(25, "Inappropriate ioctl")):
                self.assertFalse(snapshot._reflink_file(str(src), str(Path(td) / "d")))
            self.assertFalse((Path(td) / "d").exists(), "a failed reflink must not leave an empty file")

    def test_ficlone_is_the_linux_encoding_of_iow_0x94_9(self):
        # _IOW(0x94, 9, int) = 0x40049409; the value `cp --reflink` sends (uapi/linux/fs.h).
        self.assertEqual(snapshot.FICLONE, 0x40049409)

    @unittest.skipUnless(sys.platform == "linux", "cp --reflink is a GNU coreutils check on Linux")
    def test_reflink_matches_cp_reflink_when_the_filesystem_supports_it(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "s"
            src.write_bytes(b"x" * 4096)
            probe = subprocess.run(["cp", "--reflink=always", str(src), str(Path(td) / "cp")],
                                   capture_output=True)
            if probe.returncode != 0:
                self.skipTest(f"this filesystem has no reflink: {probe.stderr.decode().strip()}")
            self.assertTrue(snapshot._reflink_file(str(src), str(Path(td) / "ours")))
            self.assertEqual((Path(td) / "ours").read_bytes(), src.read_bytes())


if __name__ == "__main__":
    unittest.main()
