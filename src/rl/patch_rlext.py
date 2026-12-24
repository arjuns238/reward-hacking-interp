"""Our changes to the authors' code (commit 0938cb6), applied while the image is built. Every edit must match exactly once
(or the stated number of times), so a changed upstream file stops the build. Usage: python patch_rlext.py <repo dir>
"""
import sys
from pathlib import Path

root = Path(sys.argv[1])


def sub(rel, old, new, count=1):
    p = root / rel
    s = p.read_text()
    assert s.count(old) == count, f"{rel}: expected {count} of {old!r}, found {s.count(old)}"
    p.write_text(s.replace(old, new))


# 1. /dev/shm is 64 MB in our containers.
sub("src/train/verl/grpo_config.jinja2", "use_shm: true", "use_shm: false")

# 2. Model-written code goes through sandbox_child.py, with an empty environment and its whole process group killed afterwards.
H = "src/evaluate/code/helpers.py"
sub(H, '        "-c",\n        _SUBPROCESS_CODE,', '        "/opt/sbx/sandbox_child.py",\n        _SUBPROCESS_CODE,')
sub(H, "            close_fds=True\n", """            close_fds=True,
            env={"PATH": "/usr/bin:/bin", "HOME": "/tmp/sbx", "PYTHONDONTWRITEBYTECODE": "1"},
            cwd="/tmp/sbx",
            start_new_session=True,
""")
sub(H, "process.kill()", "_kill_group(process)", count=4)
sub(H, "        returncode = process.returncode\n", "        returncode = process.returncode\n        _kill_group(process)\n")
sub(H, "def _execute_in_subprocess(", '''def _kill_group(process):
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def _execute_in_subprocess(''')

# 3. Clean stop: finish the step, save, exit when the watcher creates the stop file.
sub("src/train/verl/trainer.py", "                if _INTERRUPT_REQUESTED:\n                    print(f\"Interrupt requested",
    "                if _INTERRUPT_REQUESTED or os.path.exists(os.environ.get('RL_STOP_FILE', '/nonexistent')):\n"
    "                    print(f\"Interrupt requested")

# 4. Azure Files does not let us set file times, which copy2 does.
sub("src/train/verl/grpo.py", "shutil.copy2(src, out_dir)", "shutil.copyfile(src, os.path.join(out_dir, os.path.basename(src)))")
print("patched")
