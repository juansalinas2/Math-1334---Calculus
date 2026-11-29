"""Replay fixed student turns through the course router, then mask two captures for grading."""
import argparse
from contextlib import ExitStack
import gzip
import hashlib
import json
import os
from pathlib import Path
import secrets
import sys
import time
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SUITES = {"justification-nov29": "ca488bbada70d0fa85a39dad3bdb07db0e70125e99a72b0dc65d201bbe61dba6",
          "student-acceptance": "eea9ac9a74d23287edef8f5c8504e595478e57b7b91992b5452e49ec609d3984",
          "transfer-nov29": "e73842dd35dac6a48431bdbc8d0c69d7c2f3f0e0fbb482f706464920cd39bade",
          "validation-nov29": "e2c96c42d4a835e7dbe72c482dafeda27f721944c6eeccfc664ee1851f97b279"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_cases(suite):
    path = HERE / (suite + ".json")
    if digest(path) != SUITES[suite]:
        raise ValueError("Frozen student acceptance fixture has changed.")
    return json.loads(path.read_text())


def request(row):
    view = row["view"]
    return {"mode": "course", "page": view.split("#")[0], "section": row.get("section", view),
            "view": view, "previousView": row.get("previousView", ""), "history": row.get("history", []),
            "question": row["question"]}


def capture_reply(app, payload):
    event = {"routeKey": "POST /ask", "headers": {"x-class-code": "synthetic-benchmark"},
             "body": json.dumps(payload)}
    response = app.handler(event, None)
    result = json.loads(response["body"])
    if response["statusCode"] != 200:
        raise RuntimeError(f"Student request returned {response['statusCode']}: {result.get('error')}")
    result.pop("exchange", None)
    result.pop("receipt", None)
    return result["section"], result


def replay(args, cases):
    sys.path.insert(0, str(args.app_dir.resolve()))
    import app

    bundled = args.app_dir / "course.json"
    book_path = args.corpus or (bundled if bundled.exists() else HERE / "corpus.json.gz")
    opener = gzip.open if book_path.suffix == ".gz" else open
    with opener(book_path, "rt") as stream:
        book = json.load(stream)
    for row in cases:
        payload = request(row)
        required = [row["target"], payload["page"], payload["section"], payload["view"]]
        required.extend(t["section"] for t in payload["history"])
        if payload["previousView"]:
            required.append(payload["previousView"])
        for key in required:
            if key not in book:
                raise ValueError(f"{row['id']} missing corpus entry {key}")

    hits = 0
    used = 0
    original_reserve, original_settle = app.reserve_request, app.settle_request

    def reserve(amount):
        nonlocal used
        if used + amount > 50_000:
            raise RuntimeError("Capture reached its five-cent model reservation limit.")
        month = original_reserve(amount)
        if month:
            used += amount
        return month

    def settle(month, amount, usage):
        nonlocal used
        original_settle(month, amount, usage)
        counts = [usage.get(name) for name in ("inputTokens", "outputTokens")]
        if all(type(n) is int and n >= 0 for n in counts):
            used -= max(0, amount - app.cost_bound(*counts))

    with ExitStack() as stack:
        # index() builds through corpus(), so this also works with a standalone gzip snapshot.
        stack.enter_context(patch.object(app.course_index, "corpus", return_value=book))
        # Use the real student entry point and figure attachment, without persisting a synthetic receipt.
        code_hash = hashlib.sha256(b"synthetic-benchmark").hexdigest()
        stack.enter_context(patch.dict(os.environ, {"CODE_HASH": code_hash}))
        stack.enter_context(patch.object(app.responses, "issue", return_value="benchmark"))
        stack.enter_context(patch.object(app, "passages", return_value={}))
        if args.live:
            if not os.environ.get("QUOTA_TABLE"):
                raise ValueError("A metered run requires QUOTA_TABLE for the real monthly reservation.")
            args.live.mkdir(parents=True, exist_ok=False)
            out = stack.enter_context((args.live / "answers.jsonl").open("x"))
            stack.enter_context(patch.multiple(app, reserve_request=reserve, settle_request=settle))
        else:
            # Fail closed if a new branch tries to call AWS before the generation boundary.
            stack.enter_context(patch.object(app, "client", return_value=object()))
            stack.enter_context(patch.object(app, "generate", return_value={"answer": "offline probe", "sources": []}))
        for row in cases:
            payload = request(row)
            started = time.monotonic()
            key, reply = capture_reply(app, payload)
            correct = key == row["target"]
            hits += correct
            print(f"{row['id']} {'OK' if correct else 'MISS'}  {key}")
            if args.live:
                print(json.dumps({"id": row["id"], "section": key, "reply": reply,
                                  "seconds": round(time.monotonic() - started, 2)}, ensure_ascii=False),
                      file=out, flush=True)
    print(f"Primary passage: {hits}/{len(cases)}")
    if args.live:
        metadata = {"fixture": SUITES[args.suite], "corpus": digest(book_path), "model": app.MODEL,
                    "code": {p.name: digest(p) for p in sorted(args.app_dir.glob("*.py"))},
                    "model_microdollars": used}
        (args.live / "manifest.json").write_text(json.dumps(metadata, indent=2))
        print(f"Model usage at configured rates: ${used / 1_000_000:.5f}.")
    return hits == len(cases)


def mask(args, cases):
    results = []
    for directory in args.blind:
        meta = json.loads((directory / "manifest.json").read_text())
        rows = [json.loads(line) for line in (directory / "answers.jsonl").read_text().splitlines()]
        if meta["fixture"] != SUITES[args.suite] or [r["id"] for r in rows] != [r["id"] for r in cases]:
            raise ValueError(f"Incompatible or partial capture in {directory}")
        results.append(rows)
    if args.blind[0].resolve() == args.blind[1].resolve():
        raise ValueError("Specify two distinct capture directories.")
    args.out.mkdir(parents=True, exist_ok=False)
    labels = {}
    with (args.out / "scorecard.jsonl").open("x") as out:
        for case, first, second in zip(cases, *results):
            a = secrets.randbelow(2)
            pair = [first, second]
            labels[case["id"]] = "first" if a == 0 else "second"
            card = {"case": case, "A": pair[a], "B": pair[1-a]}
            print(json.dumps(card, ensure_ascii=False), file=out)
    (args.out / "key.json").write_text(json.dumps({"A": labels}, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--suite", choices=sorted(SUITES), default="student-acceptance")
    p.add_argument("--app-dir", type=Path, default=HERE.parent)
    p.add_argument("--corpus", type=Path, help="Override the selected app's course.json with JSON or gzip.")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--live", metavar="FRESH_DIR", type=Path, help="Use the budgeted model and save replies.")
    group.add_argument("--blind", nargs=2, metavar=("FIRST", "SECOND"), type=Path, help="Mask two completed captures.")
    p.add_argument("--out", type=Path, help="Fresh directory for a masked scorecard and its separate key.")
    args = p.parse_args()
    if bool(args.blind) != bool(args.out):
        p.error("--blind requires --out; otherwise omit --out")
    cases = load_cases(args.suite)
    if args.blind:
        mask(args, cases)
    else:
        sys.exit(0 if replay(args, cases) else 1)
