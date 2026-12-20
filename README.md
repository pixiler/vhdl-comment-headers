# vhdl-comment-headers

An agent skill that adds explanatory comment headers to VHDL entities, processes and
instances, so that a reader can understand the design from its comments. A script
verifies that the code itself did not change.

Works with Claude Code, OpenCode and other agents that read `SKILL.md` files.

English | [Türkçe](README.tr.md)

## Example

```vhdl
  ------------------------------------------------------------------------------
  -- Process: p_shift  (clocked by clk, synchronous reset)
  --
  -- Accepts a byte and shifts the frame out on txd, LSB first.
  --
  -- How:    shreg holds stop bit, data and start bit. txd is its lowest bit, so the
  --         frame needs no state machine: busy and bit_cnt are the whole state.
  --         Ones are shifted in, which leaves txd at the idle level at the end.
  -- Drives: busy, shreg, bit_cnt
  ------------------------------------------------------------------------------
  p_shift : process (clk)
```

See a whole module [before](skills/vhdl-comment-headers/examples/before/uart_tx.vhd) and
[after](skills/vhdl-comment-headers/examples/after/uart_tx.vhd).

## What the agent is told to do

- Explain purpose, reasons and timing instead of reading the code aloud.
- Keep existing comments, the language of the file and tool pragmas.
- Never invent facts, and report contradictions between code and comments.
- Run the checker and fix every error.

## Checker

`check_headers.py` needs only Python 3.8 or later. It can also be used without an agent.

```
python check_headers.py rtl/*.vhd                  compare with git HEAD
python check_headers.py rtl/*.vhd --before DIR     compare with copies in DIR
python check_headers.py rtl/*.vhd --headers-only   only look for missing headers
```

It reports:
- any difference in the code, ignoring ordinary comments and white space
- entities, processes and instances without a header
- signals that a process assigns but its `Drives:` line does not list
- original comments that were reworded or removed

It cannot judge whether a comment is true. Review the text as you would review code.

## Install

### Claude Code

```
/plugin marketplace add pixiler/vhdl-comment-headers
/plugin install vhdl-comment-headers@vhdl-comment-skills
```

Or copy `skills/vhdl-comment-headers` to `~/.claude/skills/`.

### OpenCode

Copy `skills/vhdl-comment-headers` to `~/.config/opencode/skills/`.

Some models do not load skills on their own. If that happens, add the contents of
[AGENTS.example.md](AGENTS.example.md) to `~/.config/opencode/AGENTS.md`.

## Use

> Add comment headers to the files in rtl/.

## Related

[vhdl-vunit-testbench](https://github.com/pixiler/vhdl-vunit-testbench) is a skill for
VHDL testbenches with code and functional coverage.

The header format was written for this skill after looking at the styles of
[NEORV32](https://github.com/stnolting/neorv32),
[Open Logic](https://github.com/open-logic/open-logic) and
[hdl-modules](https://github.com/hdl-modules/hdl-modules). Headers can also be written
with `--!` for [Doxygen](https://www.doxygen.nl/manual/docblocks.html) and
[TerosHDL](https://github.com/TerosTechnology/vscode-terosHDL).

## License

[MIT](LICENSE)
