# Header format

Rules of 80 characters at file level, indented with the code inside an architecture.
Leave out every section that does not apply. If the project already has its own header
style, keep that style and only make sure the labels below are present.

## Entity

At the top of the file, above the `library` clauses. Below a licence text, if there is
one.

```vhdl
--------------------------------------------------------------------------------
-- Entity: spi_master
--
-- One or two sentences: what it does, and where it is used.
--
-- Operation
--   How the parts work together, in the order in which data moves. Name the
--   processes and instances, so that this works as a map of the architecture.
--   A small ASCII diagram helps when there are three parts or more.
--
-- Interfaces
--   cmd_*    command input, valid/ready handshake
--   spi_*    SPI pins, mode 0, MSB first
--
-- Clock and reset
--   Clock domains, crossings, reset polarity and type, and what reset aborts.
--
-- Generics
--   G_DIV    meaning, unit, allowed values and what they cause
--
-- Timing
--   Latency, throughput, minimum gaps.
--
-- Limits
--   What it does not do, or what the user must guarantee.
--------------------------------------------------------------------------------
```

- Group ports by interface. Do not list every port: explain the ones whose name does
  not say enough.
- Only include a register map, frame format or state list if this module defines it.
- No author, date or revision history unless the project already does that. Git has it.
- An entity without architecture details (a wrapper or a top level) mainly needs
  Operation: which blocks there are and what flows between them.

## Process

Directly above the process, or above its label. No blank line in between.

```vhdl
  ------------------------------------------------------------------------------
  -- Process: p_shift  (clocked by clk, synchronous reset)
  --
  -- What it is responsible for, in one sentence.
  --
  -- How:    the method, if it is not obvious. For a state machine list the states:
  --           ST_IDLE    waits for a command
  --           ST_SHIFT   sends cmd_len bytes, leaves after the last falling edge
  -- Note:   reasons, traps, and conditions that other code relies on.
  -- Drives: busy, shreg, bit_cnt
  ------------------------------------------------------------------------------
```

- Process without a label: use a short descriptive name, such as
  `-- Process: period counter  (...)`. Do not add a label to the code.
- Kind, in parentheses: `clocked by clk, synchronous reset`, `clocked by clk, no reset`,
  `combinational`, or `simulation only`.
- `Drives:` is required when the process assigns signals. List every signal it assigns,
  by name, separated by commas. Continue long lists on the next line, aligned with the
  first name. Explanations may be added in parentheses. Variables do not belong here.

## Instance

Directly above the label.

```vhdl
  ------------------------------------------------------------------------------
  -- Instance: u_rx_fifo  (olo_base_fifo_sync)
  --
  -- Its role in this design, not what such a module does in general.
  --
  -- In:     samples from u_adc, at most one per 4 cycles
  -- Out:    read by p_packetizer
  -- Config: Depth_g = 512 holds two packets, so one can be sent while the next arrives
  ------------------------------------------------------------------------------
```

- The label and the name of the instantiated unit are both required.
- `In`, `Out` and `Config` only where the port map does not make it clear.
- Instance inside `for ... generate`: say what one iteration stands for, for example
  `one per SPI bus`.
- Ports that are tied off or left `open`: say why.

## Doxygen and TerosHDL

Both read comments that start with `--!`. If the project uses one of them, or the user
asks for it, write `--!` instead of `--` in headers. The checker accepts both. Doxygen
needs such a comment directly in front of the item it describes, so then place the
entity header directly above `entity`, not above the `library` clauses.
