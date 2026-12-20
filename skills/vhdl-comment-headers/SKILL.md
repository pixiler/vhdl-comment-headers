---
name: vhdl-comment-headers
description: Add or update explanatory comment headers in VHDL code for entities, processes and component/entity instantiations, without changing the code, so that a reader can understand the design from the comments. Use whenever the user asks to comment, document, explain in comments, annotate or add headers to VHDL files, or asks to make VHDL code readable for others.
license: MIT
---

# VHDL comment headers

Goal: someone who has never seen the design reads only the comments and knows what each
module does, how its parts work together, and why it is built this way.

## Hard rules

1. **Change comments only.** No renaming, labels, re-indentation, reordering or bug
   fixes, not even obvious ones. `scripts/check_headers.py` proves this.
2. **Write only what the code or the documentation shows.** Trace it before you state it.
   Never invent an author, date, revision, clock frequency, protocol or requirement. If
   the purpose of something is unclear, ask, or list it in the report. A wrong comment
   is worse than none.
3. **Never document a bug as if it were intended.** If the code and its comments, names
   or specification disagree, leave the code alone and report it.
4. **Keep what is already there.** Existing comments often hold reasons that cannot be
   recovered from the code. Move them into a header if they fit, but do not lose them.
   A good existing header stays; add only what is missing.
5. **Leave tool comments untouched and in place**: `-- synthesis translate_off`,
   `-- coverage off`, `-- vunit:`, `-- psl`, `-- vsg_off`, licence texts.
6. **Match the file.** Use the language of its existing comments (ask if there are none
   and it is not clear). Keep the labels `Entity:`, `Process:`, `Instance:`, `Drives:`
   in English, because the checker looks for them. If a file is pure ASCII, stay ASCII,
   also in languages with accents: some FPGA tools handle other characters badly.
7. Do not touch generated files, vendor IP or third-party code unless asked.

## Workflow

### 1. Save the starting point
Run `git status`. If the files are committed and unmodified, git has the original.
Otherwise copy them to a temporary directory for use with `--before`.

### 2. Understand, bottom-up
- Read the packages and the lowest-level modules first, then the modules using them.
- For every process find: clock and reset, what it decides, which signals it drives, and
  who uses those signals.
- For every instance find: its role in *this* design, where its inputs come from, where
  its outputs go, and why its generics have these values.
- Work out latency and handshake behaviour by counting registers, not by guessing.

### 3. Write the headers
Follow `references/header-format.md`. Compare `examples/before/` with `examples/after/`
for the expected level of detail. Comment in this order: processes and instances first,
the entity header last, because it summarises them.

Required:
- one header per entity, at the top of the file or directly above the entity
- one `Process:` header directly above every process
- one `Instance:` header directly above every instantiation

### 4. Check
The script is in the directory of this skill. Give it the changed files:

    python <skill>/scripts/check_headers.py rtl/*.vhd
    python <skill>/scripts/check_headers.py rtl/*.vhd --before <copies>

- `ERROR`: fix it and run again until there is none. After `CODE CHANGED`, restore the
  code at that line; never argue that the change is harmless.
- `REVIEW`: an original comment was reworded or removed, or `Drives:` lists a signal
  without a direct assignment. Make sure that no information was lost.

The script cannot tell whether the text is true. Therefore read each header once more
next to its code and check every number, polarity, signal name and cause.

### 5. Report
List: files changed, the checker result, suspected bugs or contradictions (file:line),
and anything you could not determine.

## What makes a comment useful

Explain purpose, reasons and behaviour over time. Do not read the code aloud.

| Do not write | Write |
|---|---|
| Increments cnt by 1 | Counts clk cycles within one bit time |
| Process for the FSM | Sends one command frame: select, shift, hold, then a gap |
| If rst is 1, resets the signals | Reset aborts a running frame and returns txd to idle |
| Instantiates the FIFO | Absorbs bursts from the ADC while the DMA is stalled |
| Two registers for sdi | Two-stage synchroniser: sdi comes from another clock domain |

- Put the most important sentence first. It must make sense on its own.
- Say why for everything surprising: an extra cycle, a magic number, an unusual order.
- Give units and polarity: cycles, ns, bytes, active low, LSB first.
- Size follows complexity: a simple register needs two lines, a state machine needs its
  states listed. Do not fill in sections that have nothing to say.
- State each fact once, where it belongs. Headers that repeat each other go out of date.
- Do not add comments inside processes unless the user asks, or a header would need more
  than about 25 lines to explain the process.
