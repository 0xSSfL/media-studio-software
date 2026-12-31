"""Optional, offline VoxCPM2 original-voice audition using a pinned local CLI."""
import argparse
import array
import hashlib
import json
import math
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import wave

# Linux-only optional backend, safe to import for discovery elsewhere.
if sys.platform == "linux":
    import fcntl
    import resource

RUNTIME_RELEASE = "llama.cpp b13843 / d2b107c85f86c8d1c287da126690b0e99f4fad22"
MODEL_REVISION = "ggml-org/VoxCPM2-GGUF@7ea3060b0878d56dc14325b24daadd18de7a943c"
MODEL_FILES = ("VoxCPM2-Q8_0.gguf", "mmproj-VoxCPM2-BF16.gguf")
# Exact official D26 verified artifacts. Binary release is Linux x64.
ARTIFACTS = {
    "llama-tts": (None, "1b05297bfdc81f55b77904cfabfcc2487af6bb8f8934824ce760637fbd934855"),
    MODEL_FILES[0]: (1565764064, "b09cd3afab454f23922632fd474aa0d5d667e128e8bf36e81e77ec7e71fac64b"),
    MODEL_FILES[1]: (2007741504, "2d0be367461d11e12a8544487491936a8f1d61d70d5313bb25dd50a4693be2ee"),
}
GIB = 1024**3
THREADS, TIMEOUT, MAX_FRAMES = 4, 240, 80
MIN_START_RAM, MIN_RUN_RAM, MAX_RSS, MAX_AS = (
    int(6.4*GIB), int(1.5*GIB), int(4.9*GIB), int(5.45*GIB)
)
FIXED_FLAGS = ["-t", "4", "-tb", "4", "-ngl", "0", "-c", "384", "-b", "64", "-ub", "64"]


def _sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024*1024), b""):
            h.update(block)
    return h.hexdigest()


def available_ram():
    with open("/proc/meminfo", encoding="ascii") as f:
        return int(next(l.split()[1] for l in f if l.startswith("MemAvailable:"))) * 1024


def _rss(pid):
    try:
        with open(f"/proc/{pid}/status", encoding="ascii") as f:
            return max((int(l.split()[1])*1024 for l in f if l.startswith(("VmRSS:", "VmHWM:"))), default=0)
    except (FileNotFoundError, ProcessLookupError):
        return 0


def _verify(path):
    if not path.is_file():
        raise ValueError(f"missing required local artifact: {path.name}")
    size, sha = ARTIFACTS[path.name]
    if (size is not None and path.stat().st_size != size) or _sha256(path) != sha:
        raise ValueError(f"unverified local artifact: {path.name}")


def _limits():
    resource.setrlimit(resource.RLIMIT_AS, (MAX_AS, MAX_AS))
    resource.setrlimit(resource.RLIMIT_CPU, (240, 250))
    os.nice(5)


def _inspect_wav(path, frames):
    if not path.is_file():
        raise ValueError("runtime produced no WAV")
    with wave.open(str(path), "rb") as w:
        if (w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getcomptype()) != (1,2,48000,"NONE"):
            raise ValueError("expected 48 kHz mono PCM16 WAV")
        count = w.getnframes()
        if count <= 0 or count > int((frames*.16+.3)*48000):
            raise ValueError("invalid or over-cap WAV duration")
        raw = w.readframes(count)
        if len(raw) != count*2:
            raise ValueError("truncated PCM data")
    samples = array.array("h", raw)
    if sys.byteorder != "little":
        samples.byteswap()
    peak = max(abs(i) for i in samples)
    if not peak:
        raise ValueError("silent WAV")
    return {"sample_rate":48000,"channels":1,"sample_width_bits":16,
            "sample_count":count,"duration_seconds":count/48000,
            "peak_dbfs":20*math.log10(peak/32768),
            "clipped_samples":sum(abs(i)>=32767 for i in samples),
            "bytes":path.stat().st_size,"sha256":_sha256(path)}


def _text(value, label, cap):
    if not isinstance(value,str) or not value.strip() or len(value)>cap:
        raise ValueError(f"{label} must be a nonempty short string (max {cap} characters)")
    if any(ord(c)<32 for c in value) or "<|" in value or "|>" in value or "(" in value or ")" in value:
        raise ValueError(f"{label} must not contain control or prompt-delimiter characters")
    return value.strip()


def audition(*, runtime_dir, model_dir, output_dir, description, text,
             seed=42, frames=40, confirm_original_design=False):
    """A single original fictional audition; no audio-reference input or downloader."""
    if not confirm_original_design:
        raise ValueError("confirm original fictional voice design, not a real person or existing voice")
    if sys.platform != "linux":
        raise ValueError("this pinned guarded runtime is supported only on Linux")
    if type(frames) is not int or not 1<=frames<=MAX_FRAMES:
        raise ValueError(f"frames must be 1..{MAX_FRAMES}")
    if type(seed) is not int or not 0<=seed<2**32-1:
        raise ValueError("seed must be a fixed nonnegative uint32 below the random sentinel")
    description = _text(description,"description",500)
    text = _text(text,"text",200)
    runtime, models = Path(runtime_dir).resolve(), Path(model_dir).resolve()
    output = Path(output_dir).absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError("preserve existing audition directory")
    if available_ram()<MIN_START_RAM:
        raise ValueError("insufficient available RAM for guarded audition")
    binary, main, projection = runtime/"llama-tts", models/MODEL_FILES[0], models/MODEL_FILES[1]
    # Advisory lock on existing weight inode: no new file or model-dir write.
    # Other independent processes that bypass this adapter are not locked.
    if not main.is_file():
        raise ValueError(f"missing required local artifact: {main.name}")
    with main.open("rb") as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as e:
            raise ValueError("another Studio audition already holds this model lock") from e
        for p in (binary, main, projection):
            _verify(p)
        if not os.access(binary,os.X_OK):
            raise ValueError("local pinned runtime is not executable")
        if available_ram()<MIN_START_RAM:
            raise ValueError("insufficient available RAM after verification")
        # A fresh private directory owns all artifacts; exclusive mkdir prevents
        # overwrites and concurrent take collisions. Never modify original WAV.
        output.mkdir(mode=0o700)
        wav = output/"original.wav"
        prompt = f"({description}){text}"
        args = [str(binary),"-m",str(main),"-mm",str(projection),"-p",prompt,
                "-o",str(wav),*FIXED_FLAGS,"-n",str(frames),"-s",str(seed)]
        # No inherited credentials, API provider, HF download flags, reference
        # file, shell, proxy or unrestricted extra arguments. Audited pinned
        # local CLI only (not an OS network sandbox).
        env = {"PATH":"/usr/bin:/bin","LD_LIBRARY_PATH":str(runtime),"HOME":str(output),
               "LANG":"C.UTF-8","OMP_NUM_THREADS":str(THREADS),"OPENBLAS_NUM_THREADS":str(THREADS)}
        start = time.monotonic()
        minimum, peak, reason, rc = available_ram(), 0, "completed", None
        result = {"schema":1,"status":"failed","runtime_release":RUNTIME_RELEASE,
                  "model_revision":MODEL_REVISION,"artifacts":{n:{"bytes":p.stat().st_size,"sha256":ARTIFACTS[n][1]} for n,p in ((binary.name,binary),(main.name,main),(projection.name,projection))},
                  "description":description,"text":text,"prompt":prompt,"seed":seed,
                  "frames_cap":frames,"fixed_flags":FIXED_FLAGS.copy(),
                  "original_fictional_no_reference":True,
                  "rights_status":"private audition; native performance and output rights require separate approval",
                  "limits":{"threads":THREADS,"wall_seconds":TIMEOUT,"min_available_start_bytes":MIN_START_RAM,
                            "min_available_during_bytes":MIN_RUN_RAM,"max_rss_bytes":MAX_RSS,"max_as_bytes":MAX_AS}}
        proc = None
        try:
            with (output/"runtime.log").open("xb") as log:
                proc = subprocess.Popen(args, cwd=output, env=env, stdin=subprocess.DEVNULL,
                                        stdout=log,stderr=subprocess.STDOUT,preexec_fn=_limits,start_new_session=True)
                while proc.poll() is None:
                    a=available_ram();minimum=min(minimum,a);peak=max(peak,_rss(proc.pid))
                    if a<MIN_RUN_RAM or peak>MAX_RSS or time.monotonic()-start>TIMEOUT:
                        reason="memory guard or wall timeout"
                        break
                    time.sleep(.25)
                if reason!="completed":
                    try:os.killpg(proc.pid,signal.SIGTERM)
                    except ProcessLookupError:pass
                try:rc=proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid,signal.SIGKILL);rc=proc.wait()
            if rc==0 and reason=="completed":
                try:
                    result["audio"]=_inspect_wav(wav,frames)
                    if result["audio"]["clipped_samples"]:
                        raise ValueError("clipped WAV; preserve for diagnosis, do not approve")
                    result["status"]="success"
                except (ValueError,wave.Error,EOFError,OSError) as e:
                    result["audio_validation_error"]=str(e)
        except (OSError,subprocess.SubprocessError) as e:
            reason=f"runtime launch or monitor failed: {type(e).__name__}"
        finally:
            if proc is not None and proc.poll() is None:
                try:os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                rc=proc.wait()
            result.update(exit_code=rc,termination=reason,wall_seconds=time.monotonic()-start,
                          peak_observed_rss_bytes=peak,minimum_available_ram_bytes=minimum)
            with (output/"manifest.json").open("x",encoding="utf-8") as f:
                json.dump(result,f,ensure_ascii=False,indent=2);f.write("\n")
        return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("runtime-dir","model-dir","output-dir","description","text"):
        parser.add_argument("--"+name,required=True)
    parser.add_argument("--seed",type=int,default=42)
    parser.add_argument("--frames",type=int,default=40)
    parser.add_argument("--confirm-original-design",action="store_true",required=True)
    args=parser.parse_args(argv)
    try:
        result=audition(**vars(args))
    except (ValueError,OSError,RuntimeError) as e:
        print(f"Audition not started: {e}",file=sys.stderr);return 2
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result["status"]=="success" else 1

if __name__=="__main__":
    raise SystemExit(main())
