# Local AI Model Hosting Guide

## Executive Summary

This guide provides a complete walkthrough for running large language models locally on your Windows machine using **TurboQuant** (llama-cpp-turboquant). It covers:

- **Building** the TurboQuant server with CUDA acceleration
- **Running** the inference server with optimized parameters
- **Configuring** VS Code Copilot to use your local model as an AI assistant
- **Managing** GGUF model files and troubleshooting common issues

By following this guide, you can run models like Qwen3.5-9B locally with GPU acceleration, giving you a private, offline-capable AI assistant that runs entirely on your hardware.

## Prerequisites

- Windows 10/11
- NVIDIA GPU with CUDA support
- CUDA Toolkit installed (v13.3 recommended)
- Git

## Building TurboQuant

### Clone the Repository

```powershell
git clone https://github.com/TheTom/llama-cpp-turboquant.git
cd llama-cpp-turboquant
```

### Build with CUDA Support

```powershell
cmake -B build -DGGML_CUDA=ON -DCUDAToolkit_ROOT="C:/Program Files/NVIDIA GPU Computing Toolkit/CUDA/v13.3"
cmake --build build --config Release -j
```

The build will produce an executable at:
`build\bin\Release\llama-server.exe`

## Running the Server

### Architecture Overview

```mermaid
graph LR
    A[GGUF Model File] --> B[llama-server.exe]
    B --> C[NVIDIA GPU]
    B --> D[CPU Fallback]
    C --> E[Local Server<br/>http://127.0.0.1:8080]
    D --> E
    E --> F[VS Code Copilot]
```

### Basic Command

```powershell
.\build\bin\Release\llama-server.exe `
  -m "<models-dir>\Qwen3.5-9B-Q4_K_M.gguf" `
  --alias qwen-9b `
  -ngl 99 `
  -c 65536 `
  --reasoning off `
  --cont-batching `
  --no-kv-unified `
  --cache-prompt `
  --spec-type none `
  --cache-idle-slots `
  -np 1 `
  -fa 1 `
  --cache-type-k turbo4 `
  --cache-type-v turbo3 `
  --host 127.0.0.1 `
  --port 8080 `
  --tools all `
  --jinja
```

### Command Parameters Explained

| Parameter | Description |
|-----------|-------------|
| `-m` | Path to the GGUF model file |
| `--alias` | Model alias for identification |
| `-ngl` | Number of layers to offload to GPU (99 = all layers) |
| `-c` | Context size (65536 tokens) |
| `--reasoning off` | Disable reasoning-specific optimizations |
| `--cont-batching` | Enable continuous batching for better throughput |
| `--no-kv-unified` | Disable unified KV cache management |
| `--swa-full` | Enable full sliding window attention |
| `--cache-prompt` | Enable prompt caching |
| `--spec-type none` | Disable speculative decoding |
| `--cache-idle-slots` | Free idle slots for new requests |
| `-np` | Number of threads (1 = single thread) |
| `-fa` | Flash attention enabled |
| `--cache-type-k` | KV cache type for K tokens (turbo4) |
| `--cache-type-v` | KV cache type for V tokens (turbo3) |
| `--host` | Bind address (127.0.0.1 for localhost) |
| `--port` | Server port (8080) |
| `--tools` | Enable tool calling support |
| `--jinja` | Enable Jinja templating |

## Configuring Copilot

### Edit chatLanguageModels.json

Open the Language Models configuration by pressing **Ctrl + Shift + P** and selecting **"Chat: open Language Models (JSON)"**.

```json
[
	{
		"name": "Local TurboQuant",
		"vendor": "customendpoint",
		"apiType": "chat-completions",
		"models": [
			{
				"id": "qwen-9b",
				"name": "Qwen 3.5 9B (Local)",
				"url": "http://127.0.0.1:8080/v1/chat/completions",
				"maxInputTokens": 63488,
				"maxOutputTokens": 2048,
				"toolCalling": true,
				"vision": false
			}
		]
	}
]
```

**Note:** The `maxInputTokens` should match your model's actual context window (63488 for Qwen3.5-9B).

### Configuration Flow

```mermaid
graph LR
    A[VS Code Copilot] -->|API Request| B[http://127.0.0.1:8080/v1/chat/completions]
    B --> C[llama-server.exe]
    C --> D[Qwen3.5-9B Model]
    D --> E[GPU Accelerated<br/>Inference]
    E --> F[Response]
    F --> A
```

### Restart VS Code

After editing the configuration, restart VS Code to apply the changes.

## Model Files

### Recommended Models

- **Qwen3.5-9B-Q4_K_M.gguf** - 9B parameter model with Q4_K_M quantization
- **Llama-3.1-8B-Q4_K_M.gguf** - Llama 3.1 8B parameter model
- **Mistral-7B-Q4_K_M.gguf** - Mistral 7B parameter model

### Downloading GGUF Models

1. Visit [Hugging Face](https://huggingface.co/)
2. Search for the model (e.g., "Qwen3.5-9B-GGUF")
3. Navigate to the GGUF models directory
4. Download the desired quantization (Q4_K_M is a good balance)
5. Place in your models directory (e.g., `<models-dir>\`)

## Troubleshooting

### Common Issues Decision Tree

```mermaid
flowchart TD
    A[Issue Occurs] --> B{What's the problem?}
    B -->|CUDA Not Working| C[Verify CUDA Toolkit installed]
    B -->|Out of Memory| D[Reduce context size or model size]
    B -->|Slow Performance| E[Check GPU layers and context size]
    B -->|Tool Calling Fails| F[Verify server and config settings]
    
    C --> G[Rebuild with correct CUDA path]
    D --> H[Use Q3_K_M quantization or smaller model]
    E --> I[Ensure -ngl 99 and adequate memory]
    F --> J[Check --tools all and toolCalling: true]
    
    G --> K[Issue Resolved]
    H --> K
    I --> K
    J --> K
```

### CUDA Not Working

- Verify CUDA Toolkit is installed: `C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v13.3`
- Check CUDA is detected: Run `nvidia-smi` in terminal
- Rebuild with correct CUDA path

### Out of Memory

- Reduce `-c` (context size) parameter
- Use smaller model quantization (Q3_K_M, Q2_K)
- Reduce `-ngl` (GPU layers) if using CPU fallback

### Slow Performance

- Ensure `-ngl 99` to use all GPU layers
- Increase `-c` if you have memory headroom
- Consider using larger models for better quality

### Tool Calling Issues

- Ensure `--tools all` is included in server command
- Verify Copilot configuration has `"toolCalling": true`

## Next Steps

- [ ] Add more model configurations
- [ ] Document different quantization options
- [ ] Add performance tuning guide
- [ ] Document troubleshooting common errors

## Related Documentation

- [Streaming Guide](../streaming/streaming.md) - For streaming content locally
- [Technical Specs](../../specs/readme.md) - For model architecture details
- [Setup Guides](../setup/readme.md) - For initial environment setup
