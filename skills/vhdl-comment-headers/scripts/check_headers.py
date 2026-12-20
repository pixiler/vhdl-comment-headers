#!/usr/bin/env python3
"""Check VHDL comment headers, and prove that only comments were changed.

    python check_headers.py rtl/*.vhd                  compare with git HEAD
    python check_headers.py rtl/*.vhd --against main   compare with another commit
    python check_headers.py rtl/*.vhd --before DIR     compare with copies in DIR
    python check_headers.py rtl/*.vhd --headers-only   skip the comparison

ERROR    must be fixed (exit code 1)
REVIEW   look at it and decide
Needs Python 3.8 or later and no extra packages.
"""
import argparse
import glob
import re
import subprocess
import sys
from pathlib import Path

TOKEN = re.compile(
    r"""(?P<comment>--[^\n]*|/\*.*?\*/)
      | (?P<string>"(?:[^"\n]|"")*")
      | (?P<extended>\\(?:[^\\\n]|\\\\)+\\)
      | (?P<char>'[^\n]')
      | (?P<word>\w+)
      | (?P<symbol><=|=>|:=|\*\*|/=|>=|<>|\?\?|<<|>>|[^\s\w])""",
    re.X | re.S,
)
# Comments that tools act on. They count as code.
PRAGMA = re.compile(
    r"--\s*(synthesis|synopsys|pragma|synthesi[sz]e|translate_(on|off)|rtl_synthesis|coverage\s+(on|off)"
    r"|vunit:|vsg_(on|off)|psl\b|xilinx|altera|quartus|exemplar|vhdl_(cover|comp)_(on|off)|@formatter)",
    re.I,
)
STATEMENT_START = {";", "begin", "then", "else", "loop", "generate", "select", "=>", "is", "?"}


class Token:
    def __init__(self, kind, text, line):
        self.kind, self.text, self.line = kind, text, line
        # VHDL is case-insensitive, except in these three
        self.key = text if kind in ("string", "char", "extended") else text.lower()


def tokenize(text):
    tokens, pos, line = [], 0, 1
    while True:
        match = TOKEN.search(text, pos)
        if match is None:
            return tokens
        start = match.start()
        kind = match.lastgroup
        # In "std_logic_vector'('0')" and "a'b'c" the first quote is not a character literal
        if kind == "char" and tokens and (tokens[-1].kind in ("word", "extended") or tokens[-1].key in (")", "]")):
            kind, end = "symbol", start + 1
        else:
            end = match.end()
        line += text.count("\n", pos, start)
        tokens.append(Token(kind, text[start:end], line))
        line += text.count("\n", start, end)
        pos = end


def decode(data):
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def is_pragma(token):
    return token.kind == "comment" and PRAGMA.match(token.text) is not None


def code_only(tokens):
    return [t for t in tokens if t.kind != "comment" or is_pragma(t)]


class Source:
    def __init__(self, data):
        self.text = decode(data)
        self.lines = self.text.splitlines()
        self.tokens = tokenize(self.text)
        self.code = [t for t in self.tokens if t.kind != "comment"]

    def block_above(self, line):
        """Comment lines directly above a line (1-based), as one string."""
        block = []
        index = line - 2
        while index >= 0 and self.lines[index].strip().startswith("--"):
            block.insert(0, self.lines[index].strip())
            index -= 1
        return "\n".join(block)

    def top_block(self):
        block = []
        for text in self.lines:
            if text.strip().startswith("--"):
                block.append(text.strip())
            elif text.strip() or not block:
                if text.strip():
                    break
        return "\n".join(block)

    def entities(self):
        code = self.code
        for i in range(len(code) - 2):
            if code[i].key == "entity" and code[i + 2].key == "is":
                yield code[i + 1].text, code[i].line

    def processes(self):
        """Yield label, line, signals assigned in the process."""
        code, i = self.code, 0
        while i < len(code):
            if code[i].key != "process" or code[i - 1].key in ("end", "postponed") and code[i - 2].key == "end":
                i += 1
                continue
            first = i - 1 if code[i - 1].key == "postponed" else i
            label = code[first - 2].text if first >= 2 and code[first - 1].key == ":" else None
            line = code[first - 2].line if label else code[first].line
            end = i + 1
            while end < len(code) - 1 and not (
                code[end].key == "end" and code[end + 1].key in ("process", "postponed")
            ):
                end += 1
            yield label, line, self.driven(code[i:end])
            i = end + 2

    @staticmethod
    def driven(body):
        """Names of the signals that are targets of a signal assignment."""
        # Signal parameters of local procedures are not signals of the design
        formals = {
            body[k + 1].key for k in range(len(body) - 2)
            if body[k].key == "signal" and body[k + 2].key in (":", ",")
        }
        result = {}
        for k in range(1, len(body)):
            if body[k - 1].key not in STATEMENT_START:
                continue
            depth, j, names = 0, k, []
            aggregate = body[k].key == "("
            while j < len(body) and body[j].key not in (";", ":=", "=>", "then", "is", "loop"):
                key = body[j].key
                if key == "<=" and depth == 0:
                    for name in names:
                        if name.key not in formals:
                            result.setdefault(name.key, name.text)
                    break
                if key == "(":
                    depth += 1
                elif key == ")":
                    depth -= 1
                elif body[j].kind in ("word", "extended"):
                    if j == k or (aggregate and depth == 1 and body[j - 1].key in ("(", ",")):
                        names.append(body[j])
                    elif depth == 0 and body[j - 1].key != ".":
                        break  # a keyword such as "if a <= b"
                j += 1
        return result

    def instances(self):
        """Yield label, line, name of the instantiated unit."""
        code = self.code
        for i in range(1, len(code) - 3):
            if code[i].key != ":" or code[i - 1].kind not in ("word", "extended"):
                continue
            if i >= 2 and code[i - 2].key not in (";", "begin", "generate", "=>"):
                continue
            j = i + 1
            explicit = code[j].key in ("entity", "component", "configuration")
            j += explicit
            if code[j].kind not in ("word", "extended") or code[j].key in ("block", "process"):
                continue
            unit = code[j].text
            while j + 2 < len(code) and code[j + 1].key == ".":
                j += 2
                unit = code[j].text
            if j + 3 < len(code) and code[j + 1].key == "(" and code[j + 3].key == ")":
                j += 3
            if j + 2 >= len(code):
                continue
            has_map = code[j + 1].key in ("generic", "port") and code[j + 2].key == "map"
            if has_map or (explicit and code[j + 1].key == ";"):
                yield code[i - 1].text, code[i - 1].line, unit


def has_word(word, text):
    return re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text, re.I) is not None


def check_headers(source):
    errors, reviews, counts = [], [], {"entity": 0, "process": 0, "instance": 0}

    for name, line in source.entities():
        counts["entity"] += 1
        candidates = [source.block_above(line), source.top_block()]
        if not any(has_word(name, c) and len(re.findall(r"^--!?\s*[^\W_]", c, re.M)) >= 2 for c in candidates):
            errors.append((line, f"entity {name}: no header that names and describes it"))

    for label, line, driven in source.processes():
        counts["process"] += 1
        title = f"process {label or '(no label)'}"
        header = source.block_above(line)
        if not re.search(r"^--!?\s*Process:\s*\S", header, re.M):
            errors.append((line, f"{title}: no 'Process:' header directly above it"))
            continue
        if label and not has_word(label, header):
            errors.append((line, f"{title}: header does not contain the label"))
        match = re.search(r"^--!?\s*Drives:(.*(?:\n--!?\s{6,}\S.*)*)", header, re.M)
        if match is None:
            if driven:
                errors.append((line, f"{title}: no 'Drives:' line, it drives {', '.join(driven.values())}"))
            continue
        listed = {w.lower(): w for w in re.findall(r"\w+", re.sub(r"\([^)]*\)", "", match.group(1)))}
        missing = [text for key, text in driven.items() if key not in listed]
        extra = [text for key, text in listed.items() if key not in driven and key not in ("none", "n", "a")]
        if missing:
            errors.append((line, f"{title}: 'Drives:' does not list {', '.join(missing)}"))
        if extra:
            reviews.append((line, f"{title}: 'Drives:' lists {', '.join(extra)}, but no direct assignment was found"))

    for label, line, unit in source.instances():
        counts["instance"] += 1
        header = source.block_above(line)
        title = f"instance {label} ({unit})"
        if not re.search(r"^--!?\s*Instance:\s*\S", header, re.M):
            errors.append((line, f"{title}: no 'Instance:' header directly above it"))
        elif not (has_word(label, header) and has_word(unit, header)):
            errors.append((line, f"{title}: header must contain the label and the unit name"))
    return errors, reviews, counts


def compare(before_data, after_data, check_line_endings=True):
    """Everything except ordinary comments and white space must be identical."""
    errors, reviews = [], []
    before, after = Source(before_data), Source(after_data)
    old, new = code_only(before.tokens), code_only(after.tokens)
    for a, b in zip(old, new):
        same = " ".join(a.text.split()) == " ".join(b.text.split()) if a.kind == "comment" else a.text == b.text
        if a.kind != b.kind or not same:
            errors.append((b.line, f"CODE CHANGED: '{a.text}' (old line {a.line}) is now '{b.text}'"))
            break
    else:
        if len(old) != len(new):
            extra = (new if len(new) > len(old) else old)[min(len(old), len(new))]
            errors.append((extra.line, f"CODE CHANGED: added or removed from '{extra.text}' on"))

    if before_data.isascii() and not after_data.isascii():
        line = next(n for n, text in enumerate(after.lines, 1) if not text.isascii())
        errors.append((line, "non-ASCII character added to an ASCII file"))
    elif not before_data.isascii():
        def is_utf8(data):
            try:
                data.decode("utf-8")
                return True
            except UnicodeDecodeError:
                return False
        if is_utf8(before_data) != is_utf8(after_data):
            errors.append((1, "character encoding of the file changed"))
    if check_line_endings and (b"\r\n" in before_data) != (b"\r\n" in after_data):
        reviews.append((1, "line endings changed"))

    def words(text):
        return re.findall(r"\w+", text.lower())
    kept = " ".join(w for t in after.tokens if t.kind == "comment" for w in words(t.text))
    for token in before.tokens:
        text = " ".join(words(token.text)) if token.kind == "comment" else ""
        if text and text not in kept:
            reviews.append((token.line, f"original comment reworded or removed (old line): {token.text.strip()}"))
    return errors, reviews


def git_version(path, ref):
    result = subprocess.run(
        ["git", "-C", str(path.resolve().parent), "show", f"{ref}:./{path.name}"], capture_output=True
    )
    return result.stdout if result.returncode == 0 else None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="+")
    parser.add_argument("--against", default="HEAD", metavar="REF", help="git commit with the original files")
    parser.add_argument("--before", type=Path, metavar="DIR", help="directory with copies of the original files")
    parser.add_argument("--headers-only", action="store_true", help="do not compare with the original")
    args = parser.parse_args()

    # PowerShell does not expand wildcards
    paths = [Path(p) for pattern in args.files for p in (sorted(glob.glob(pattern, recursive=True)) or [pattern])]
    failed = False
    for path in paths:
        if not path.is_file():
            print(f"{path}: ERROR: file not found")
            failed = True
            continue
        data = path.read_bytes()
        errors, reviews, counts = check_headers(Source(data))
        if args.headers_only:
            state = "code comparison skipped on request"
        else:
            if args.before:
                original = args.before / path.name
                old = original.read_bytes() if original.is_file() else None
            else:
                old = git_version(path, args.against)
            if old is None:
                errors.append((1, "no original to compare with: use --before DIR, or --headers-only"))
                state = "code NOT compared"
            else:
                more_errors, more_reviews = compare(old, data, check_line_endings=args.before is not None)  # git converts them
                state = "CODE CHANGED" if any("CODE" in e[1] for e in more_errors) else "code unchanged"
                errors += more_errors
                reviews += more_reviews
        summary = ", ".join(f"{n} {kind}" for kind, n in counts.items())
        print(f"{path}: {'FAIL' if errors else 'OK'} ({summary}; {state})")
        for kind, items in (("ERROR", errors), ("REVIEW", reviews)):
            for line, message in sorted(items):
                print(f"  {kind} line {line}: {message}")
        failed |= bool(errors)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    main()
