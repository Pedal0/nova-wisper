"""Measure a local model on a WAV file. No audio or text is sent over the network."""
import argparse
import json
from pathlib import Path
import time

import numpy as np
import psutil
import soundfile as sf

from wisper.config.config import Config
from wisper.engines.create_transcriber import create_transcriber


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio", type=Path)
    parser.add_argument("--model", choices=("nano", "2.0", "parakeet"), default="nano")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--runs", type=int, default=2)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be positive")
    samples, sr = sf.read(args.audio, dtype="float32", always_2d=True)
    samples = samples.mean(axis=1)
    if sr != 16000:
        from math import gcd
        from scipy.signal import resample_poly
        factor = gcd(sr, 16000)
        samples = resample_poly(samples, 16000 // factor, sr // factor)
    cfg = Config(backend="parakeet" if args.model == "parakeet" else "cohere",
                 cohere_model="nano" if args.model == "parakeet" else args.model,
                 num_threads=args.threads, fallback_to_parakeet=False)
    start = time.perf_counter()
    t = create_transcriber(cfg, Path(__file__).resolve().parents[1])
    load_sec = time.perf_counter() - start
    durations = []
    texts = []
    for _ in range(args.runs):
        start = time.perf_counter()
        texts.append(t.transcribe(np.ascontiguousarray(samples), 16000))
        durations.append(time.perf_counter() - start)
    memory = psutil.Process().memory_info()
    result = dict(model=args.model, audio=str(args.audio), audio_sec=len(samples) / 16000,
                  load_sec=load_sec, decode_sec=durations, texts=texts,
                  rss_mb=memory.rss / 2**20,
                  peak_rss_mb=getattr(memory, "peak_wset", memory.rss) / 2**20)
    t.unload()
    result["unloaded"] = not t.loaded
    result["rss_after_unload_mb"] = psutil.Process().memory_info().rss / 2**20
    text = json.dumps(result, ensure_ascii=False, indent=2)
    print(text)
    if args.output:
        args.output.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
