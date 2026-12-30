"""Deterministic render-job manifest + shard receipts + resume.

A job is a JSON-able spec dict. Its identity is sha256 of the canonical
JSON (sorted keys, no timestamps), so the same spec always plans the same
shards. Each finished shard writes a receipt {job_id, shard, frames,
sha256}; a rerun skips a shard only when receipt job_id matches AND the
file on disk still hashes to the receipt value. Anything else re-renders.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


def canonical(spec) -> str:
    return json.dumps(spec, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False)


def job_id(spec) -> str:
    return hashlib.sha256(canonical(spec).encode("utf-8")).hexdigest()


def sha256_file(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def plan_shards(total_frames: int, shard_frames: int) -> list[dict]:
    if total_frames < 1 or shard_frames < 1:
        raise ValueError("total_frames and shard_frames must be positive")
    shards, start, i = [], 0, 0
    while start < total_frames:
        end = min(total_frames, start + shard_frames)
        shards.append({"index": i, "start": start, "end": end,
                       "frames": end - start})
        start, i = end, i + 1
    return shards


def manifest(spec, shards) -> dict:
    """Deterministic manifest: no timestamps, no absolute paths."""
    return {"schema": "houma-render-job/1", "job_id": job_id(spec),
            "spec": spec, "shards": shards}


def write_json(path, data) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, sort_keys=True, indent=2,
                              ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)
    return path


def receipt_path(shard_file) -> Path:
    return Path(str(shard_file) + ".receipt.json")


def write_receipt(shard_file, jid, shard) -> dict:
    receipt = {"schema": "houma-shard-receipt/1", "job_id": jid,
               "shard": shard, "file": Path(shard_file).name,
               "sha256": sha256_file(shard_file)}
    write_json(receipt_path(shard_file), receipt)
    return receipt


def shard_done(shard_file, jid, shard) -> bool:
    """True only if file + receipt exist, job matches, hash still matches."""
    shard_file = Path(shard_file)
    rp = receipt_path(shard_file)
    if not shard_file.is_file() or not rp.is_file():
        return False
    try:
        receipt = json.loads(rp.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return False
    return (receipt.get("job_id") == jid
            and receipt.get("shard") == shard
            and receipt.get("sha256") == sha256_file(shard_file))
