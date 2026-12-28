"""CLI equivalent of backend/train_model.py:  python -m app.ml.train"""
from app.ml.engine import engine

if __name__ == "__main__":
    info = engine.train()
    print(f"Trained {info['version']} metrics={info['metrics']}")
