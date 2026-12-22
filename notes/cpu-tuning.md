# CPU & BIOS Tuning for the AI Box

The other half of the [GPU note](gpu-tuning.html): same box, CPU side. The goal is full turbo behaviour for daily use and llama.cpp, but a capped package wattage and temperature under sustained AI load. Everything below is what this box actually runs: ROG Strix Z690, 12th-gen i7 (8 P-cores + 4 E-cores), DDR5-6000.

## BIOS settings

Ai Tweaker unless noted:

| Setting | Value | Why |
|---|---|---|
| ASUS MultiCore Enhancement | Disabled — Enforce All Limits | MCE unlocks the power limits to 4095 W by default; the extra wattage buys almost nothing |
| PL1 / PL2 | 60 W / 60 W | This box's pick: near-silent and cool; the prefill tax is small — see the ladder |
| Ai Overclock Tuner | XMP I (DDR5-6000) | ASUS-tuned sub-timings; XMP II is the stick's raw profile — benchmarks only |
| Memory Controller : DRAM Frequency Ratio | **Auto** | At 6000 the board forces Gear 2 (1:2) itself — see traps |
| CPU Core Voltage Offset | −0.050 V (Offset mode, minus) | Step to −0.075 only if the box stays stable |
| CPU Load-line Calibration | Level 4 | Flat rail under load; keeps the offset honest |
| CPU C-States / Package C State Limit | Enabled / C10 | Deep idle states; idle package power lands at 5–15 W |
| Q-Fan (F6) | PWM for 4-pin, DC for 3-pin; AIO pump header full speed | Mode must match the connector, not preference |

Why the memory settings matter here: llama.cpp decode streams weights from RAM every token, so XMP I (4800 → 6000, roughly 76 → 96 GB/s) moves tokens/s more than any setting on this page. The CPU-side server flags and their full rationale live in the [AI guide](../guides/ai/local-hosting.md).

Nothing to disable for ABT or Thermal Velocity Boost: ABT is an i9 feature. A 12th-gen i7 rides Turbo Boost Max 3.0, which the limits above already tame.

Escape hatch: BIOS → **Load Optimized Defaults** wipes every offset and limit back to stock.

## Traps

- **Touching the DRAM ratio by hand drops XMP.** Set the gear/ratio manually after XMP and the board treats the profile as modified and falls back to DDR5-4800 (reads as 2400 MHz in BIOS). Leave the ratio on Auto.
- **Gear 2 is not a compromise here.** 12th-gen memory controllers top out around 1800–2000 MHz, so 6000 MT/s in Gear 1 (1:1) is impossible. 1:2 is the native mode, and it lowers System Agent voltage as a side effect.
- **Verify the ratio in Windows, not BIOS.** Task Manager → Memory should read 6000 MHz; CPU-Z → Memory with DRAM frequency 3000 MHz and controller 1500 MHz confirms Gear 2.
- **Don't set every fan header to PWM.** A 3-pin fan on a PWM header gets constant 12 V and ignores the curve — pinned at 100%. Q-Fan Tuning detects the connector for you.

## The wattage ladder

| PL1 / PL2 | Sustained temp | What it costs |
|---|---|---|
| 60 W (this box) | ~55 °C | Prefill 15–25% slower than 125 W; decode loses ~1–1.5 tok/s; all-core clocks ~0.8–1.2 GHz below — accepted: the speeds hold up in practice |
| 80 W | ~64 °C | ~95% of 125 W performance — the step back up if prefill ever matters more |
| 125 W | ~75 °C | Stock ceiling; full prefill speed |

The last ~10% of clock speed costs a disproportionate amount of wattage, and because decode is bandwidth-bound most of the cut lands on prefill, not token generation. This box settled at 60 W: the prefill tax is real but small in practice, and the thermals buy a near-silent long-run machine.

## Verify

Verified on this box — all four reads confirmed. Re-run them after any BIOS change.

- [x] Task Manager reads 6000 MHz, and CPU-Z shows controller 1500 MHz (Gear 2).
- [x] HWiNFO idle package power 5–15 W — proves C-states and C10 are live.
- [x] Long llama.cpp run: package power caps at PL, temps hold in the mid-50s °C band, no crashes.
- [x] No all-core crash at the chosen offset (crash → back one step: −0.075 → −0.050, re-run).

## Sibling

- [GPU Power Cap & Undervolt](gpu-tuning.html) — the GPU half of the same box
- [Local AI Model Hosting](../guides/ai/local-hosting.md) — the server command these flags belong to