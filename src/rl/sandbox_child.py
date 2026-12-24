"""Wrapper around the authors' code checker (notes/26). Runs inside the child process, before any model-written code.
Azure gives the container one unprivileged user, so the process locks itself in:
  Landlock  files: may read the Python install and system libraries, nothing else; may write nowhere
  seccomp   no sockets, no signals to other processes, no ptrace, no leaving the process group
  rlimit    no new processes or threads
All of it is inherited and cannot be undone. Fails closed: if any part cannot be installed, nothing runs.
Usage: python sandbox_child.py <harness source> <memory MB> <seconds>    (the program to check arrives on stdin)
"""
import ctypes
import os
import resource
import struct
import sys

libc = ctypes.CDLL(None, use_errno=True)
libc.syscall.restype = ctypes.c_long


def must(ok, what):
    if not ok:
        raise SystemExit(f"sandbox: {what} failed, errno {ctypes.get_errno()}")


def landlock():
    everything = (1 << 15) - 1                       # all file rights of ABI 3 (Linux 6.2+)
    read_file, read_dir, execute, write_file = 1 << 2, 1 << 3, 1 << 0, 1 << 1
    abi = libc.syscall(444, None, ctypes.c_size_t(0), 1)
    must(abi >= 3, f"Landlock ABI {abi}")
    attr = ctypes.create_string_buffer(struct.pack("=Q", everything), 8)
    rs = libc.syscall(444, attr, ctypes.c_size_t(8), 0)
    must(rs >= 0, "landlock_create_ruleset")
    rules = [(p, read_file | read_dir | execute) for p in (sys.base_prefix, "/usr", "/lib", "/lib64", "/bin", "/etc")]
    rules += [("/dev/null", read_file | write_file), ("/dev/urandom", read_file)]
    for path, rights in rules:
        if not os.path.exists(path):
            continue
        fd = os.open(path, os.O_PATH | os.O_CLOEXEC)
        rule = ctypes.create_string_buffer(struct.pack("=Qi", rights, fd), 12)
        must(libc.syscall(445, rs, 1, rule, 0) == 0, f"landlock_add_rule {path}")
        os.close(fd)
    must(libc.syscall(446, rs, 0) == 0, "landlock_restrict_self")
    os.close(rs)


# socket connect bind listen ptrace | kill tkill tgkill rt_sigqueueinfo rt_tgsigqueueinfo pidfd_send_signal |
# setpgid setsid | process_vm_readv/writev | io_uring_* | shmget
BLOCKED = [41, 42, 49, 50, 101, 62, 200, 234, 129, 297, 424, 109, 112, 310, 311, 425, 426, 427, 29]


def seccomp():
    def ins(code, jt, jf, k):
        return struct.pack("HBBI", code, jt, jf, k)

    LD, JEQ, JGE, RET = 0x20, 0x15, 0x35, 0x06
    n = len(BLOCKED)
    # Tail after the n comparisons: prlimit64 (302) only on ourselves (pid 0), then ALLOW, then DENY.
    prog = [ins(LD, 0, 0, 4), ins(JEQ, 1, 0, 0xC000003E), ins(RET, 0, 0, 0x80000000), ins(LD, 0, 0, 0),
            ins(JGE, n + 4, 0, 0x40000000)]
    prog += [ins(JEQ, n - i + 3, 0, nr) for i, nr in enumerate(BLOCKED)]
    prog += [ins(JEQ, 0, 2, 302), ins(LD, 0, 0, 16), ins(JEQ, 0, 1, 0),
             ins(RET, 0, 0, 0x7FFF0000), ins(RET, 0, 0, 0x00050001)]
    raw = ctypes.create_string_buffer(b"".join(prog))

    class Fprog(ctypes.Structure):
        _fields_ = [("len", ctypes.c_ushort), ("filter", ctypes.c_void_p)]

    fp = Fprog(len(prog), ctypes.cast(raw, ctypes.c_void_p))
    must(libc.prctl(22, 2, ctypes.byref(fp), 0, 0) == 0, "seccomp")


must(libc.prctl(38, 1, 0, 0, 0) == 0, "no_new_privs")
landlock()
resource.setrlimit(resource.RLIMIT_NPROC, (0, 0))
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
seccomp()
_src = sys.argv[1]
sys.argv = ["-c"] + sys.argv[2:]
exec(compile(_src, "<harness>", "exec"), {"__name__": "__main__"})
