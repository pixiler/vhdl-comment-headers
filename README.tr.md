# vhdl-comment-headers

VHDL entity, process ve instance'larına açıklayıcı yorum başlıkları yazdıran bir ajan
skill'i. Amaç, kodu ilk kez gören birinin tasarımı yorumları okuyarak anlaması. Bir
betik, kodun kendisinin değişmediğini doğrular.

Claude Code, OpenCode ve `SKILL.md` okuyan diğer ajanlarla kullanılabilir.

[English](README.md) | Türkçe

## Örnek

```vhdl
  ------------------------------------------------------------------------------
  -- Process: p_shift  (clk ile saatli, senkron reset)
  --
  -- Bir bayt kabul eder ve cerceveyi LSB once olacak sekilde txd'den gonderir.
  --
  -- Drives: busy, shreg, bit_cnt
  ------------------------------------------------------------------------------
  p_shift : process (clk)
```

Tam bir modülün [önceki](skills/vhdl-comment-headers/examples/before/uart_tx.vhd) ve
[sonraki](skills/vhdl-comment-headers/examples/after/uart_tx.vhd) hali.

## Ajana ne yaptırır?

- Kodu satır satır tekrar etmek yerine amacı, nedeni ve zamanlamayı açıklatır.
- Mevcut yorumları, dosyanın dilini ve araç pragmalarını korutur.
- Bilgi uydurtmaz; kod ile yorum çelişiyorsa raporlatır.
- Denetim betiğini çalıştırtıp bütün hataları düzelttirir.

`Process:`, `Instance:` ve `Drives:` gibi etiketler İngilizce kalır, çünkü betik bunları
arar. Açıklamalar dosyanın dilinde yazılır.

## Denetim betiği

`check_headers.py` için yalnızca Python 3.8 veya üstü gerekir. Ajan olmadan da çalışır.

```
python check_headers.py rtl/*.vhd                  git HEAD ile karşılaştırır
python check_headers.py rtl/*.vhd --before KLASOR  klasördeki kopyalarla karşılaştırır
python check_headers.py rtl/*.vhd --headers-only   yalnızca eksik başlıkları arar
```

Betik bir yorumun doğru olup olmadığını anlayamaz. Metni kod gibi gözden geçir.

## Kurulum

**Claude Code:**

```
/plugin marketplace add pixiler/vhdl-comment-headers
/plugin install vhdl-comment-headers@vhdl-comment-skills
```

**OpenCode:** `skills/vhdl-comment-headers` klasörünü `~/.config/opencode/skills/` altına
kopyala. Model skill'i kendiliğinden yüklemezse [AGENTS.example.md](AGENTS.example.md)
içeriğini `~/.config/opencode/AGENTS.md` dosyasına ekle.

## Kullanım

> rtl/ klasöründeki dosyalara yorum başlıkları ekle.

## Lisans

[MIT](LICENSE)
