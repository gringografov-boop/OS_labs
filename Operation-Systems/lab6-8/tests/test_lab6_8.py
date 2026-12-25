import os
import signal
import subprocess
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.environ.get("LAB678_BIN", os.path.join(HERE, "..", "..", "build6", "bin", "lab6-8"))
EXE = os.path.join(BIN, "lab678_control" + (".exe" if os.name == "nt" else ""))


class Control:
    def __init__(self):
        self.p = subprocess.Popen([EXE], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)

    def cmd(self, line):
        self.p.stdin.write(line + chr(10))
        self.p.stdin.flush()
        return self.p.stdout.readline().strip()

    def close(self):
        self.p.stdin.write("exit" + chr(10))
        self.p.stdin.flush()
        self.p.wait(timeout=20)


def kill9(pid):
    if os.name == "nt":
        subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
    else:
        os.kill(pid, signal.SIGKILL)


class Lab68(unittest.TestCase):
    def test_flow(self):
        c = Control()
        try:
            r = c.cmd("create 10")
            self.assertTrue(r.startswith("Ok: "))
            self.assertEqual(c.cmd("create 10"), "Error: Already exists")
            pid5 = int(c.cmd("create 5").split()[1])
            self.assertTrue(c.cmd("create 15").startswith("Ok: "))
            self.assertTrue(c.cmd("create 3").startswith("Ok: "))
            self.assertEqual(c.cmd("exec 10 MyVar"), "Ok:10: 'MyVar' not found")
            self.assertEqual(c.cmd("exec 10 MyVar 5"), "Ok:10")
            self.assertEqual(c.cmd("exec 10 MyVar"), "Ok:10: 5")
            self.assertEqual(c.cmd("exec 15 MyVar"), "Ok:15: 'MyVar' not found")
            self.assertEqual(c.cmd("exec 99 a"), "Error:99: Not found")
            self.assertEqual(c.cmd("ping 5"), "Ok: 1")
            self.assertEqual(c.cmd("ping 77"), "Error: Not found")
            kill9(pid5)
            self.assertEqual(c.cmd("ping 5"), "Ok: 0")
            self.assertEqual(c.cmd("ping 3"), "Ok: 0")
            self.assertEqual(c.cmd("ping 10"), "Ok: 1")
            self.assertEqual(c.cmd("exec 3 x 1"), "Error:3: Node is unavailable")
            self.assertEqual(c.cmd("remove 15"), "Ok")
            self.assertEqual(c.cmd("ping 15"), "Error: Not found")
            self.assertEqual(c.cmd("exec 10 MyVar"), "Ok:10: 5")
        finally:
            c.close()


if __name__ == "__main__":
    unittest.main()
