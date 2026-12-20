"""Versioned model configurations and the production predictor.

registry.json keeps every version: model, feature groups, data period, measured metrics,
reason for change. The production predictor is pickled with its version id so every
live prediction records exactly which model produced it.
"""
from __future__ import annotations

import hashlib
import json
import pickle
from datetime import datetime, timezone

from config.settings import MODELS

REG = MODELS / "registry.json"


def load() -> dict:
    return json.loads(REG.read_text()) if REG.exists() else {"versions": [], "production": None, "hypotheses": {}}


def save(reg: dict) -> None:
    MODELS.mkdir(parents=True, exist_ok=True)
    REG.write_text(json.dumps(reg, indent=1, default=str))


def register(model: str, groups, metrics: dict, reason: str, data_period: str) -> str:
    reg = load()
    vid = f"v{len(reg['versions']) + 1:03d}-" + hashlib.sha1(f"{model}{groups}{data_period}".encode()).hexdigest()[:6]
    prev = reg["production"]
    reg["versions"].append({"id": vid, "model": model, "groups": groups, "metrics": metrics, "reason": reason,
                            "data_period": data_period, "previous": prev,
                            "created_utc": datetime.now(timezone.utc).isoformat()})
    reg["production"] = vid
    save(reg)
    return vid


def save_predictor(predictor, vid: str) -> None:
    MODELS.mkdir(parents=True, exist_ok=True)
    with open(MODELS / "production.pkl", "wb") as f:
        pickle.dump({"version": vid, "predictor": predictor}, f)


def load_predictor():
    p = MODELS / "production.pkl"
    if not p.exists():
        return None, None
    with open(p, "rb") as f:
        d = pickle.load(f)  # our own artifact, written by train workflow
    return d["version"], d["predictor"]
