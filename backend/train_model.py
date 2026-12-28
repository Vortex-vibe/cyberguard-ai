"""Train Random Forest + Isolation Forest on the simulated sample.

Run from backend/:  python train_model.py
Artifacts land in ../trained_models/ (or $MODEL_DIR).
"""
from app.ml.engine import engine

if __name__ == "__main__":
    info = engine.train()
    print(f"Trained {info['version']}")
    print(f"Algorithm: {info['algorithm']}")
    print(f"Dataset: {info['dataset']}")
    print(f"Metrics (held-out simulated split): {info['metrics']}")
    print(f"Limitations: {info['limitations']}")
