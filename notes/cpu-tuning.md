# CPU & BIOS Tuning for the AI Box

The other half of the [GPU note](gpu-tuning.html): same box, CPU side. The goal is full turbo behaviour for daily use and llama.cpp, but a capped package wattage and temperature under sustained AI load. Everything below is what this box actually runs: ROG Strix Z690, 12th-gen i7 (8 P-cores + 4 E-cores), DDR5-6000.

## BIOS settings

Ai Tweaker unless noted:

| Setting | Value | Why |
|---|---|---|
| ASUS MultiCore Enhancement | Disabled — Enforce All Limits | MCE unlocks the power limits to 4095 W by default; the extra wattage buys almost nothing |
| PL1 / PL2 | 125 W / 125 W | Caps sustained load; a higher PL2 (190 W) only buys burst responsiveness |
| Ai Overclock Tuner | XMP I (DDR5-6000) | ASUS-tuned sub-timings; XMP II is the stick's raw profile — benchmarks only |
| Memory Controller : DRAM Frequency Ratio | **Auto** | At 6000 the board forces Gear 2 (1:2) itself — see traps |
| CPU Core Voltage Offset | −0.050 V (Offset mode, minus) | Step to −0.075 only if the box stays stable |
| CPU Load-line Calibration | Level 4 | Flat rail under load; keeps the offset honest |
| CPU C-States / Package C State Limit | Enabled / C10 | Deep idle states; idle package power lands at 5–15 W |
| Q-Fan (F6) | PWM for 4-pin, DC for 3-pin; AIO pump header full speed | Mode must match the connector, not preference |

Nothing to disable for ABT or Thermal Velocity Boost: ABT is an i9 feature. A 12th-gen i7 rides Turbo Boost Max 3.0, which the limits above already tame.

Escape hatch: BIOS → **Load Optimized Defaults** wipes every offset and limit back to stock.

## Traps

- **Touching the DRAM ratio by hand drops XMP.** Set the gear/ratio manually after XMP and the board treats the profile as modified and falls back to DDR5-4800 (reads as 2400 MHz in BIOS). Leave the ratio on Auto.
- **Gear 2 is not a compromise here.** 12th-gen memory controllers top out around 1800–2000 MHz, so 6000 MT/s in Gear 1 (1:1) is impossible. 1:2 is the native mode, and it lowers System Agent voltage as a side effect.
- **Verify the ratio in Windows, not BIOS.** Task Manager → Memory should read 6000 MHz; CPU-Z → Memory with DRAM frequency 3000 MHz and controller 1500 MHz confirms Gear 2.
- **Don't set every fan header to PWM.** A 3-pin fan on a PWM header gets constant 12 V and ignores the curve — pinned at 100%. Q-Fan Tuning detects the connector for you.

## Pairing with llama.cpp (CPU side)

The full server command lives in the [AI guide](../guides/ai/local-hosting.md); these are the CPU-side flags and why they exist:

- `--threads 8` — P-cores only. Hyperthreads and E-cores add sync overhead and memory-bus contention; 8 threads beat 12 or 20.
- `--n-cpu-moe` — expert feed-forwards in system RAM while attention stays on the GPU. Trim the number down until VRAM sits around 90–95%: every expert layer moved back to the GPU beats PCIe.
- `--cache-type-k q8_0` / `--cache-type-v q8_0` — at 128k context on a 12 GB card, f16 KV would need ~10 GB+ before weights even load; q8_0 is what makes the window fit. q4_0 is the next escape hatch.
- `--ubatch-size 512` — keeps prefill VRAM spikes inside budget when a huge repo context goes in.
- Decode speed is RAM-bandwidth bound: that is why XMP I (4800 → 6000, roughly 76 → 96 GB/s) moves tokens/s more than anything on this page.

## The wattage ladder

| PL1 / PL2 | Sustained temp | What it costs |
|---|---|---|
| 125 W (this box) | ~75 °C | — |
| 80 W | ~64 °C | ~95% performance — the quiet-compromise sweet spot |
| 60 W | ~55 °C | Prefill 15–25% slower; decode loses ~1–1.5 tok/s; all-core clocks drop ~0.8–1.2 GHz |

The last ~10% of clock speed costs a disproportionate amount of wattage, and because decode is bandwidth-bound most of the cut lands on prefill, not token generation. 125 W stays until silence matters more than prefill.

## Verify

- Task Manager reads 6000 MHz, and CPU-Z shows controller 1500 MHz (Gear 2).
- HWiNFO idle package power 5–15 W — proves C-states and C10 are live.
- Long llama.cpp run: package power caps at PL, temps hold in the 60–75 °C band, no crashes.
- All-core crash at the chosen offset: back it one step (−0.075 → −0.050) and re-run.

## Sibling

- [GPU Power Cap & Undervolt](gpu-tuning.html) — the GPU half of the same box
- [Local AI Model Hosting](../guides/ai/local-hosting.md) — the server command these flags belong to