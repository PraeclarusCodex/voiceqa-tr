"""Local tools. Only the explicit stt command displays raw text."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from .contracts import MAX_JSON, from_json
from .models import MODELS, model_root
from .turkish import spoken


def _read(path, limit):
    with path.open("rb") as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError("file too large")
    return data


def main():
    parser = argparse.ArgumentParser(prog="voiceqa")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("normalize", help="read one synthetic phrase from stdin")
    tts = sub.add_parser("tts", help="synthesize a synthetic phrase on stdin to a new file")
    tts.add_argument("output", type=Path)
    tts.add_argument("--voice", type=Path)
    sub.add_parser("fetch").add_argument("model", choices=MODELS)
    sub.add_parser("qa").add_argument("input", type=Path)
    for cmd in ["analyse", "stt"]:
        tool = sub.add_parser(cmd)
        tool.add_argument("input", type=Path)
        tool.add_argument("--engine", choices=["reference", "faster"], default="reference")
        tool.add_argument(
            "--model",
            choices=[*MODELS, "cascade"] if cmd == "analyse" else list(MODELS),
            default="base",
        )
        tool.add_argument(
            "--layout", choices=["customer-left", "agent-left", "unknown"], default="unknown"
        )
        if cmd == "stt":
            tool.add_argument(
                "--show-text",
                action="store_true",
                required=True,
                help="print raw text to this terminal",
            )
    args = parser.parse_args()
    try:
        if args.cmd == "qa":
            result = from_json(_read(args.input, MAX_JSON))
        elif args.cmd == "normalize":
            result = {"spoken": spoken(sys.stdin.read(423))}
        elif args.cmd == "fetch":
            model_root(args.model, download=True)
            result = {"verified": args.model}
        elif args.cmd == "tts":
            from .speech import speak

            audio = speak(sys.stdin.read(423), args.voice)
            with args.output.open("xb") as f:
                f.write(audio)
            result = {"bytes": len(audio)}
        else:
            from .pipeline import analyse, cascade, decode_channels
            from .speech import MAX_BYTES, backend, read_wav

            payload = _read(args.input, MAX_BYTES)
            model = backend(args.engine, "base" if args.model == "cascade" else args.model)
            if args.cmd == "analyse":
                result = (
                    cascade(payload, model, backend(args.engine, "small"), args.layout)
                    if args.model == "cascade"
                    else analyse(payload, model, args.layout)
                )
            else:
                from dataclasses import asdict

                duration, turns, flags = decode_channels(read_wav(payload), model, args.layout)
                result = {
                    "turns": [asdict(t) for t in turns],
                    "duration_ms": duration,
                    "flags": sorted(flags),
                }
            result.update(model=args.model, engine=args.engine)
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    except FileExistsError:
        parser.error("output already exists")
    except FileNotFoundError:
        parser.error("missing file, TTS command or model. See README setup and fetch")
    except ImportError:
        parser.error("missing dependency. See README extras")
    except (ValueError, RecursionError, TypeError, subprocess.SubprocessError, OSError):
        parser.error("invalid input or local engine failure. See README for supported formats")


if __name__ == "__main__":
    main()
