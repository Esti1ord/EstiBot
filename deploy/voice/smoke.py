"""Local invented-phrase GPU check; never contacts QQ or loads group history."""
from contextlib import redirect_stderr, redirect_stdout
import argparse
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[1]))
os.environ.setdefault("HF_HOME", str(ROOT / ".runtime/hf-cache"))
os.environ.setdefault("NLTK_DATA", str(ROOT / ".runtime/nltk-data"))
os.environ.setdefault("XDG_CACHE_HOME", str(ROOT / ".runtime/cache"))


def main(long_sample=False):
    import torch
    from qq_hermes_bridge.voice_service import load_engine
    from qq_hermes_bridge.voice_output import validate_wav

    if not torch.cuda.is_available():
        print(json.dumps({"status": "cuda_unavailable", "torch": torch.__version__}))
        return 2
    config = ROOT / ".runtime/config.json"
    started = time.monotonic()
    with open(os.devnull, "w", encoding="utf-8") as sink, redirect_stdout(sink), redirect_stderr(sink):
        synthesize = load_engine(config)
    torch.cuda.synchronize()
    report = {"load_seconds": round(time.monotonic() - started, 3),
              "variant": "long" if long_sample else "standard", "cases": []}
    output = ROOT / ".runtime/smoke"
    output.mkdir(mode=0o700, exist_ok=True)
    cases = (
        ("short", (("zh", "你好，今天也请多关照。"),)),
        ("numbers", (("zh", "今天下午三点半出发，记得带上两瓶水。"),)),
        ("japanese", (("ja", "こんにちは。今日もよろしくお願いします。"),)),
        ("zh_ja", (("zh", "今天辛苦了。"), ("ja", "ゆっくり休んでくださいね。"))),
    )
    if long_sample:
        cases = (("zh_ja", (
            ("zh", "今天辛苦了，先放下手里的事情，喝一点水，慢慢休息一下。如果还有没做完的工作，也不用着急，我们可以一件一件来。等精神恢复了，再继续也不迟。"),
            ("ja", "今日はお疲れさまでした。温かいお茶を飲んで、少しゆっくりしましょう。急がなくても大丈夫です。明日も、あなたのペースで進んでいきましょう。"),
        )),)
    for label, script in cases:
        torch.cuda.reset_peak_memory_stats()
        started = time.monotonic()
        audio = validate_wav(synthesize(script))
        torch.cuda.synchronize()
        elapsed = time.monotonic() - started
        result = {"case": label, "status": audio.status, "seconds": round(elapsed, 3),
                  "audio_seconds": round(audio.duration, 3),
                  "peak_vram_mib": round(torch.cuda.max_memory_allocated() / 2**20)}
        if audio.status == "ok":
            target = output / (label + ".wav")
            target.write_bytes(audio.data)
            target.chmod(0o600)
        report["cases"].append(result)
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
    return 0 if all(row["status"] == "ok" for row in report["cases"]) else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--long", action="store_true", help="Generate only the longer Chinese/Japanese playback sample")
    args = parser.parse_args()
    try:
        sys.exit(main(long_sample=args.long))
    except Exception as error:
        print(json.dumps({"status": "failed", "error_type": type(error).__name__}))
        sys.exit(1)
