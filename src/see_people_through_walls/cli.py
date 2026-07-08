import argparse
import json
from pathlib import Path

from .csi_detector import detect_motion, load_csi_from_csv, preprocess_csi, simulate_csi_trace


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Detect motion from Wi-Fi CSI data")
    parser.add_argument("--csv", type=str, help="Path to a CSV file containing CSI samples")
    parser.add_argument("--simulate", action="store_true", help="Use synthetic CSI data")
    parser.add_argument("--motion", action="store_true", help="Generate synthetic motion-like data")
    parser.add_argument("--samples", type=int, default=120, help="Number of synthetic samples")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if args.csv:
        trace = load_csi_from_csv(args.csv)
    elif args.simulate or args.motion:
        trace = simulate_csi_trace(num_samples=args.samples, motion=args.motion)
    else:
        trace = simulate_csi_trace(num_samples=args.samples, motion=False)

    features = preprocess_csi(trace)
    result = detect_motion(features)
    print(json.dumps({
        "samples": int(trace.shape[0]),
        "subcarriers": int(trace.shape[1]),
        "motion_detected": bool(result["motion_detected"]),
        "confidence": round(float(result["confidence"]), 3),
        "score": round(float(result["score"]), 3),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
