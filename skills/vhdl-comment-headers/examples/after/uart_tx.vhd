--------------------------------------------------------------------------------
-- Entity: uart_tx
--
-- UART transmitter. Sends one byte per handshake as 8N1: start bit, 8 data bits
-- (LSB first), one stop bit.
--
-- Operation
--   tx_data --> shreg (10 bit frame) --> txd
--                 ^
--   u_tick -------+  one shift per bit time
--
--   1. A byte is accepted when tx_valid and tx_ready are both '1'.
--   2. p_shift loads the whole frame. The start bit is on txd in the next cycle.
--   3. u_tick marks the end of each bit, and p_shift moves to the next one.
--   4. After 10 bits busy is cleared and tx_ready goes high again.
--
-- Interfaces
--   tx_*    byte input, valid/ready handshake
--   txd     serial output, idle level '1'
--
-- Clock and reset
--   clk, rising edge. rst is synchronous and active high. A reset during a frame
--   aborts it and returns txd to idle.
--
-- Generics
--   G_CLKS_PER_BIT   f_clk / baud rate. 868 gives 115200 baud at 100 MHz.
--
-- Timing
--   tx_ready is low for 10 * G_CLKS_PER_BIT cycles per byte. One extra idle cycle
--   separates back-to-back bytes.
--------------------------------------------------------------------------------
library ieee;
use ieee.std_logic_1164.all;

entity uart_tx is
  generic (
    G_CLKS_PER_BIT : positive := 868
  );
  port (
    clk      : in  std_logic;
    rst      : in  std_logic;
    tx_valid : in  std_logic;
    tx_ready : out std_logic;
    tx_data  : in  std_logic_vector(7 downto 0);
    txd      : out std_logic
  );
end entity uart_tx;

architecture rtl of uart_tx is
  signal busy    : std_logic := '0';
  signal tick    : std_logic;
  signal shreg   : std_logic_vector(9 downto 0) := (others => '1');
  signal bit_cnt : natural range 0 to 9 := 0;
begin

  tx_ready <= not busy;
  txd      <= shreg(0);

  ------------------------------------------------------------------------------
  -- Instance: u_tick  (tick_gen)
  --
  -- Bit-time generator. Enabled by busy, so each frame starts with a full-length
  -- start bit instead of joining a free-running tick at a random phase.
  ------------------------------------------------------------------------------
  u_tick : entity work.tick_gen
    generic map (
      G_DIV => G_CLKS_PER_BIT
    )
    port map (
      clk    => clk,
      rst    => rst,
      enable => busy,
      tick   => tick
    );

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
  begin
    if rising_edge(clk) then
      if rst = '1' then
        busy    <= '0';
        shreg   <= (others => '1');
        bit_cnt <= 0;
      elsif busy = '0' then
        if tx_valid = '1' then
          shreg   <= '1' & tx_data & '0';
          bit_cnt <= 0;
          busy    <= '1';
        end if;
      elsif tick = '1' then
        shreg <= '1' & shreg(9 downto 1);  -- shift in idle level
        if bit_cnt = 9 then
          busy <= '0';
        else
          bit_cnt <= bit_cnt + 1;
        end if;
      end if;
    end if;
  end process p_shift;

end architecture rtl;
