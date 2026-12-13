# GPU Power Cap & Undervolt — the AI + Gaming Box

One card does two jobs on this machine: sustained LLM inference (see the [AI guide](../guides/ai/local-hosting.md)) and gaming / streamed play (see the [streaming guide](../guides/streaming/streaming.md)). Capping the power limit and undervolting keeps the card cool and quiet under sustained load at nearly the same clocks. This note is the exact recipe, so it is reproducible and reversible.

## The recipe

```powershell
# Cap GPU power draw at 120 W (admin terminal)
nvidia-smi -i 0 -pl 120

# Cap the V/F curve at 850 mV (flattens the top segment; admin terminal)
simple-nvidia-undervolt tune --mv 850
```

- `nvidia-smi -i 0 -pl 120` sets GPU 0's power limit to 120 W.
- [simple-nvidia-undervolt](https://github.com/vuplea/simple-nvidia-undervolt) talks to the driver directly and caps voltage by flattening the V/F curve at the value given: `--mv 850` means "never exceed 850 mV at the top of the curve". The `tune` verb is implicit. Works on Pascal → Blackwell.
- Both need admin rights; the undervolt tool prompts for elevation from a normal terminal.

## Reset

```powershell
# Undervolt: back to the stock curve, and remove the logon re-apply
simple-nvidia-undervolt clear

# Clocks back to stock
nvidia-smi -i 0 -rgc

# Power cap back to default
nvidia-smi -i 0 -rpl
```

Note: `-rgc` resets *clocks* only — the power-limit reset flag is `-rpl`.

## Behaviour to know

- **The undervolt survives reboots:** a tuning run re-applies itself at logon by default (`--no-persist` opts out); `clear` removes that re-apply.
- **The power cap does not (via `nvidia-smi`):** `-pl` is a runtime driver write and no flag commits it anywhere. On this box the cap only sticks when set through **NVIDIA Control Panel → Performance** — the GUI writes the driver's own config store, which the driver reads at init; the NVML write never touches that store. To keep the `nvidia-smi` value across logons, register a logon task — the same mechanism `simple-nvidia-undervolt` uses for its curve:

  ```powershell
  # Re-apply the cap at every logon (admin terminal)
  schtasks /Create /F /TN "GPU Power Cap" /SC ONLOGON /RL HIGHEST /TR "C:\Windows\System32\nvidia-smi.exe -i 0 -pl 120"

  # Stop re-applying it
  schtasks /Delete /F /TN "GPU Power Cap"
  ```

  `ONLOGON`, not `ONSTART`: the task then runs in the interactive session, where the GPU is reachable — the same choice the undervolt tool makes. Use the full path to `nvidia-smi.exe` (`where nvidia-smi` shows yours): an elevated task does not inherit your interactive PATH.
- **One source of truth:** if the Control Panel value and the logon task both exist, the task wins at every logon. Pick one; the other is a surprise waiting for a driver reload. Note the task only fires at logon — a driver reload mid-session still drops the cap until you log back in or re-apply by hand.
- **Check without touching anything:** `simple-nvidia-undervolt status` (curve offset, memory clock, logon re-apply) and `watch` (live voltage / clocks / temp / power) are read-only and need no elevation.

## Why both workloads care

- **AI:** long inference runs pin the card at the power limit; a lower voltage cap cuts heat and fan noise at essentially the same clocks, so clocks stay steady across a whole session instead of sagging as the card heats.
- **Gaming / streaming:** the same cap trades a sliver of peak framerate for a cool, quiet host — and a steady clock matters for the encode as much as for the framerate.

## Stability check

After any change, prove it under both loads before trusting it: a gaming session and an AI run. Artifacts, driver resets, or crashes mean back off — `simple-nvidia-undervolt clear`, then retune at a higher mV cap. Keep the reset block one command away.

## Used by

- [Local AI Model Hosting](../guides/ai/local-hosting.md) — inference on this GPU
- [Sunshine & Moonlight Streaming Guide](../guides/streaming/streaming.md) — the same box as host