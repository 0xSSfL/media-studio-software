#!/usr/bin/env python3
"""fihrIA authority runner (dev-only). Localhost llama-server, per-run temp
dir and ephemeral free port (no global /tmp or fixed-port collisions).
Paths via env: FIHRIA_RUNTIME_DIR (llama-server + models layout below).
Layout: $FIHRIA_RUNTIME_DIR/runtime/llama-b13687/llama-server
        $FIHRIA_RUNTIME_DIR/models/fihria-asr-0.6b/*.gguf
Limitation: restarts server per segment (~24s wall/10s incl. load);
production would keep a warm server. Prints JSON {wall_s, raw, timings}."""
import base64, json, os, signal, socket, subprocess as sp, sys, tempfile, time, urllib.request

def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]; s.close(); return port

def main():
    src = sys.argv[1]
    root = os.environ.get("FIHRIA_RUNTIME_DIR")
    if not root:
        print(json.dumps({"error": "FIHRIA_RUNTIME_DIR unset"})); return 2
    port = free_port()
    with tempfile.TemporaryDirectory(prefix="fihria-") as td:
        wav = os.path.join(td, "in-16k.wav")
        sp.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-ac", "1",
                "-ar", "16000", wav], check=True)
        cmd = ["nice", "-n", "10",
               os.path.join(root, "runtime/llama-b13687/llama-server"),
               "-m", os.path.join(root, "models/fihria-asr-0.6b/fihria-asr-0.6b-Q4_K_M.gguf"),
               "--mmproj", os.path.join(root, "models/fihria-asr-0.6b/mmproj-fihria-asr-0.6b-BF16.gguf"),
               "--jinja", "--no-mmproj-offload", "-ngl", "0", "-c", "8192",
               "-n", "512", "--temp", "0", "-t", "4", "--parallel", "1",
               "--host", "127.0.0.1", "--port", str(port)]
        with open(os.path.join(td, "server.log"), "w") as log:
            proc = sp.Popen(cmd, stdout=log, stderr=sp.STDOUT)
            try:
                t0 = time.time()
                while time.time() - t0 < 300:
                    if proc.poll() is not None:
                        raise RuntimeError(f"llama-server exited {proc.returncode}")
                    try:
                        with urllib.request.urlopen(
                                f"http://127.0.0.1:{port}/health", timeout=5) as r:
                            if r.status == 200: break
                    except Exception:
                        time.sleep(2)
                model = json.load(urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/v1/models", timeout=10))["data"][0]["id"]
                body = json.dumps({"model": model, "messages": [{"role": "user",
                    "content": [{"type": "text", "text": "Transcribe this audio."},
                                {"type": "input_audio", "input_audio": {
                                    "data": base64.standard_b64encode(
                                        open(wav, "rb").read()).decode(),
                                    "format": "wav"}}]}],
                    "temperature": 0.0, "max_tokens": 512}).encode()
                t = time.time()
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/v1/chat/completions", data=body,
                    method="POST", headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=1200) as r:
                    payload = json.load(r)
                raw = payload["choices"][0]["message"]["content"] or ""
                print(json.dumps({"wall_s": round(time.time() - t, 1), "raw": raw,
                                  "timings": payload.get("timings")},
                                 ensure_ascii=False))
            finally:
                if proc.poll() is None:
                    proc.send_signal(signal.SIGTERM)
                    try: proc.wait(timeout=30)
                    except Exception: proc.kill()
    return 0

if __name__ == "__main__":
    sys.exit(main())
