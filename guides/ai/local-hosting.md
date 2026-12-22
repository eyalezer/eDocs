# Local AI Model Hosting Guide

## Executive Summary

This guide covers the full local-AI flow on a Windows gaming machine:

- **Compiling** llama.cpp from upstream `master` with a tuned CUDA build
- **Hosting** an OpenAI-compatible inference server (`llama-server`)
- **Consuming** it with the **pi agent** (CLI harness) and **Pendant** (pi for VS Code), integrated via `pi-llama-cpp`
- **Choosing models**, with a focus on recent MoE models like **Qwen4-35B-A3B**
- **When to reach for Strata** instead of llama.cpp

The result is a private, offline-capable AI assistant stack that runs entirely on your own hardware — with the smallest harness that gets the job done.

## Why Build From Upstream `master`

This guide builds straight from upstream llama.cpp — no forks, no custom branches:

1. **Forks cost more than they return.** Carrying a customized build means tracking upstream, resolving merge conflicts, and maintaining a bespoke toolchain. For the features a fork adds, that maintenance tax isn't worth it.
2. **Upstream moves fast.** Building from `master` means current model support (including recent MoE architectures) and current performance work, with nothing to rebase.

Net: standard quantized models (`Q4_K_M` / `Q8_0`) plus the stock server is the simpler, more capable stack.

## Prerequisites

- Windows 10/11
- NVIDIA GPU with CUDA support
- The card is power-capped (120 W) and undervolted (850 mV cap) for sustained thermals — recipe and reset in the [GPU tuning note](../../notes/gpu-tuning.html), CPU-side BIOS limits in the [CPU tuning note](../../notes/cpu-tuning.html)
- CUDA Toolkit installed (v13.5 used here)
- Git, Ninja, and Visual Studio Build Tools (LLVM/clang toolchain recommended)
- Node.js + npm (for the `pi-llama-cpp` integration)

## Compiling llama.cpp

### Clone Upstream

```powershell
git clone https://github.com/ggml-org/llama.cpp.git
cd llama.cpp
git checkout master
```

### CUDA Build

The build is driven by a checked-in script (`build-cuda.bat`) that pins the toolchain explicitly — this avoids dirty-state and `rc.exe`/`mt.exe` resolution failures on Windows:

```bat
cmake -B build-cuda -G Ninja ^
  -DCMAKE_BUILD_TYPE=Release ^
  -DGGML_CUDA=ON ^
  -DGGML_RPC=ON ^
  -DCUDAToolkit_ROOT="C:/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.5" ^
  -DCMAKE_CUDA_COMPILER="C:/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.5/bin/nvcc.exe" ^
  -DCMAKE_CUDA_ARCHITECTURES=native ^
  -DCMAKE_C_COMPILER=".../VC/Tools/Llvm/x64/bin/clang.exe" ^
  -DCMAKE_CXX_COMPILER=".../VC/Tools/Llvm/x64/bin/clang++.exe" ^
  -DCMAKE_CUDA_HOST_COMPILER=".../MSVC/.../Hostx64/x64/cl.exe" ^
  -DCMAKE_C_FLAGS="-march=native -O3 -flto=full" ^
  -DCMAKE_CXX_FLAGS="-march=native -O3 -flto=full"

cmake --build build-cuda -j 8
```

### Where MSVC fits in

A CUDA build needs **two compilers working together**, and on Windows the split is:

- **clang (LLVM)** compiles the regular C/C++ sources — it's what `CMAKE_C_COMPILER` / `CMAKE_CXX_COMPILER` point at, and it accepts `-march=native` and full LTO.
- **MSVC's `cl.exe`** is the *host compiler* for nvcc (`CMAKE_CUDA_HOST_COMPILER`). `nvcc.exe` doesn't generate host code itself — it shells out to a host compiler for anything that isn't device code, and on MSVC installations that's `cl.exe` from Visual Studio (Community or Build Tools).

That's why the script pins both paths explicitly: letting CMake guess on Windows is the usual source of `rc.exe`/`mt.exe` resolution failures and mismatched-compiler build errors. You need Visual Studio Build Tools installed even though clang does most of the work — MSVC provides the host side and the runtime.

Key choices, and why:

| Choice | Why |
|--------|-----|
| `-DGGML_CUDA=ON` | CUDA-accelerated inference |
| `-DCMAKE_CUDA_ARCHITECTURES=native` | Only build kernels for your exact GPU |
| clang + `-march=native -O3 -flto=full` | Faster CPU-side code than MSVC defaults |
| `-DLLAMA_OPENSSL=OFF` | Not needed for local serving |
| `-DGGML_RPC=ON` | Optional: RPC across machines (multi-GPU rigs) |

The build produces the server at:

```text
build-cuda\bin\llama-server.exe
```

## Running the Server

### Architecture Overview

```mermaid
graph LR
    A[GGUF Model File] --> B[llama-server.exe]
    B --> C[NVIDIA GPU]
    B --> D[CPU Fallback]
    C --> E[OpenAI-compatible server on the PC (port 9090)]
    D --> E
    E --> F[pi agent / Pendant]
```

### Serve Command (Qwen4-35B-A3B)

```powershell
<repo>\build-cuda\bin\llama-server.exe `
  --model <models-dir>\Qwen4-35B-Q4_K_M\Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf `
  --alias Qwen4 `
  --mmproj <models-dir>\Qwen4-35B-Q4_K_M\mmproj-BF16.gguf `
  --host 0.0.0.0 `
  --port 9090 `
  --ctx-size 131072 `
  --n-gpu-layers 99 `
  --n-cpu-moe 36 `
  --flash-attn on `
  --cache-type-k q8_0 `
  --cache-type-v q8_0 `
  --threads 8 `
  --batch-size 2048 `
  --ubatch-size 512 `
  --load-mode none `
  --lazy-mode on `
  --override-tensor per_layer_token_embd=CPU `
  --spec-type draft-mtp `
  --spec-draft-n-max 2
```

(`<repo>` is your llama.cpp clone, `<models-dir>` wherever you keep GGUFs — adjust to your layout.)

### Parameters Explained

| Parameter | Description |
|-----------|-------------|
| `--model` | First shard of the split GGUF (`-00001-of-00002`); llama.cpp picks up sibling shards automatically |
| `--alias Qwen4` | Model alias clients use to select it |
| `--mmproj` | Vision projector (BF16) — enables image input |
| `--host 0.0.0.0` | Listen on all interfaces — lets other devices reach the server on your LAN. Use `127.0.0.1` to keep it strictly local |
| `--port 9090` | Server port |
| `--ctx-size 131072` | Context window in tokens |
| `--n-gpu-layers 99` | Offload all layers to GPU |
| `--n-cpu-moe 36` | Keep the MoE weights of the first 36 layers in system RAM — the trick that lets a 35B MoE fit alongside the rest on limited VRAM. Trim the number down until VRAM sits around 90–95%: every expert layer moved back to the GPU beats PCIe |
| `--flash-attn on` | Flash attention |
| `--cache-type-k / --cache-type-v q8_0` | Quantize both KV caches to q8_0 — standard quantization that halves KV memory with no quality cliff. On a 12 GB card at 128k context, f16 KV would need ~10 GB+ before weights even load; q4_0 is the next escape hatch |
| `--threads 8` | P-cores only — hyperthreads and E-cores add sync overhead and memory-bus contention, so 8 threads beat 12 or 20 |
| `--batch-size 2048 / --ubatch-size 512` | Batch / micro-batch sizes; ubatch 512 keeps prefill VRAM spikes inside budget when huge repo contexts go in |
| `--load-mode none` | Don't keep a spare loaded model around |
| `--lazy-mode on` | Lazy model loading — start fast, load weights as needed |
| `--override-tensor per_layer_token_embd=CPU` | Pin the per-layer token embedding tensor to CPU |
| `--spec-type draft-mtp` | Speculative decoding using the model's built-in MTP (multi-token-prediction) draft head |
| `--spec-draft-n-max 2` | Max 2 draft tokens per step |

## Model Choice: MoE Models

Recent daily-driver: **Qwen4-35B-A3B** — a Mixture-of-Experts model where only ~3B parameters are active per token.

Why MoE matters for local hosting:

- **Speed of a small model, knowledge of a big one.** Active parameters drive decode speed; total parameters drive capability.
- **Quantization headroom.** MoE experts tolerate `Q4_K_M` well — quality loss is smaller than on dense models at the same quant.
- **Split offload is normal.** `--n-gpu-layers 99` with `--n-cpu-moe` keeps attention and shared layers on the GPU while MoE experts live in RAM — the balance point for tight-VRAM setups.

Downloading GGUFs: search Hugging Face for the model + `GGUF`, pick `Q4_K_M` (the balance point), drop the file in the models directory. For vision, download the matching `mmproj-*.gguf` and pass it with `--mmproj`.

## Consuming: pi and Pendant

The consumption layer is deliberately minimal. **pi** is the agent harness — small, efficient, and the most useful harness for local models. **Pendant** is pi for VS Code, so the editor gets the same agent with zero extra plumbing. Both talk to `llama-server` through the **`pi-llama-cpp`** integration.

### Point pi at the server

One environment variable is all the wiring there is:

```powershell
$env:LLAMA_SERVER_URL = "http://<pc-ip>:9090"
```

`pi-llama-cpp` reads `LLAMA_SERVER_URL` to set up the model information for pi or Pendant — the alias you served (`-a Qwen4`) becomes selectable automatically. Use `http://127.0.0.1:9090` if the agent runs on the same machine as the server; the LAN IP if it doesn't.

### Pendant (VS Code)

Install the pi extension for VS Code (**Pendant**). It uses the same provider configuration as the CLI, so once the server is running, the agent works identically inside the editor — no separate endpoint config, no Copilot bridge.

### Full Flow

```mermaid
graph LR
    A[llama.cpp master] -->|build-cuda| B[llama-server.exe]
    B -->|OpenAI API :9090| C[pi-llama-cpp]
    C --> D[pi agent CLI]
    C --> E[Pendant in VS Code]
```

Compile → host → consume. That's the whole pipeline.

## When Strata Beats llama.cpp

Strata is a separate inference engine ([github.com/Niko1221/Strata](https://github.com/Niko1221/Strata)), and in some cases it is the better tool. The setup has also gotten dramatically simpler: **Strata is used as a CLI — no building involved** — which makes it much easier to maintain than a compiled-from-source stack.

### Install and run (CLI flow)

```powershell
# Windows — one-liner install, then open a new terminal
irm -TimeoutSec 120 https://github.com/Niko1221/Strata/releases/latest/download/install.ps1 | iex

# Start a model — prompts handle download and first run
strata launch
```

(A desktop app with the same engine is also published, but the terminal flow is the one to maintain.)

Key launch flags:

| Flag | What it does |
|------|-------------|
| `--access local\|lan\|cloudflare\|tailscale`, `--port N` | Who can reach the server (default `http://127.0.0.1:8080`) |
| `--api-key KEY` / `--new-key` / `--no-api-key` | The key clients must send — required in practice for anything beyond localhost |
| `--restart` | Stop a running model and start these settings instead |

### Consuming Strata with pi / Pendant

Strata speaks the same OpenAI-compatible shape as llama-server, so the existing **`pi-llama-cpp`** integration works against it unchanged — no separate wiring. Point the same environment variable at Strata's port and `pi-llama-cpp` sets up the model info for pi or Pendant exactly as it does for llama-server:

```powershell
$env:LLAMA_SERVER_URL = "http://127.0.0.1:8080"   # Strata's default endpoint
```

The model name Strata reports becomes selectable in pi the same way the `--alias` does with llama-server. (Strata also ships its own `strata connect` command that can generate configs for a range of tools, but for pi the `pi-llama-cpp` + `LLAMA_SERVER_URL` route is the one that works great — one variable, same as the llama.cpp stack.)

### Why it can beat llama.cpp

- **Official packs for the big MoE models.** Qwen4-35B-A3B ships as Strata packs sized to the card — Compact 11.5 GB (12 GiB VRAM), Balanced 22.6 GB (24 GiB), Ultra 28.1 GB (32 GiB) — every pack starts on a 6 GiB card.
- **Aggressive quantizations that still work.** Q2_0 / IQ2_XS sizes run 125B-class models on 12 GB cards at 60–90+ tokens/s — dense-model quality at those sizes is hard to get elsewhere.
- **Zero maintenance.** The installer handles engines, model packs, and updates — no cmake, no toolchain pinning, no split-shard management.

Rule of thumb: **default to llama.cpp when you want control over every flag; reach for Strata when you want the biggest model that fits with the least maintenance.**

Because Strata serves the same OpenAI-compatible shape, pi/Pendant consume a Strata-backed endpoint the same way — point `LLAMA_SERVER_URL` at Strata's port (or let `strata connect` write the config).

## Troubleshooting

### Common Issues

| Symptom | First move |
|---------|-----------|
| CUDA not detected | Verify CUDA Toolkit path; run `nvidia-smi`; rebuild with correct `CUDAToolkit_ROOT` |
| Out of memory at load | Lower `--ctx-size`, use a smaller quant, or switch to Strata's resident-KV mode |
| Slow generation | Confirm `-ngl 99` actually offloaded (check server log); close VRAM-hogging apps |
| Agent can't connect | Server up on the right port; `--host 0.0.0.0` if the client is another machine; `LLAMA_SERVER_URL` matches the served URL |
| Build fails oddly | Delete `build-cuda/` entirely and re-run the script — stale caches are the #1 cause on Windows |

### Notes

- The server log prints the actual offloaded layers and KV memory — read it before blaming the model.
- Keep `ubatch-size` conservative (1024) if you see instability at high context sizes.

## Next Steps

- [x] Document pi / Pendant consumption flow (incl. Strata-backed endpoint via `pi-llama-cpp`)
- [ ] Add performance-tuning comparisons (llama.cpp vs Strata on the same model)
- [ ] Document MoE offload strategies for tight-VRAM GPUs

## Related Documentation

- [Streaming Guide](../streaming/streaming.md) - For streaming games (and your AI box) from anywhere at home
- [Technical Specs](../../specs/readme.md) - For model architecture details
- [Setup Guides](../setup/readme.md) - For initial environment setup