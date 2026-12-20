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
