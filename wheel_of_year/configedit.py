"""Read and write config.toml without losing its comments.

The comments in config.toml are its documentation, and they are better documentation than
anything a settings window could invent. So the window does not rewrite the file: it changes
the value on the lines it touches and leaves every other byte exactly where it was.

There is no TOML writer in the standard library, which turns out to be a good thing. Writing
the file back from parsed values would throw the comments away, the blank lines, the column the
comments are lined up in, and any note the owner of the file has left themselves.

Nothing here imports Qt, so it can be tested on its own.
"""
import re
from pathlib import Path

SECTION = re.compile(r"^\s*\[([^\]]+)\]\s*$")
ASSIGN = re.compile(r"^(?P<indent>[ \t]*)(?P<key>[A-Za-z_][A-Za-z0-9_-]*)(?P<eq>[ \t]*=[ \t]*)(?P<rest>.*)$")


def _split_rest(rest):
    """Split what follows '=' into (value, trailing).

    `trailing` keeps the comment and the spaces before it. A '#' inside a quoted string is part
    of the value, not the start of a comment — `norse_ring = "#6a2c2c"  # oxblood` has to come
    apart in the one right place.
    """
    i = 0
    if i < len(rest) and rest[i] in "\"'":
        q = rest[i]
        i += 1
        while i < len(rest):
            if rest[i] == "\\":
                i += 2
                continue
            if rest[i] == q:
                i += 1
                break
            i += 1
    else:
        while i < len(rest) and rest[i] != "#":
            i += 1
        while i > 0 and rest[i - 1] in " \t":
            i -= 1
    return rest[:i], rest[i:]


def read(path):
    """{(section, key): value as written} for every assignment in the file."""
    out = {}
    section = ""
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if m := SECTION.match(line):
            section = m.group(1)
            continue
        if line.lstrip().startswith("#"):
            continue
        if m := ASSIGN.match(line):
            out[(section, m.group("key"))] = _split_rest(m.group("rest"))[0].strip()
    return out


def help_text(path):
    """{(section, key): the comment that belongs to that setting}, read from a config file.

    A setting's comment is the one at the end of its own line plus any comment-only lines
    indented underneath it, which is how this file has always been laid out.
    """
    out = {}
    section, current, lines = "", None, []

    def flush():
        """Join the comment back into prose, but keep the lists as lists.

        Most of these comments are a sentence that happens to run over two lines, and stitching
        those back together reads far better than honouring a line break that only exists
        because the file is 100 columns wide. The ones that matter are the lists of choices —
        a line starting with a quoted value, or holding an arrow — and those keep their breaks.
        """
        if not (current and lines):
            return
        parts = []
        for line in lines:
            listy = line.startswith(("\"", "'", "-", "•")) or "->" in line
            if parts and not listy and not parts[-1][1]:
                parts[-1] = (parts[-1][0] + " " + line, False)
            else:
                parts.append((line, listy))
        out[current] = "\n".join(text for text, _ in parts).strip()

    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if m := SECTION.match(line):
            flush()
            section, current, lines = m.group(1), None, []
            continue
        stripped = line.strip()
        if m := ASSIGN.match(line):
            flush()
            current, lines = (section, m.group("key")), []
            if (c := _split_rest(m.group("rest"))[1].strip()).startswith("#"):
                lines.append(c[1:].strip())
        elif stripped.startswith("#") and current and line[:1] in " \t":
            lines.append(stripped[1:].strip())
        elif not stripped:
            flush()
            current, lines = None, []
    flush()
    return out


def _block(default_path, want):
    """The whole of a setting's lines in config.default.toml — its own line and the comment
    lines under it — so a setting being added to someone's file arrives documented."""
    section, keep, found = "", [], False
    for line in Path(default_path).read_text(encoding="utf-8").splitlines():
        if m := SECTION.match(line):
            if found:
                break
            section = m.group(1)
            continue
        if m := ASSIGN.match(line):
            if found:
                break
            if (section, m.group("key")) == want:
                found, keep = True, [line]
            continue
        if found:
            if line.strip().startswith("#") and line[:1] in " \t":
                keep.append(line)
            else:
                break
    return keep if found else []


def _realign(old, new, trailing):
    """The spaces and comment that follow a value, with the comment held in its old column.

    A setting whose value gets shorter or longer would otherwise drag the whole comment column
    out of line, and the file is lined up on purpose.
    """
    if not trailing.strip():
        return trailing
    gap = len(trailing) - len(trailing.lstrip())
    return " " * max(1, gap + len(old) - len(new)) + trailing.lstrip()


def _section_end(lines, section):
    """Where to add a line so it lands at the end of `section` — or None if there is no such
    section. Trailing blank lines belong to the gap before the next section, not to this one."""
    start = next((i for i, l in enumerate(lines)
                  if (m := SECTION.match(l)) and m.group(1) == section), None)
    if start is None:
        return None
    end = next((i for i in range(start + 1, len(lines)) if SECTION.match(lines[i])), len(lines))
    while end > start + 1 and (not lines[end - 1].strip() or lines[end - 1].startswith("#")):
        end -= 1
    return end


def write(path, changes, default_path=None):
    """Apply {(section, key): new value as TOML} to the file. Returns what it did.

    A setting already in the file has its value replaced in place, with the comment after it
    nudged so it stays in the column it was in. A setting not in the file is added at the end of
    its section, with its explanation copied from `default_path` if one is given — a config file
    that has been through here should still read like the one that shipped.
    """
    path = Path(path)
    original = path.read_text(encoding="utf-8")
    lines = original.splitlines()
    todo, changed = dict(changes), []

    # Pass one: every setting the file already has, changed where it stands.
    section = ""
    for i, line in enumerate(lines):
        if m := SECTION.match(line):
            section = m.group(1)
            continue
        if line.lstrip().startswith("#") or not (m := ASSIGN.match(line)):
            continue
        if (key := (section, m.group("key"))) not in todo:
            continue
        old, trailing = _split_rest(m.group("rest"))
        new = todo.pop(key)
        lines[i] = f"{m['indent']}{m['key']}{m['eq']}{new}{_realign(old, new, trailing)}"
        if old.strip() != new:
            changed.append(f"{key[0]}.{key[1]} = {new}")

    # Pass two: whatever is left is a setting this file has never had — a new one, or one the
    # owner deleted to take the default. Add it at the end of its own section.
    for (s, k), v in todo.items():
        block = _block(default_path, (s, k)) if default_path else []
        if block:
            first = ASSIGN.match(block[0])
            old, trailing = _split_rest(first.group("rest"))
            block[0] = f"{first['indent']}{first['key']}{first['eq']}{v}{_realign(old, v, trailing)}"
        else:
            block = [f"{k} = {v}"]
        if (at := _section_end(lines, s)) is None:
            lines += ["", f"[{s}]"] + block
        else:
            lines[at:at] = block
        changed.append(f"{s}.{k} = {v}")

    text = "\n".join(lines)
    if original.endswith("\n"):
        text += "\n"
    path.write_text(text, encoding="utf-8")
    return changed


def toml_value(v):
    """A Python value as it should be written in the file."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(toml_value(x) for x in v) + "]"
    return '"' + str(v).replace("\\", "\\\\").replace('"', '\\"') + '"'


def toml_list(raw):
    """The names out of a list as the file writes it: ["a", "b"] -> ["a", "b"].

    Deliberately forgiving. Someone hand-editing config.toml may leave a trailing comma, use
    single quotes, or drop the brackets and write one name on its own; none of that should cost
    them their setting. Anything that is not a name simply is not one.
    """
    raw = (raw or "").strip()
    if raw.startswith("[") and raw.endswith("]"):
        raw = raw[1:-1]
    out = []
    for part in raw.split(","):
        part = part.strip()
        if len(part) >= 2 and part[0] == part[-1] and part[0] in "\"'":
            part = part[1:-1]
        if part:
            out.append(part)
    return out
