"""Metriky dle zadání: accuracy, macro-F1, per-class P/R/F1, confusion matrix (+ coverage při abstenci).

Labely: CSV `case_id,grade` (grade v libovolném zápisu – normalizuje se přes cdc.normalize).
"""
from __future__ import annotations

import csv
from pathlib import Path

from . import cdc


def load_labels(path: str | Path) -> dict[str, str]:
    """Podporuje formát FN Brno (`pseudonym;operation;dindo_clavien;grade;dindo_clavien_raw;...`) i `case_id,grade`."""
    out = {}
    with open(path, encoding="utf-8-sig") as f:
        sample = f.read(2048)
        f.seek(0)
        delim = ";" if sample.count(";") > sample.count(",") else ","
        for row in csv.DictReader(f, delimiter=delim):
            cid = (row.get("pseudonym") or row.get("case_id") or "").strip()
            g = cdc.normalize(row.get("grade") or row.get("cdc") or row.get("label"))
            if g is None and row.get("dindo_clavien", "").strip().isdigit():  # 0..7 -> 0,I,II,IIIa,IIIb,IVa,IVb,V
                g = cdc.GRADES[int(row["dindo_clavien"])]
            if cid and g:
                out[cid] = g
    return out


def load_label_details(path: str | Path) -> dict[str, dict]:
    """Celé řádky labelů (vč. dindo_clavien_raw – textový popis komplikace od experta)."""
    with open(path, encoding="utf-8-sig") as f:
        sample = f.read(2048)
        f.seek(0)
        delim = ";" if sample.count(";") > sample.count(",") else ","
        return {(r.get("pseudonym") or r.get("case_id")).strip(): r for r in csv.DictReader(f, delimiter=delim)}


def metrics(y_true: list[str], y_pred: list[str], classes: list[str] | None = None) -> dict:
    classes = classes or [g for g in cdc.GRADES if g in set(y_true) | set(y_pred)]
    idx = {c: i for i, c in enumerate(classes)}
    cm = [[0] * len(classes) for _ in classes]
    for t, p in zip(y_true, y_pred):
        if t in idx and p in idx:
            cm[idx[t]][idx[p]] += 1
    per = {}
    f1s = []
    for c, i in idx.items():
        tp = cm[i][i]
        fp = sum(cm[r][i] for r in range(len(classes))) - tp
        fn = sum(cm[i]) - tp
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        support = sum(cm[i])
        per[c] = {"precision": round(prec, 3), "recall": round(rec, 3), "f1": round(f1, 3), "support": support}
        if support:
            f1s.append(f1)
    n = len(y_true)
    acc = sum(t == p for t, p in zip(y_true, y_pred)) / n if n else 0.0
    # "within one" – klinicky užitečná tolerance (sousední stupeň)
    w1 = sum(abs(cdc.rank(t) - cdc.rank(p)) <= 1 for t, p in zip(y_true, y_pred)) / n if n else 0.0
    return {
        "n": n,
        "accuracy": round(acc, 4),
        "macro_f1": round(sum(f1s) / len(f1s), 4) if f1s else 0.0,
        "within_one": round(w1, 4),
        "classes": classes,
        "confusion_matrix": cm,
        "per_class": per,
    }


def evaluate(preds: dict[str, dict], labels: dict[str, str], classes: list[str] | None = None) -> dict:
    """preds: case_id -> {grade, abstain, confidence}. Abstence se počítají zvlášť (coverage)."""
    ids = [i for i in labels if i in preds]
    full = metrics([labels[i] for i in ids], [preds[i]["grade"] for i in ids], classes)
    kept = [i for i in ids if not preds[i].get("abstain")]
    sel = metrics([labels[i] for i in kept], [preds[i]["grade"] for i in kept], classes)
    return {"all": full, "answered": sel, "coverage": round(len(kept) / len(ids), 4) if ids else 0.0,
            "missing_predictions": [i for i in labels if i not in preds]}


def format_report(rep: dict) -> str:
    a = rep["all"]
    lines = [f"n={a['n']}  accuracy={a['accuracy']:.3f}  macro-F1={a['macro_f1']:.3f}  within-one={a['within_one']:.3f}  "
             f"coverage={rep['coverage']:.2f}  (answered acc={rep['answered']['accuracy']:.3f})", ""]
    cls = a["classes"]
    lines.append("true\\pred " + " ".join(f"{c:>5}" for c in cls))
    for c, row in zip(cls, a["confusion_matrix"]):
        lines.append(f"{c:>9} " + " ".join(f"{v:>5}" for v in row))
    lines.append("")
    for c, m in a["per_class"].items():
        lines.append(f"{c:>5}: P={m['precision']:.2f} R={m['recall']:.2f} F1={m['f1']:.2f} n={m['support']}")
    return "\n".join(lines)
