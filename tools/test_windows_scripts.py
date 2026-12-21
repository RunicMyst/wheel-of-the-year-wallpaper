#!/usr/bin/env python3
"""Check the Windows PowerShell scripts without PowerShell.

There is no Windows machine here and no PowerShell on either of ours, so install.ps1 and
uninstall.ps1 ship on trust. This narrows what "on trust" means. It cannot tell you the script
works; it tells you about the mistakes that are invisible when you only read the file.

It exists because of one that got all the way to a tester's laptop. 1.4.0-rc1 added

    $app = $ws.CreateShortcut(...)
    $app.WorkingDirectory = $App

and those are THE SAME VARIABLE: PowerShell variable names are case-insensitive. The first line
overwrote $App, the install folder, with a COM object, and the second threw InvalidCastException
halfway through the install. Nothing about reading the file makes that jump out, and in Python
or C it would not even be a bug.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = sorted((ROOT / "tools" / "release_files" / "windows" / "app").glob("*.ps1"))

# PowerShell's own variables, which we neither assign nor control.
AUTOMATIC = {
    "true", "false", "null", "_", "psscriptroot", "psitem", "pscmdlet", "pwd", "host", "args",
    "myinvocation", "erroractionpreference", "lastexitcode", "error", "profile", "home",
    "pshome", "input", "matches", "psversiontable", "foreach", "switch", "stacktrace",
}
ASSIGN = re.compile(r"\$([A-Za-z_]\w*)\s*=(?!=)")
PARAM = re.compile(r"\[Parameter[^\]]*\][^$]*\$([A-Za-z_]\w*)", re.S)
USE = re.compile(r"\$(?:env:)?([A-Za-z_]\w*)")
fails = []


def check(path):
    text = path.read_text(encoding="utf-8")
    name = path.name
    # Comments are prose and mention variables by name on purpose - this very file explains the
    # $app/$App collision in a comment - so they are not code and must not be scanned. Cutting
    # from # to end of line keeps every newline, so reported line numbers stay true. Checked:
    # neither script has a # inside a string, so nothing of value is lost.
    code = re.sub(r"#.*", "", text)

    # 1. Two spellings of one variable. This is the bug above.
    spellings = {}
    for m in USE.finditer(code):
        word = m.group(1)
        if word.lower() in AUTOMATIC:
            continue
        spellings.setdefault(word.lower(), set()).add(word)
    for low, forms in sorted(spellings.items()):
        if len(forms) > 1:
            line = next(i for i, l in enumerate(code.splitlines(), 1)
                        if re.search(rf"\${re.escape(sorted(forms)[0])}\b", l))
            fails.append(f"{name}: ${' and $'.join(sorted(forms))} are the same variable to "
                         f"PowerShell - names are case-insensitive (first seen line {line})")

    # 2. A variable read but never assigned: usually a typo, and PowerShell says nothing at all.
    assigned = {m.group(1).lower() for m in ASSIGN.finditer(code)}
    assigned |= {m.group(1).lower() for m in PARAM.finditer(code)}
    assigned |= {m.group(1).lower() for m in re.finditer(r"foreach\s*\(\s*\$([A-Za-z_]\w*)", code, re.I)}
    for m in USE.finditer(code):
        word = m.group(1)
        if word.lower() in AUTOMATIC or word.lower() in assigned:
            continue
        if m.group(0).startswith("$env:"):
            continue
        line = code[: m.start()].count("\n") + 1
        fails.append(f"{name}: ${word} is used at line {line} but never assigned")

    # There was a bracket-balance check here. It was removed: counting brackets needs a real
    # tokenizer, because an apostrophe inside a double-quoted string ("Can't find...") makes
    # naive quote-stripping swallow half the file, and it reported a fault that was not there.
    # A check that cries wolf is worse than no check.

    # 3. The version placeholder must survive, or the install prints a literal @VERSION@.
    if name == "install.ps1" and "@VERSION@" not in text:
        fails.append(f"{name}: lost the @VERSION@ placeholder")

    print(f"  checked {name}: {len(text.splitlines())} lines, "
          f"{len(spellings)} distinct variables")


def main():
    if not SCRIPTS:
        print("no PowerShell scripts found"); return 1
    print("Windows scripts, checked without PowerShell:")
    for s in SCRIPTS:
        check(s)
    if fails:
        print("\nFAILED:")
        for f in fails:
            print("  -", f)
        return 1
    print("\nall checks pass")
    return 0


if __name__ == "__main__":
    sys.exit(main())
