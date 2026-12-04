from __future__ import annotations
import argparse
import json
from pathlib import Path
from .schemas import RationAnalysisRequest, FormulationRequest
from .engine import analyze, formulate


def main():
    parser = argparse.ArgumentParser(description="Adineh reference CLI")
    parser.add_argument("command", choices=["analyze", "formulate"])
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    payload = json.loads(args.input.read_text(encoding="utf-8"))
    if args.command == "analyze":
        result = analyze(RationAnalysisRequest.model_validate(payload))
    else:
        result = formulate(FormulationRequest.model_validate(payload))
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
