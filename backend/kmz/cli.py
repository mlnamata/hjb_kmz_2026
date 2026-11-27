"""CLI:  python -m kmz.cli <příkaz>

  predict   [--data DIR] [--out FILE] [--method rules|llm|ensemble]   -> JSONL predikcí
  eval      --labels CSV [--pred FILE]                               -> metriky + confusion matrix
  silver    [--data DIR] [--out CSV]                                  -> silver labely z pravidel
  show      CASE_ID                                                   -> lidsky čitelný výpis případu
  rules-check                                                         -> validace config/cdc_rules.yaml
  export-web [--out DIR]                                              -> statická demo data pro web (fallback)
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "raw" / "synthetic"
PROC = ROOT / "data" / "processed"


def _predict_one(case, method: str):
    from .rules import classify

    if method == "rules":
        return classify(case)
    from .ensemble import ensemble_predict

    return ensemble_predict(case, use_llm=(method in ("llm", "ensemble")), llm_only=(method == "llm"))


def cmd_predict(a):
    from .parser import iter_cases

    out = Path(a.out or PROC / f"predictions_{a.method}.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with open(out, "w", encoding="utf-8") as f:
        for case in iter_cases(a.data):
            if a.limit and n >= a.limit:
                break
            p = _predict_one(case, a.method)
            f.write(p.model_dump_json() + "\n")
            n += 1
            if n % 50 == 0:
                print(f"  {n} případů…", file=sys.stderr)
    print(f"OK: {n} predikcí -> {out}")


def cmd_eval(a):
    from .evaluate import evaluate, format_report, load_labels

    labels = load_labels(a.labels)
    preds = {}
    with open(a.pred or PROC / "predictions_rules.jsonl", encoding="utf-8") as f:
        for line in f:
            p = json.loads(line)
            preds[p["case_id"]] = p
    rep = evaluate(preds, labels)
    print(format_report(rep))
    if a.json:
        Path(a.json).write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")


def cmd_silver(a):
    from .parser import iter_cases
    from .rules import classify

    out = Path(a.out or PROC / "silver_labels.csv")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["case_id", "grade", "confidence", "needs_review", "complications"])
        for case in iter_cases(a.data):
            p = classify(case)
            w.writerow([p.case_id, p.grade, p.confidence, int(p.needs_review),
                        " | ".join(f"D+{c.day} {c.label} [{c.grade}]" for c in p.complications)])
    print(f"OK -> {out}  (SILVER = pravidla, ne expertní label! Na eval jen jako sanity check.)")


def cmd_show(a):
    from .parser import load_case
    from .rules import classify

    path = next(Path(a.data).glob(f"{a.case_id}_*.xml"))
    case = load_case(path)
    p = classify(case)
    print(json.dumps(case.summary(), ensure_ascii=False))
    print(f"\n=> {p.grade}  (jistota {p.confidence}, CCI {p.cci}, review={p.needs_review})")
    for c in p.complications:
        print(f"  - D+{c.day} {c.label}: {c.grade}  [{c.source}]  {c.rationale}")
        for e in c.evidence:
            print(f"      „{e.quote[:160]}“  ({e.doc_type} {e.when})")
    for fl in p.flags:
        print(f"  ! {fl.severity}: {fl.message}")
    print("\nTrace:\n  " + "\n  ".join(p.reasoning_trace))


def cmd_rules_check(_a):
    from .rules import Rules

    r = Rules.load()
    print(f"OK: {len(r.catalog)} položek katalogu, {len(r.interventions)} detektorů zásahů.")


def cmd_export_web(a):
    from .service import Service

    svc = Service(a.data)
    out = Path(a.out or ROOT / "web" / "public" / "demo")
    out.mkdir(parents=True, exist_ok=True)
    rows = svc.list_cases()
    ids = [c["case_id"] for c in rows]
    pick = ids if a.all else svc.showcase_ids(a.n)
    # demo fronta = jen případy, které mají exportovaný detail (jinak by klik skončil chybou); statistiky jsou za všechny
    keep = set(pick)
    (out / "cases.json").write_text(json.dumps([r for r in rows if r["case_id"] in keep], ensure_ascii=False), encoding="utf-8")
    (out / "case").mkdir(exist_ok=True)
    for cid in pick:
        (out / "case" / f"{cid}.json").write_text(json.dumps(svc.case_detail(cid), ensure_ascii=False), encoding="utf-8")
    (out / "stats.json").write_text(json.dumps(svc.stats(), ensure_ascii=False), encoding="utf-8")
    print(f"OK: {len(pick)} detailů -> {out}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="kmz")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("predict"); p.add_argument("--data", default=DATA); p.add_argument("--out"); p.add_argument("--limit", type=int)
    p.add_argument("--method", default="rules", choices=["rules", "llm", "ensemble"]); p.set_defaults(fn=cmd_predict)
    p = sub.add_parser("eval"); p.add_argument("--labels", required=True); p.add_argument("--pred"); p.add_argument("--json"); p.set_defaults(fn=cmd_eval)
    p = sub.add_parser("silver"); p.add_argument("--data", default=DATA); p.add_argument("--out"); p.set_defaults(fn=cmd_silver)
    p = sub.add_parser("show"); p.add_argument("case_id"); p.add_argument("--data", default=DATA); p.set_defaults(fn=cmd_show)
    p = sub.add_parser("rules-check"); p.set_defaults(fn=cmd_rules_check)
    p = sub.add_parser("export-web"); p.add_argument("--data", default=DATA); p.add_argument("--out"); p.add_argument("--n", type=int, default=40)
    p.add_argument("--all", action="store_true"); p.set_defaults(fn=cmd_export_web)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
