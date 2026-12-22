# GPU Power Cap & Undervolt — the AI + Gaming Box

One card does two jobs on this machine: sustained LLM inference (see the [AI guide](../guides/ai/local-hosting.md)) and gaming / streamed play (see the [streaming guide](../guides/streaming/streaming.md)). Capping the power limit and undervolting keeps the card cool and quiet under sustained load at nearly the same clocks. This note is the exact recipe, so it is reproducible and reversible.

## The recipe

**Power cap — set it in the NVIDIA App, verify with `nvidia-smi`:**

1. **NVIDIA App → System → Performance → Power Maximum (%)**: dial it until you reach the target (this box runs ~120 W). The App shows a percentage, never the watt number.
2. Verify in a terminal:

```powershell
nvidia-smi
```

Read the power limit in the output — the max W your percentage maps to (the `Pwr:Usage/Cap` column). That reading is the check the App can't give you.

**Undervolt:**

```powershell
# Cap the V/F curve at 850 mV (flattens the top segment; admin terminal)
simple-nvidia-undervolt tune --mv 850
```

- [simple-nvidia-undervolt](https://github.com/vuplea/simple-nvidia-undervolt) talks to the driver directly and caps voltage by flattening the V/F curve at the value given: `--mv 850` means "never exceed 850 mV at the top of the curve". The `tune` verb is implicit. Works on Pascal → Blackwell.
- The App step needs no terminal; the undervolt does — the tool prompts for elevation from a normal terminal.

## Reset

```powershell
# Undervolt: back to the stock curve, and remove the logon re-apply
simple-nvidia-undervolt clear

# Clocks back to stock
nvidia-smi -i 0 -rgc
```

- Power cap: set **Power Maximum (%)** back to 100% in the NVIDIA App. (`nvidia-smi -i 0 -rpl` only resets the running value, not the App's setting.)
- Note: `-rgc` resets *clocks* only.

## Behaviour to know

- **The undervolt survives reboots:** a tuning run re-applies itself at logon by default (`--no-persist` opts out); `clear` removes that re-apply.
- **The cap set in the App persists:** a cap written with `nvidia-smi -pl` is a runtime write — gone after a reboot or driver reload. App for the setting, `nvidia-smi` for the reading.
- **Check without touching anything:** `simple-nvidia-undervolt status` (curve offset, memory clock, logon re-apply) and `watch` (live voltage / clocks / temp / power) are read-only and need no elevation.

## Why both workloads care

- **AI:** long inference runs pin the card at the power limit; a lower voltage cap cuts heat and fan noise at essentially the same clocks, so clocks stay steady across a whole session instead of sagging as the card heats.
- **Gaming / streaming:** the same cap trades a sliver of peak framerate for a cool, quiet host — and a steady clock matters for the encode as much as for the framerate.

## Stability check

After any change, prove it under both loads before trusting it: a gaming session and an AI run. Artifacts, driver resets, or crashes mean back off — `simple-nvidia-undervolt clear`, then retune at a higher mV cap. Keep the reset block one command away.

## Used by

- [Local AI Model Hosting](../guides/ai/local-hosting.md) — inference on this GPU
- [Sunshine & Moonlight Streaming Guide](../guides/streaming/streaming.md) — the same box as host

## Sibling

- [CPU & BIOS tuning](cpu-tuning.md) — the CPU half of the same box