import os
import signal
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.environ.get("LAB678_BIN", os.path.join(HERE, "..", "..", "build6", "bin", "lab6-8"))
EXE = os.path.join(BIN, "lab678_control")
OPT = ["-f", "-tt", "-s", "96", "-e", "trace=%process,%network,kill"]

BASIC = [
    ("cmd", "create 10"), ("cmd", "create 5"), ("cmd", "create 15"), ("cmd", "create 3"),
    ("cmd", "create 10"),
    ("cmd", "exec 10 MyVar"), ("cmd", "exec 10 MyVar 5"), ("cmd", "exec 10 MyVar"),
    ("cmd", "exec 3 Key 42"), ("cmd", "exec 3 Key"), ("cmd", "exec 99 Key"),
    ("burst", ["exec 15 A 1", "exec 15 B 2", "exec 15 A"]),
    ("cmd", "ping 3"), ("cmd", "ping 77"),
    ("cmd", "remove 5"), ("cmd", "ping 3"), ("cmd", "remove 5"),
]
KILL9 = [
    ("cmd", "create 10"), ("cmd", "create 5"), ("cmd", "create 15"), ("cmd", "create 3"),
    ("cmd", "ping 5"),
    ("kill", 5),
    ("cmd", "ping 5"), ("cmd", "ping 3"), ("cmd", "ping 10"), ("cmd", "ping 15"),
    ("cmd", "exec 3 x 1"), ("cmd", "exec 15 x 1"), ("cmd", "exec 15 x"),
    ("cmd", "create 4"), ("cmd", "remove 15"), ("cmd", "ping 15"),
]


def run(name, steps, out):
    trace = os.path.join(HERE, "trace_" + name + ".txt")
    p = subprocess.Popen(["strace"] + OPT + ["-o", trace, EXE], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, text=True, bufsize=1)
    pids = {}

    def ask(line):
        p.stdin.write(line + chr(10))
        p.stdin.flush()
        r = p.stdout.readline().strip()
        out.append("> " + line)
        out.append(r)
        return r

    out.append("### " + name)
    for kind, arg in steps:
        if kind == "cmd":
            r = ask(arg)
            if arg.startswith("create") and r.startswith("Ok: "):
                pids[int(arg.split()[1])] = int(r.split()[1])
        elif kind == "burst":
            for line in arg:
                p.stdin.write(line + chr(10))
            p.stdin.flush()
            for line in arg:
                out.append("> " + line)
            for _ in arg:
                out.append(p.stdout.readline().strip())
        elif kind == "kill":
            os.kill(pids[arg], signal.SIGKILL)
            out.append("# kill -9 node " + str(arg) + " (pid " + str(pids[arg]) + ")")
            time.sleep(0.3)
    p.stdin.write("exit" + chr(10))
    p.stdin.flush()
    p.wait(timeout=60)
    out.append("")


if __name__ == "__main__":
    out = []
    run("basic", BASIC, out)
    run("kill9", KILL9, out)
    with open(os.path.join(HERE, "examples_output.txt"), "w", encoding="utf-8") as f:
        f.write(chr(10).join(out) + chr(10))
