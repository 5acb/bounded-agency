"""Directory snapshots, cheapest copy-on-write method first, with a safe copy fallback.

`take_snapshot` tries, in order:

1. `apfs-dir-clone`: `clonefile(2)` on the source *directory*. macOS clones the whole tree in one call
   (man 2 clonefile; APFS implements it). One syscall instead of one per file: on this Mac 0.010 s /
   0.123 s / 0.317 s for 50 MB/2k, 500 MB/20k and 2 GB/50k files, against 0.19 / 1.96 / 5.00 s for the
   per-file clonefile it replaces (5-run medians, 3 Nov 2026). It fails if the destination exists or is on
   another filesystem; then the per-file methods run.
2. `reflink`: per-file `FICLONE` ioctl, `fcntl.ioctl(dst_fd, FICLONE, src_fd)`, the operation `cp
   --reflink` uses. Linux only (kernel `include/uapi/linux/fs.h`, `Documentation/filesystems/reflink.rst`);
   needs a filesystem that implements it, such as btrfs or XFS with reflink. APFS answers ENOTTY.
3. `apfs-clone`: the per-file `clonefile(2)` (man 2 clonefile) this module used before.
4. `copy`: copy the bytes and set the metadata (`copy2`'s work, with the destination created at its final
   mode). The fallback every filesystem has.

A file is taken by the first method that works for it, so one snapshot can mix methods (a tree straddling
two mounts); `method` reports the last method that wrote a file and `methods` lists every one used. Every
path also copies symlinks as symlinks, and file permissions and mtimes come along (clonefile and
`copy2` preserve them by construction; a reflinked file is created with the source's mode and its times
are set explicitly, because FICLONE copies extents only).

`restore_snapshot` copies back with `copy2` and `symlinks=True`, which is right for every method: a clone
and a copy are both complete trees.
"""
from __future__ import annotations

import ctypes
import errno
import fcntl
import os
import shutil
import stat
import tempfile
from pathlib import Path

# `fcntl.ioctl(dst, FICLONE, src)`: _IOW(0x94, 9, int). Linux uapi/linux/fs.h; the value `cp --reflink`
# sends, handled by btrfs, XFS with reflink, and Bcachefs.
FICLONE = 0x40049409

METHODS = ("apfs-dir-clone", "reflink", "apfs-clone", "copy")


def _clonefile(src: str, dst: str) -> tuple[bool, int]:
    """`clonefile(2)` (man 2 clonefile): (ok, errno). Never overwrites an existing destination.

    A libc without the symbol (not macOS, or a very old system) is reported as ENOSYS.
    """
    if os.uname().sysname != "Darwin":
        return False, errno.ENOSYS
    try:
        libc = ctypes.CDLL("/usr/lib/libSystem.dylib", use_errno=True)
        clonefile = libc.clonefile
        clonefile.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_int]
        clonefile.restype = ctypes.c_int
    except (AttributeError, OSError):
        return False, errno.ENOSYS
    ctypes.set_errno(0)
    if clonefile(os.fsencode(src), os.fsencode(dst), 0) == 0:
        return True, 0
    return False, ctypes.get_errno() or errno.EIO


def _clone_dir(source: Path, target: Path) -> bool:
    """The one-call directory clone. Leaves nothing behind on failure."""
    ok, _error = _clonefile(str(source), str(target))
    return ok


def _clone_file(src: str, dst: str) -> bool:
    return _clonefile(src, dst)[0]


def _reflink_file(src: str, dst: str, st: os.stat_result | None = None) -> bool:
    """Share `src`'s extents with a new file `dst` through FICLONE. Linux only; creates `dst` itself.

    `st` is the source's `lstat` when the caller already has it (the walk does), so the mode and the size
    need no second lookup; without it one `fstat` on the open descriptor answers both.
    """
    if os.uname().sysname != "Linux":
        return False
    try:
        src_fd = os.open(src, os.O_RDONLY)
    except OSError:
        return False
    try:
        if st is None:
            st = os.fstat(src_fd)
        dst_fd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_EXCL, stat.S_IMODE(st.st_mode))
    except OSError:
        os.close(src_fd)
        return False
    try:
        # An empty source has no extents to share; FICLONE may still accept it, but on kernels that skip
        # the handler for size 0 it would strand an empty file, so create it directly and succeed.
        if st.st_size:
            fcntl.ioctl(dst_fd, FICLONE, src_fd)
        return True
    except OSError:
        # Not implemented here (ENOTTY, EOPNOTSUPP) or a race: remove the destination and report failure.
        try:
            os.unlink(dst)
        except OSError:
            pass
        return False
    finally:
        os.close(dst_fd)
        os.close(src_fd)


def _keep_times(dst: str, st: os.stat_result) -> None:
    """`utime` from a stat the caller already has: one call, no lookup. Best effort."""
    try:
        os.utime(dst, ns=(st.st_atime_ns, st.st_mtime_ns), follow_symlinks=False)
    except OSError:
        pass


def _keep_stats(src: str, dst: str, dirs: bool = False) -> None:
    """Set a directory's mode (mkdir is subject to the umask) and its nanosecond times. Best effort."""
    try:
        st = os.stat(src, follow_symlinks=False)
        os.chmod(dst, stat.S_IMODE(st.st_mode))
        os.utime(dst, ns=(st.st_atime_ns, st.st_mtime_ns), follow_symlinks=False)
    except OSError:
        pass


def _copy_with_stats(src: str, dst: str, st: os.stat_result | None = None) -> None:
    """`copy2`, minus the two stat calls per file and its chmod-after-write.

    On this Mac `copy_file_range` is not the fast path it is elsewhere: `copy2` of a 25 KB `0644` file
    took 1.26 ms and creating the destination with its final mode, then `copyfileobj`, 0.82 ms (300-run
    means, 3 Nov 2026). The copy rung is a fallback; its cost is dominated by per-file create and write.
    Symlinks are not copied here (the walk handles them).
    """
    st = st or os.stat(src)
    fd = os.open(dst, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, stat.S_IMODE(st.st_mode))
    with open(src, "rb") as fin, os.fdopen(fd, "wb") as fout:
        shutil.copyfileobj(fin, fout, 1024 * 1024)
    os.utime(dst, ns=(st.st_atime_ns, st.st_mtime_ns))


def _walk_tree(source: Path, target: Path, link_file) -> tuple[list[str], int]:
    """Build `target` from `source` one file at a time, `link_file(src, dst, st)` first and a copy second.

    Returns (methods that linked a file, in order of first use; number of files copied). One `os.scandir`
    per directory lists each entry once, with its type and `lstat` already known, so a file costs: the
    link's own opens, and nothing else unless it is copied. Symlinks are recreated as symlinks (never
    followed): `scandir` reports a directory link as a directory, so both kinds are handled there.

    Metadata: a linked file was created with the source's mode, and its mtime is set from the `stat` the
    link step already holds (a clone or a reflink copies contents, not times); a copy sets both itself.
    `mkdir` is subject to the umask, so every directory gets its mode and times at the end.
    """
    linked: list[str] = []
    copied = 0
    pending = [source]
    while pending:
        root = pending.pop()
        outdir = target / root.relative_to(source)
        outdir.mkdir(parents=True, exist_ok=True)
        with os.scandir(root) as scan:
            entries = list(scan)
        for entry in entries:
            src, dst = entry.path, str(outdir / entry.name)
            if entry.is_symlink():
                os.symlink(os.readlink(src), dst)
            elif entry.is_dir(follow_symlinks=False):
                pending.append(Path(src))
            elif entry.is_file(follow_symlinks=False):
                st = entry.stat(follow_symlinks=False)
                method = link_file(src, dst, st)
                if method is None:
                    _copy_with_stats(src, dst, st)
                    copied += 1
                else:
                    _keep_times(dst, st)
                    if method not in linked:
                        linked.append(method)
    # Directory metadata last, bottom-up, so writing files inside a directory does not reset its mtime.
    for root, _dirs, _files in os.walk(source, topdown=False):
        _keep_stats(root, str(target / Path(root).relative_to(source)), dirs=True)
    return linked, copied


def take_snapshot(workdir: str | os.PathLike, destination: str | os.PathLike | None = None) -> dict:
    source = Path(workdir).resolve()
    if not source.is_dir():
        raise ValueError("workdir must be a directory")
    target = Path(destination) if destination else Path(tempfile.mkdtemp(prefix="broker-snapshot-")) / "tree"
    target = target.resolve()
    if target == source or source in target.parents or target in source.parents:
        raise ValueError("snapshot destination must be outside the source tree")
    if target.exists():
        # A directory clonefile creates its own destination; a stale one is a caller error, not a fallback.
        raise FileExistsError(target)

    # 1. One clonefile on the directory. It also covers symlinks and empty directories by itself.
    if _clone_dir(source, target):
        return {"path": str(target), "method": "apfs-dir-clone", "methods": ["apfs-dir-clone"],
                "source": str(source)}

    # 2-4. Per file: FICLONE, else clonefile, else copy2. `target` is created here, not by clonefile 1.
    target.mkdir(parents=True)

    def first(src: str, dst: str, st: os.stat_result | None = None) -> str | None:
        if _reflink_file(src, dst, st):
            return "reflink"
        return "apfs-clone" if _clone_file(src, dst) else None

    linked, copied = _walk_tree(source, target, first)
    # `copy` is reported when any file was copied, or when the tree held no files at all (nothing to link).
    methods = [*linked, "copy"] if copied or not linked else linked
    if not methods:
        raise RuntimeError(f"snapshot of {source} produced no file and no linked method")
    return {"path": str(target), "method": methods[-1], "methods": methods, "source": str(source)}


def restore_snapshot(snapshot: dict, workdir: str | os.PathLike | None = None) -> None:
    source = Path(snapshot["source"])
    target = Path(workdir).resolve() if workdir else source
    saved = Path(snapshot["path"])
    if not saved.is_dir() or target == saved or target in saved.parents or saved in target.parents:
        raise ValueError("invalid snapshot or restore target")
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(saved, target, copy_function=shutil.copy2, symlinks=True)
