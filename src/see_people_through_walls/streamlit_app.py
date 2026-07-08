from pathlib import Path
from typing import Optional

import numpy as np
import streamlit as st

from .csi_detector import (
    detect_motion,
    load_csi_from_csv,
    preprocess_csi,
    simulate_csi_trace,
)


ROOT = Path(__file__).resolve().parents[2]
SAMPLES = ROOT / "samples"


def load_trace(uploaded_file: Optional[object] = None, sample_name: Optional[str] = None) -> np.ndarray:
    if uploaded_file is not None:
        return load_csi_from_csv(uploaded_file)

    if sample_name == "motion":
        return load_csi_from_csv(str(SAMPLES / "motion_csi.csv"))

    if sample_name == "static":
        return load_csi_from_csv(str(SAMPLES / "static_csi.csv"))

    return simulate_csi_trace(num_samples=120, motion=False)


def run_app() -> None:
    st.set_page_config(page_title="Wi‑Fi CSI Motion Detector", page_icon="📡", layout="wide")
    st.title("Wi‑Fi CSI Motion Detector")
    st.write(
        "Prototype phát hiện chuyển động hoặc có người bằng dữ liệu CSI Wi‑Fi. "
        "Bạn có thể tải file CSV CSI hoặc dùng dữ liệu mẫu." 
    )

    uploaded_file = st.file_uploader("Tải file CSI CSV", type=["csv"])
    sample_choice = st.selectbox(
        "Hoặc chọn mẫu dữ liệu",
        ["synthetic", "motion", "static"],
        index=0,
    )

    trace = load_trace(uploaded_file=uploaded_file, sample_name=sample_choice)
    features = preprocess_csi(trace)
    result = detect_motion(features)

    st.subheader("Kết quả")
    st.metric("Phát hiện chuyển động", "Có" if result["motion_detected"] else "Không")
    st.metric("Độ tin cậy", f"{result['confidence']:.2f}")
    st.metric("Điểm tín hiệu", f"{result['score']:.2f}")

    mean_amplitude = features["amplitudes"].mean(axis=0)
    st.subheader("Biểu đồ CSI")
    st.line_chart(mean_amplitude)

    st.info(
        "Mô hình này dùng quy tắc thống kê đơn giản cho demo. Với thiết bị CSI thật, bạn có thể thay bằng xử lý tín hiệu chuyên sâu hơn."
    )


if __name__ == "__main__":
    run_app()
