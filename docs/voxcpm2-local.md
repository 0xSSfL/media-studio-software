# Optional local VoxCPM2 original-voice audition (Linux x64)

Studio can design a **single fictional voice** without an external voice provider or reference recording. This is optional, offline and deliberately bounded. No model binaries, weights, audio, logs or prompts belong in Git. No full-cast or batch generation, cloning, online downloader, paid API, or automatic rights clearance. Use an original fictional description and one approved line only. The flag `--confirm-original-design` is an operator declaration, not automated detection of imitation. Never feed this adapter a real-person imitation or existing audition voice.

## Pinned local artifacts

Obtain and verify the existing official release separately through an authorized acquisition procedure (this adapter makes no network calls):

- [llama.cpp b13843](https://github.com/ggml-org/llama.cpp/releases/tag/b13843), full commit `d2b107c85f86c8d1c287da126690b0e99f4fad22`, Linux x64 release archive `llama-b13843-bin-ubuntu-x64.tar.gz` SHA-256 `8e649c1540f877d9d537ba87101c5db7939c8957b40968e946e3b080f3b0037b` (24,906,326 bytes). Verify the release archive before extraction; trust only that verified release directory including its libraries. CLI executable SHA-256 `1b05297bfdc81f55b77904cfabfcc2487af6bb8f8934824ce760637fbd934855`. MIT runtime notice retained with the release, not redistributed by this adapter.
- [Official GGUF model snapshot](https://huggingface.co/ggml-org/VoxCPM2-GGUF/tree/7ea3060b0878d56dc14325b24daadd18de7a943c), revision `7ea3060b0878d56dc14325b24daadd18de7a943c`.
  - `VoxCPM2-Q8_0.gguf`: 1,565,764,064 bytes, SHA-256 `b09cd3afab454f23922632fd474aa0d5d667e128e8bf36e81e77ec7e71fac64b`.
  - `mmproj-VoxCPM2-BF16.gguf`: 2,007,741,504 bytes, SHA-256 `2d0be367461d11e12a8544487491936a8f1d61d70d5313bb25dd50a4693be2ee`.
- [VoxCPM2](https://huggingface.co/openbmb/VoxCPM2) model and official GGUF identify Apache 2.0 licensing. This does not independently clear every output or prove Darija correctness, performance quality, or voice consent.

The adapter checks executable and both model hashes (and weight sizes) before launch. Libraries are trusted only as part of the manually verified release archive, not individually runtime-hashed. Keep them outside the repository in an operator-controlled directory.

## One local audition

Run from repo root, with the verified CLI and model directories already on disk:

```sh
PYTHONPATH=packages python -m creative_studio.voxcpm2_local \
  --runtime-dir /path/to/verified/llama-b13843 \
  --model-dir /path/to/verified/models \
  --output-dir /path/to/private/new-audition \
  --description 'An original fictional adult Moroccan woman, warm conversational Darija' \
  --text 'السلام عليكم، واش كلشي بخير؟' \
  --seed 42 --frames 40 --confirm-original-design
```

The output directory **must not exist**; its parent must exist. The raw `original.wav` is preserved without normalization or other editing. `manifest.json` records prompt, exact pinned hashes and config, fixed seed, sample/peak/clipping info, runtime measurements and success/failure. `runtime.log` is local diagnostic evidence. Failed WAVs are not accepted, but kept in the take folder for diagnosis. Keep all outputs on the private production asset store, never commit them. A listening copy with optional documented gain-only change is a separate file.

Safety limits reflect observed D26 local trials: 4 CPU threads, no GPU, context 384, batch/ubatch 64, 1–80 acoustic frames, fixed unsigned seed below the random sentinel, 6.4 GiB global RAM headroom before launch, 1.5 GiB minimum during run, 4.9 GiB observed process RSS cutoff, 5.45 GiB process virtual-memory cap, 240s wall/CPU guard. Memory depends on the machine. The adapter uses a cooperative nonblocking lock on the main weight file; run **one audition at a time**, including scripts outside this adapter, and do not compete with active Studio jobs. Only the pinned local executable, local weights and fixed CLI options are invoked (no inherited credentials, extra runtime flags, reference input, shell, network fetch or API). This is not a general OS-level network or untrusted-code sandbox.

Prior D26 measurements were official CLI b13843 on a 9.7 GiB RAM CPU machine, approximately 14–25s and 4.0 GiB peak RSS for short original voice-design samples; no external spend. This adapter's tests use a miniature local stub, never the real model. The original adapter previously passed an actual pinned local 48 kHz PCM proof (2.08s, no clipping, strict decode); current consolidation reruns stub tests only because the model artifacts are not restored. No new runtime/provider adoption implied. A native Moroccan listener and owner must review each audition and approve identity/rights before any production recast. Voice quality, reproducibility across hardware, native accent, and commercial output licensing are separate gates.
