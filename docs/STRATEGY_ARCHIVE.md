# XAUUSD Strategy Reference & Backtest Archive

Tài liệu lưu trữ cấu hình chiến lược đang chạy thực tế trên bot và toàn bộ các mode/biến thể đã backtest đối chứng trên dữ liệu **Capital.com `GOLD`** (`$100` vốn đầu, spread `$0.50`, lot `0.01–0.10`, Exness `contract_size=100`, bộ lọc tin USD tuần này & Smart SL Manager) để dễ tra cứu lại về sau.

---

## 1. Cấu hình đang chạy (`STRATEGY_MODES=ict_intraday,m15_intraday`)

| Mode | Khung vào | Logic cốt lõi | Lọc khung lớn | Giờ giao dịch (UTC / VN) | SL / TP |
| :--- | :---: | :--- | :---: | :---: | :--- |
| **`ict_intraday`** | `M5` | Quét thanh khoản **Asia H/L (`00–07 UTC`) / Swing H/L** → nến xung lực `>= 0.4×ATR` tạo **MSS + Fair Value Gap (FVG)** | `H1 EMA 20/50` | Killzones `07–10` & `13–16 UTC` (`14–17` & `20–23 VN`) | SL sau điểm quét (`0.8–2.5×ATR`), `RR 1:2.0` |
| **`m15_intraday`** | `M15` | `EMA 20/50` + `ADX >= 18` + hồi về `EMA 20` (5 nến) + `RSI` + `MACD` | `H1 EMA 20/50` | `07–10` & `13–16 UTC` (`14–17` & `20–23 VN`) | `SL = 1.0×ATR`, `RR 1:2.0` |

- **Quản lý lệnh thông minh (`evaluate_trade_management`):**
  - Cả 2 mode gợi ý dời SL hòa vốn (`+50% TP`, đệm `+$0.50`) và khóa lời (`+75% TP` → khóa `+45% TP`) khi nến hụt lực.
  - Cả `ict_intraday` lẫn `m15_intraday` đều **bỏ cảnh báo cắt sớm (`close_now`)** để tránh cắt non các lệnh pullback/retest (`enable_early_exit_close_now=False`).
- **Hiệu quả backtest ngắn hạn trước nâng cấp `C1`:**
  - **33 ngày (`24/10 – 26/11`):** `36` lệnh (`22W / 14L`), **WR `61.1%`**, MaxDD `$57.30`, **`$186.49` (`+$86.49`)**
  - **Tuần `16/11 – 21/11`:** `16` lệnh (`11W / 5L`), **WR `68.8%`**, MaxDD `$36.75`, **`$148.03` (`+$48.03`)**
  - **Tuần `23/11 – 26/11` (có tin USD):** `4` lệnh (`2W / 2L`), **WR `50.0%`**, MaxDD `$21.55`, **`$122.47` (`+$22.47`)**

---

## 2. Các Mode cũ đã dọn khỏi `STRATEGY_PRESETS` (tham số lưu trữ)

### A. `m5_scalp` *(đã thay bằng `ict_intraday`)*
- **Tham số từng dùng:** `timeframe="M5"`, `ema_fast=50`, `ema_slow=200`, `adx_min=15.0`, `sl_atr_mult=1.2`, `rr_ratio=1.7`, `use_session_filter=True` (`07–17 UTC`), `htf_timeframe="H1"`, `htf_ema_fast=20`, `htf_ema_slow=50`.
- **Kết quả đối chứng với `m15_intraday`:**
  - Bản `m5_scalp` (`ADX=0`, không lọc `H1`) chạy 33 ngày: `57` lệnh, WR `45.6%`, MaxDD `$90.91`, `$81.52` (`-$18.48`).
  - Bản `m5_scalp` thêm `ADX>=15 + H1`: `31` lệnh, WR `48.4%`, MaxDD `$40.81`, `$105.66` (`+$5.66`).
  - Khi chạy cặp `m5_scalp + m15_intraday` (lọc `H1`, dịch SL/TP theo spread): 33 ngày đạt `32` lệnh (`16W/16L`), WR `50.0%`, MaxDD `$31.28`, `+$29.14` — kém xa `ict_intraday + m15_intraday` (`+$86.49`, WR `61.1%`).

### B. `h1_swing`
- **Tham số:** `timeframe="H1"`, `ema_fast=50`, `ema_slow=200`, `adx_min=0.0`, `sl_atr_mult=2.5`, `rr_ratio=2.5`, `use_session_filter=True`.
- **Lý do bỏ:** Quá ít tín hiệu (`0` lệnh trong ~`65` ngày dữ liệu `H1` gần nhất trên Capital.com).

### C. `m15_active`
- **Tham số:** `timeframe="M15"`, `ema_fast=20`, `ema_slow=50`, `adx_min=18.0`, `sl_atr_mult=2.5`, `rr_ratio=2.0`, `use_session_filter=False` (chạy 24h).
- **Lý do bỏ:** Không lọc phiên nên dễ dính quét spread rạng sáng; đã thay bằng `m15_intraday` (`07–17 UTC`, `SL=1.0×ATR`, lọc `H1`).

---

## 3. Các biến thể ICT / SMC khác đã thử nghiệm (dữ liệu `24/10 – 26/11`)

| Biến thể | 33 ngày (`24/10–26/11`) | Tuần `16/11–21/11` | Tuần `23/11–26/11` | Ghi chú / Lý do không bật |
| :--- | :--- | :--- | :--- | :--- |
| **`ICT (FVG-Retest) + M15`** | `32` lệnh · WR `59.4%` · MaxDD `$60.08` · `+$93.14` | `13` lệnh · WR `76.9%` · `+$85.88` | `6` lệnh · WR `33.3%` · `-$0.67` | Dễ lỡ sóng chạy thẳng hoặc hồi lấp FVG rồi gãy (`-$11.16` ngày 26/11). |
| **`ICT (MSS+FVG) + ICT (FVG-Retest)` (`max_open=2`)** | `60` lệnh · WR `61.7%` · **MaxDD `$107.27`** · `+$193.87` | `27` lệnh · WR `77.8%` · `+$192.88` | `4` lệnh · WR `0.0%` · **`-$50.04`** | Nhồi 2 lệnh trùng 1 cú sweep/FVG → gặp tuần giật tụt nửa tài khoản `$100 → $49.96`. |
| **`ICT (MSS+FVG) + ICT (FVG-Retest)` (`max_open=1`)** | `39` lệnh · WR `53.8%` · MaxDD `$76.99` · `+$94.97` | `16` lệnh · WR `75.0%` · `+$58.91` | `5` lệnh · WR `0.0%` · **`-$52.40`** | Bị `MSS+FVG` chiếm slot lúc thắng và `Retest` vào bồi sau khi bị SL. |
| **SMC `M5`: `BOS+OB+PD + H1` (`07–17`)** | `19` lệnh · WR `52.6%` · MaxDD `$31.01` · `+$16.37` | `7` lệnh · WR `57.1%` · `+$19.72` | `3` lệnh · WR `33.3%` · `-$4.11` | Order Block dễ bị vàng quét râu xuyên qua trước khi chạy. |
| **SMC `M5`: `BOS+OB+IDM+PD + H1` (`07–17`)** | `5` lệnh · WR `40.0%` · MaxDD `$16.10` · `-$8.32` | `3` lệnh · WR `33.3%` · `-$0.44` | `0` lệnh (`$0`) | Thêm Inducement (IDM) khiến kèo quá hiếm (`5` lệnh/tháng) và vẫn âm. |
| **SMC `M5`: `BOS+OB+PD` (không `H1`)** | `33` lệnh · WR `33.3%` · MaxDD `$77.07` · `-$70.88` | `11` lệnh · WR `36.4%` · `-$8.93` | `6` lệnh · WR `33.3%` · `-$14.48` | Ngược xu hướng lớn nên gãy liên tục. |
| **SMC `M5`: `BOS+OB+PD + H1` (`24h`)** | `44` lệnh · WR `59.1%` · **MaxDD `$214.92`** · `+$430.94` | `11` lệnh · WR `72.7%` · `+$85.44` | `5` lệnh · WR `20.0%` · `-$23.80` | MaxDD quá lớn (`$214.92`), tuần gần nhất WR `20%`, chạy rạng sáng thực tế bị giãn spread. |
| **SMC `M15`: `BOS+OB+PD + H1` (`07–17`)** | `8` lệnh · WR `50.0%` · MaxDD `$28.55` · `+$39.19` | `2` lệnh · WR `50.0%` · `+$27.82` | `0` lệnh (`$0`) | Tần suất kèo rất thưa. |

---

## 4. Nghiên cứu `M15 ICT` (`MSS+FVG` & `FVG-Retest` trên khung `M15`)

- **Dữ liệu kiểm tra (Capital.com `GOLD`):** `M5=7999`, `M15=3999` (`28/09 – 26/11 21:00 VN`), `H1=1821`, `spread=$0.50`, vốn đầu `$100`.
- **Chạy độc lập `52` ngày (`05/10 – 26/11 VN`):** Toàn bộ 5 biến thể đều âm (`-$28.11` đến `-$51.58`):
  - `MSS+FVG + Asia+PD + H1 (07–17)`: `8` lệnh (`2W/6L`, WR `25.0%`), MaxDD `$78.23`, **`-$51.58`**.
  - `MSS+FVG + Asia+PD + H1 (KZ)`: `13` lệnh (`6W/7L`, WR `46.2%`), MaxDD `$63.11`, **`-$28.11`**.
  - `MSS+FVG + Asia only + H1 (07–17)`: `8` lệnh (`2W/6L`, WR `25.0%`), MaxDD `$78.23`, **`-$51.58`**.
  - `MSS+FVG + Asia+PD (No H1, 07–17)`: `11` lệnh (`4W/7L`, WR `36.4%`), MaxDD `$50.65`, **`-$50.65`**.
  - `FVG-Retest + Asia+PD + H1 (07–17)`: `7` lệnh (`2W/5L`, WR `28.6%`), MaxDD `$57.37`, **`-$45.40`**.
- **So sánh ghép cặp (`33 ngày` / `16–21/11` / `23–26/11` trên cùng bộ chạy đối chứng):**
  - `Current (ICT_M5 + M15_INTRADAY PB)`: `45` lệnh (WR `57.8%`, DD `$68.33`, **`+$147.96`**) | `19` lệnh (`+$93.52`) | `4` lệnh (`+$22.47`).
  - `ICT_M5 + M15_ICT`: `32` lệnh (WR `53.1%`, DD `$67.01`, **`-$44.06`**) | `16` lệnh (`-$12.61`) | `3` lệnh (`-$35.09`).
  - `ICT_M5 + M15_ICT + M15_INTRADAY` (cả 3): `56` lệnh (WR `58.9%`, **DD `$82.30`**, `+$220.41`) | `23` lệnh (`+$162.06`) | `4` lệnh (WR `25.0%`, **`-$17.63`**).
  - `M15_ICT only`: `11` lệnh (WR `45.5%`, DD `$48.97`, **`-$37.29`**) | `2` lệnh (`-$15.67`) | `1` lệnh (`-$13.54`).
  - `M15_ICT + M15_INTRADAY PB`: `15` lệnh (WR `46.7%`, DD `$53.36`, **`-$30.72`**) | `8` lệnh (`+$107.74`) | `2` lệnh (`+$3.92`).
- **Kết luận giữ nguyên `ict_intraday,m15_intraday`:** Chờ `3` nến `M15` (`45 phút`) mới xác nhận `MSS+FVG` làm SL cấu trúc bị đẩy rộng (`$10.66–$18.95`/lệnh thua) và hụt các nhịp quét nhanh phiên London/NY, nên không thêm `m15_ict` vào bot.

---

## 5. Backtest dài hạn ~3 năm (`04/01/2024 – 02/12/2026`) & Nâng cấp `C1`

- **Dữ liệu tối đa trên Capital.com `GOLD`:** `M5=207,045` (`02/01/2024 – 02/12/2026`), `M15=69,068`, `H1=18,881`, `H4=5,532`, `spread=$0.50`.
- **So sánh `0. Baseline` vs `C1` (`H1 20/50`, chỉ đánh `07–10` & `13–16 UTC`, tắt `close_now` trên `m15_intraday`, `RR=2.0`) vs các cấu hình `H4` (`C4/C5/C6`):**
  - `0. Baseline` (`Fixed 0.01 lot`, `$1,000`): `1,756` lệnh, WR `44.8%`, PF `1.04`, DD `$432.00` (`30.6%`), **`+$293.64`** (`2024-H2` âm `-$13.74`; trên `$500 Risk 2%` tụt còn `$177.34`).
  - **`C1` (`Fixed 0.01 lot`, `$1,000`):** `1,418` lệnh (`330 TP / 152 BE / 936 SL`), WR `47.5%`, **PF `1.11`**, DD `$421.94` (`28.0%`), **`+$735.70`** *(dương cả `3/3` năm và `6/6` nửa-năm: `2024-H1 +$203.32`, `2024-H2 +$31.26`, `2025-H1 +$0.13`, `2025-H2 +$85.10`, `2026-H1 +$216.96`, `2026-H2 +$198.93`)*. Trên **`$500 Risk 2%`**: **`$1,550.79` (`+210%`, DD `38.6%`)**.
  - Các biến thể `H4` (`C4/C5/C6`) chỉ đẹp ở `2026-H2` (`+$175–$208`), nhưng gãy nặng ở `2024-H2` (`-$90` đến `-$113`), `2025-H1` (`-$18` đến `-$43`) và `2026-H1` (`-$172` đến `-$203`), và cháy tài khoản `$100` (`Fixed 0.01`).
- **Lưu ý vốn:** Với SL tự nhiên của `XAUUSD` (`$10–$25` ở `0.01` lot) và `DD ~$422` trên `0.01` lot qua gần 3 năm, vốn `$100` (`Risk 10%`) rất dễ bị chặn lot sớm; mức vốn phù hợp cho tài khoản Standard là từ `~$500` (`Risk 2%`), hoặc dùng tài khoản Cent nếu vốn nhỏ.
