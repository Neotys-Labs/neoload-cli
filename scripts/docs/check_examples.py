"""Check the as-code examples of the documentation.

Collects the complete as-code projects shown to users:
- the ```yaml blocks of docs/**/*.md that are a whole project (a root `name`
  and `user_paths`); the generated DSL pages are skipped, their examples
  come from the schema itself;
- the template written by `neoload project create`.

Each one is validated with `neoload validate`. With --checkvu, each one is
also replayed with `neoload checkvu` (needs Java 21 and network access to the
applications of the examples, which are public).

Usage: python scripts/docs/check_examples.py [--checkvu] [--keep DIR]
Exit code: 0 when every example passes, 1 otherwise.
"""
import glob
import os
import re
import shutil
import subprocess
import sys
import tempfile

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TEMPLATE = os.path.join(ROOT, "neoload", "resources", "templates", "default.yaml")


def is_project(text):
    try:
        data = yaml.safe_load(text)
    except yaml.YAMLError:
        return False
    return isinstance(data, dict) and "name" in data and "user_paths" in data


def collect():
    examples = []
    for path in sorted(glob.glob(os.path.join(ROOT, "docs", "**", "*.md"), recursive=True)):
        rel = os.path.relpath(path, ROOT)
        if rel.startswith(os.path.join("docs", "dsl")):
            continue
        source = open(path, encoding="utf-8").read()
        for index, block in enumerate(re.findall(r"```ya?ml\n(.*?)```", source, re.S), 1):
            if is_project(block):
                examples.append(("%s, block %d" % (rel, index), block))
    if os.path.exists(TEMPLATE):
        examples.append(("neoload project create template", open(TEMPLATE, encoding="utf-8").read()))
    return examples


def run(args, cwd):
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    output = (result.stdout + result.stderr).strip().splitlines()
    return result.returncode, [line for line in output if "Warning" not in line and "warnings.warn" not in line]


def main():
    checkvu = "--checkvu" in sys.argv
    keep = sys.argv[sys.argv.index("--keep") + 1] if "--keep" in sys.argv else None
    examples = collect()
    if not examples:
        print("No as-code example found.")
        return 1
    work = keep or tempfile.mkdtemp(prefix="neoload-doc-examples-")
    failures = 0
    for number, (label, text) in enumerate(examples, 1):
        folder = os.path.join(work, "example-%02d" % number)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "default.yaml"), "w", encoding="utf-8") as f:
            f.write(text)
        cli = [sys.executable, "-m", "neoload"]  # the CLI installed with this Python
        steps = [("validate", cli + ["validate", "default.yaml"])]
        if checkvu:
            steps.append(("checkvu", cli + ["checkvu", "--output", "checkvu-output", "default.yaml"]))
        for name, args in steps:
            code, output = run(args, folder)
            status = "OK" if code == 0 else "FAILED (exit %d)" % code
            print("%-8s %-14s %s" % (name, status, label))
            if code != 0:
                failures += 1
                for line in output[-15:]:
                    print("    " + line)
                break
    if not keep:
        shutil.rmtree(work, ignore_errors=True)
    print("%d example(s), %d failure(s)" % (len(examples), failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
