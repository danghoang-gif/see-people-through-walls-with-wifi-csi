import csv
from io import StringIO
from pathlib import Path
from typing import Dict, List, TextIO, Union

import numpy as np


def load_csi_from_csv(csv_path: Union[str, Path, TextIO]) -> np.ndarray:
    """Load CSI samples from a CSV file or file-like object.

    The CSV is expected to have one sample per row and one subcarrier per column.
    """
    rows: List[List[float]] = []

    if hasattr(csv_path, "read"):
        content = csv_path.read()
        if isinstance(content, bytes):
            content = content.decode("utf-8")
        stream = StringIO(content)
        reader = csv.reader(stream)
        for row in reader:
            if not row:
                continue
            if row[0].startswith("#"):
                continue
            try:
                rows.append([float(value) for value in row])
            except ValueError:
                continue
    else:
        path = Path(csv_path)
        with path.open("r", newline="", encoding="utf-8") as handle:
            reader = csv.reader(handle)
            for row in reader:
                if not row:
                    continue
                if row[0].startswith("#"):
                    continue
                try:
                    rows.append([float(value) for value in row])
                except ValueError:
                    continue

    if not rows:
        raise ValueError(f"No CSI samples found in {csv_path}")
    return np.asarray(rows, dtype=float)


def preprocess_csi(trace: np.ndarray) -> Dict[str, np.ndarray]:
    """Normalize CSI trace and compute simple motion features."""
    if trace.ndim != 2:
        raise ValueError("CSI trace must be a 2D array")

    amplitudes = np.abs(trace)
    mean = amplitudes.mean(axis=0)
    centered = amplitudes - mean
    std = centered.std(axis=0)
    diffed = np.diff(amplitudes, axis=0)
    dynamic_variation = np.mean(np.std(diffed, axis=0))
    variance = np.mean(std**2)
    power = np.mean(centered**2)

    return {
        "amplitudes": amplitudes,
        "centered": centered,
        "std": std,
        "variance": np.array([variance]),
        "power": np.array([power]),
        "dynamic_variation": np.array([dynamic_variation]),
    }


def detect_motion(features: Dict[str, np.ndarray]) -> Dict[str, float]:
    """Rule-based motion detector based on CSI variability."""
    variance = float(features["variance"][0])
    power = float(features["power"][0])
    dynamic_variation = float(features["dynamic_variation"][0])
    score = dynamic_variation * 2.5
    motion_detected = score > 0.2
    confidence = min(1.0, score / 0.5)

    return {
        "motion_detected": motion_detected,
        "confidence": confidence,
        "score": score,
    }


def simulate_csi_trace(num_samples: int = 120, motion: bool = False) -> np.ndarray:
    """Create a synthetic CSI trace for demo and testing purposes."""
    rng = np.random.default_rng(7)
    base = np.linspace(1.0, 1.8, num_samples)[:, None]
    if motion:
        noise = rng.normal(0, 0.15, size=(num_samples, 3))
        drift = np.sin(np.linspace(0, 4 * np.pi, num_samples))[:, None] * np.array([0.25, 0.18, 0.2])
        return base + noise + drift
    noise = rng.normal(0, 0.03, size=(num_samples, 3))
    return base + noise
