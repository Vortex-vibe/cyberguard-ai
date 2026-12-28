"""Deterministic simulated CIC-IDS2017-style dataset.

IMPORTANT: this is simulated sample data for development/demonstration,
clearly labelled as such everywhere it surfaces. It is NOT the real
CIC-IDS2017 dataset. Distributions for BENIGN vs BOT overlap on purpose
so holdout metrics are realistic rather than a trivial 100%.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

FEATURES: list[str] = [
    "Flow Duration", "Total Fwd Packets", "Total Backward Packets",
    "Total Length of Fwd Packets", "Total Length of Bwd Packets",
    "Flow Bytes/s", "Flow Packets/s", "Flow IAT Mean", "Fwd IAT Mean",
    "Bwd IAT Mean", "Packet Length Mean", "Packet Length Std",
    "SYN Flag Count", "ACK Flag Count", "PSH Flag Count", "RST Flag Count",
    "Average Packet Size", "Init_Win_bytes_forward",
    "Init_Win_bytes_backward", "Active Mean", "Idle Mean",
]
LABELS = ["BENIGN", "BOT"]


def _lognormal(rng, mean, sigma, n):
    return rng.lognormal(mean=np.log(max(mean, 1.0)), sigma=sigma, size=n)


def generate_dataset(n_rows: int = 4000, seed: int = 42, bot_ratio: float = 0.35) -> pd.DataFrame:
    """Seeded generator; BOT flows are shorter, faster, more regular,
    smaller-packet and SYN-heavy, with substantial overlap vs BENIGN."""
    rng = np.random.default_rng(seed)
    n_bot = int(n_rows * bot_ratio)
    n_ben = n_rows - n_bot
    frames = []
    for label, n in (("BENIGN", n_ben), ("BOT", n_bot)):
        bot = label == "BOT"
        fwd_pkts = np.maximum(1, np.round(_lognormal(rng, 18 if bot else 14, 0.9, n)))
        bwd_ratio = rng.normal(0.35 if bot else 0.85, 0.35, n).clip(0, 2)
        bwd_pkts = np.maximum(0, np.round(fwd_pkts * bwd_ratio))
        pkt_len = _lognormal(rng, 180 if bot else 620, 0.75, n).clip(40, 1500)
        duration = _lognormal(rng, 2.2e6 if bot else 9e6, 1.0, n).clip(100, 1.2e8)  # microseconds
        fwd_len = fwd_pkts * pkt_len * rng.normal(1.0, 0.15, n).clip(0.3, 2)
        bwd_len = bwd_pkts * pkt_len * rng.normal(1.1, 0.2, n).clip(0.2, 2.5)
        total_bytes = fwd_len + bwd_len
        total_pkts = fwd_pkts + bwd_pkts
        secs = np.maximum(duration / 1e6, 1e-4)
        iat = duration / np.maximum(total_pkts, 1)
        df = pd.DataFrame({
            "Flow Duration": duration,
            "Total Fwd Packets": fwd_pkts,
            "Total Backward Packets": bwd_pkts,
            "Total Length of Fwd Packets": fwd_len,
            "Total Length of Bwd Packets": bwd_len,
            "Flow Bytes/s": total_bytes / secs,
            "Flow Packets/s": total_pkts / secs,
            "Flow IAT Mean": iat * rng.normal(1.0, 0.2 if bot else 0.45, n).clip(0.1, 3),
            "Fwd IAT Mean": iat * rng.normal(1.1, 0.25 if bot else 0.5, n).clip(0.1, 3),
            "Bwd IAT Mean": iat * rng.normal(1.2, 0.3 if bot else 0.55, n).clip(0.1, 3),
            "Packet Length Mean": pkt_len,
            "Packet Length Std": pkt_len * rng.normal(0.35 if bot else 0.55, 0.2, n).clip(0.02, 1.5),
            "SYN Flag Count": rng.poisson(2.2 if bot else 0.7, n).clip(0, 12),
            "ACK Flag Count": np.maximum(0, np.round(total_pkts * rng.normal(0.25 if bot else 0.55, 0.2, n).clip(0, 1))),
            "PSH Flag Count": rng.poisson(0.5 if bot else 1.6, n).clip(0, 12),
            "RST Flag Count": rng.poisson(0.9 if bot else 0.25, n).clip(0, 10),
            "Average Packet Size": total_bytes / np.maximum(total_pkts, 1),
            "Init_Win_bytes_forward": rng.choice([0, 512, 1024, 4096, 8192, 16384, 64240, 65535],
                                                 size=n, p=[.08, .05, .07, .12, .18, .2, .15, .15] if bot
                                                 else [.03, .03, .05, .1, .17, .22, .2, .2]),
            "Init_Win_bytes_backward": rng.choice([0, 512, 1024, 4096, 8192, 16384, 64240, 65535],
                                                  size=n, p=[.3, .05, .07, .12, .16, .14, .08, .08] if bot
                                                  else [.05, .03, .05, .1, .17, .2, .2, .2]),
            "Active Mean": _lognormal(rng, 4e5 if bot else 1.2e6, 1.0, n),
            "Idle Mean": _lognormal(rng, 6e6 if bot else 2.5e6, 1.0, n),
        })
        # ~4% label noise via feature mixing keeps metrics honest.
        flip = rng.random(n) < 0.04
        df["Label"] = np.where(flip, "BOT" if not bot else "BENIGN", label)
        frames.append(df)
    out = pd.concat(frames, ignore_index=True).sample(frac=1.0, random_state=seed).reset_index(drop=True)
    return out[FEATURES + ["Label"]]


def sample_csv_text(n_rows: int = 120, seed: int = 7) -> str:
    return generate_dataset(n_rows=n_rows, seed=seed).to_csv(index=False)


if __name__ == "__main__":  # generator script: writes datasets/sample_traffic.csv
    from app.core.config import settings

    path = settings.dataset_path / "sample_traffic.csv"
    path.write_text(sample_csv_text(), encoding="utf-8")
    print(f"Wrote {path} (simulated sample data)")
