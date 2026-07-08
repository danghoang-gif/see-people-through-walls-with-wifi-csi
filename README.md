# See People Through Walls with Wi‑Fi CSI

This repository contains a practical prototype for detecting human motion or presence from Wi‑Fi CSI data. The project is designed as a starter implementation that can work with exported CSV data from CSI-capable hardware or with synthetic demo traces.

## What it does

- Loads CSI samples from CSV files.
- Preprocesses the signal amplitude.
- Computes a simple motion score.
- Detects whether motion is likely present.
- Offers both a CLI and a Streamlit demo interface.

## Project structure

- src/see_people_through_walls/csi_detector.py: core CSI processing logic.
- src/see_people_through_walls/cli.py: command-line interface.
- src/see_people_through_walls/streamlit_app.py: browser-based demo UI.
- samples/: example CSI CSV files for static and motion cases.
- tests/test_wifi_csi_detector.py: unit tests for the detector.

## Quick start

1. Create and activate a Python environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Run the CLI demo:

```bash
python app.py --simulate --motion
```

4. Launch the Streamlit web demo:

```bash
streamlit run src/see_people_through_walls/streamlit_app.py
```

## Real Wi‑Fi CSI workflow

For real hardware, collect CSI traces from a compatible device and export them as CSV with one sample per row and one subcarrier per column. The project expects that format directly.

Recommended directions for real-world use:
- Use a Linux-based CSI collection setup with compatible Wi‑Fi NICs.
- Collect baseline data when the room is static.
- Compare motion and no-motion traces.
- Improve the detector with filtering, FFT-based features, or machine learning.

## Testing

```bash
python -m pytest -q tests/test_wifi_csi_detector.py
```

## License

This project is released under the MIT License.