--------------------------------------------------------------------------------
-- Entity: tick_gen
--
-- Produces a one-clock pulse every G_DIV clock cycles while enabled. Used as a
-- clock enable, so that slower logic can stay in the same clock domain.
--
-- Operation
--   A counter runs from 0 to G_DIV-1. tick is high in the last cycle of each
--   period. enable = '0' holds the counter at 0, so the first tick comes in the
--   G_DIV-th cycle after enable goes high, always with the same phase.
--
-- Clock and reset
--   clk, rising edge. rst is synchronous and active high.
--
-- Generics
--   G_DIV   period of tick in clk cycles. With 1, tick is high continuously.
--
-- Limits
--   tick is combinational from enable and the counter.
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;

entity tick_gen is
  generic (
    G_DIV : positive := 868
  );
  port (
    clk    : in  std_logic;
    rst    : in  std_logic;
    enable : in  std_logic;
    tick   : out std_logic
  );
end entity tick_gen;

architecture rtl of tick_gen is
  signal cnt : natural range 0 to G_DIV - 1 := 0;
begin

  tick <= '1' when enable = '1' and cnt = G_DIV - 1 else '0';

  ------------------------------------------------------------------------------
  -- Process: period counter  (clocked by clk, synchronous reset)
  --
  -- Counts clk cycles within one tick period. Restarts at the end of a period and
  -- stays at 0 while disabled, which gives the fixed phase described above.
  --
  -- Drives: cnt
  ------------------------------------------------------------------------------
  process (clk)
  begin
    if rising_edge(clk) then
      if rst = '1' or enable = '0' or cnt = G_DIV - 1 then
        cnt <= 0;
      else
        cnt <= cnt + 1;
      end if;
    end if;
  end process;

end architecture rtl;
