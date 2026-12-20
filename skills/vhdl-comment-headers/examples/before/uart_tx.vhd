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
