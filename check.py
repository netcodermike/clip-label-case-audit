from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parent
schema = json.loads((root / "check.json").read_text(encoding="utf-8"))

def java(binary):
    home = os.environ.get("SURFINGCODER_JAVA_HOME") or os.environ.get("JAVA_HOME")
    if not home:
        return binary
    name = binary + (".exe" if os.name == "nt" else "")
    return str(Path(home) / "bin" / name)

def prepare():
    if "{java}" in schema["command"]:
        (root / "bin").mkdir(exist_ok=True)
        subprocess.run([java("javac"), "-Xlint:all", "-Werror", "-d", "bin", "Main.java"],
                       cwd=root, check=True, timeout=60)
    if "{native}" in schema["command"]:
        (root / "bin").mkdir(exist_ok=True)
        if os.name == "nt":
            command_line = ["cl", "/nologo", "/std:c++20", "/EHsc", "/W4", "/WX",
                            r"/Fe:bin\cache-trace.exe", r"/Fo:bin\main.obj", "main.cpp"]
            environment = os.environ.get("SURFINGCODER_VCVARS64")
            if environment:
                if not Path(environment).is_file() or any(char in environment for char in '"%!\r\n'):
                    raise RuntimeError("Set SURFINGCODER_VCVARS64 to a valid Visual Studio environment script.")
                comspec = os.environ.get("ComSpec", "cmd.exe")
                command_line = f'"{comspec}" /d /c call "{environment}" >nul && ' + subprocess.list2cmdline(command_line)
        else:
            command_line = [os.environ.get("CXX", "c++"), "-std=c++20", "-Wall", "-Wextra", "-Werror",
                            "-pedantic", "-O2", "-o", "bin/cache-trace", "main.cpp"]
        subprocess.run(command_line, cwd=root, check=True, timeout=60)

def command():
    tools = {"{python}": sys.executable, "{bash}": "bash", "{java}": java("java")}
    native = "cache-trace.exe" if os.name == "nt" else "cache-trace"
    tools["{native}"] = str(root / "bin" / native)
    if os.name == "nt" and "{bash}" in schema["command"]:
        git = shutil.which("git")
        if not git:
            raise RuntimeError("Git Bash is required on Windows.")
        tools["{bash}"] = str(Path(git).resolve().parents[1] / "bin/bash.exe")
    return [tools.get(element, element) for element in schema["command"]]

def run(fixture):
    return subprocess.run([*command(), fixture, *schema["arguments"]], cwd=root, capture_output=True,
                          text=True, encoding="utf-8", timeout=45)

if __name__ == "__main__":
    prepare()
    sample = run(schema["sample"])
    assert sample.returncode == 0, sample.stderr
    data = json.loads(sample.stdout)
    assert data["clipCount"] == 6 and data["collisionCount"] == 2
    assert [[row["label"], row["isCollision"], len(row["clips"])] for row in data["labels"]] == schema["expected"]
    assert [clip["source"] for clip in data["labels"][0]["clips"]] == ["card A", "card B"]
    invalid = run(schema["invalid"])
    assert invalid.returncode == 2 and invalid.stderr, invalid.stdout
    print("Sample and invalid input checks passed.")

root = Path(__file__).resolve().parent
with TemporaryDirectory() as directory:
    path = Path(directory) / "case.json"
    data = json.loads((root / "sample.json").read_text(encoding="utf-8"))
    data.update({'clips': [{'source': 'a', 'filename': 'Test.wav'}, {'source': 'b', 'filename': 'TEST.WAV'}]})
    path.write_text(json.dumps(data), encoding="utf-8")
    args = ['pwsh', '-NoProfile', '-File', 'app.ps1'] + [str(path)]
    actual = json.loads(subprocess.check_output(args, cwd=root, timeout=30))
    assert actual["clipsInCollisions"] == 2, actual
    path.write_text(json.dumps([data]), encoding="utf-8")
    wrapped = subprocess.run(args, cwd=root, capture_output=True, timeout=30)
    assert wrapped.returncode == 2 and not wrapped.stdout and wrapped.stderr

    data.update({'clips': None})
    path.write_text(json.dumps(data), encoding="utf-8")
    bad = subprocess.run(args, cwd=root, capture_output=True, timeout=30)
    assert bad.returncode == 2 and bad.stderr and not bad.stdout, bad
print("clipsInCollisions and input validation passed.")
