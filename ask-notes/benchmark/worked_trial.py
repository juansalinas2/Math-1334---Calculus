"""Compare seven fixed student requests at the normal HTTP handler and blind the replies."""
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

from student_acceptance import digest, request

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "worked-requests-nov30.json"
EXPECTED_SHA = "a9b0a79341de80d575e6a6e2f82a36cf239841dcc034229b84f7f2ef77f979a7"
ARM_CAP = 46_000  # Three arms at most $0.138 total, plus room for one public API check.
OSS_MODEL = "openai.gpt-oss-120b-1:0"
# Oregon standard inference price list version 20261129014822, in USD billionths per token.
TOKEN_NANODOLLARS = {"us.amazon.nova-2-lite-v1:0": (330, 2750), OSS_MODEL: (150, 600)}


def capture(args, cases):
    if args.live and not os.environ.get("QUOTA_TABLE"):
        raise ValueError("A live arm requires the class's real QUOTA_TABLE.")
    sys.path.insert(0, str(args.app_dir.resolve()))
    import app

    opener = gzip.open if args.corpus.suffix == ".gz" else open
    with opener(args.corpus, "rt") as f:
        book = json.load(f)
    if any(row["target"] not in book or row["view"] not in book for row in cases):
        raise ValueError("Corpus does not match the frozen source locations.")
    args.out.mkdir(parents=True, exist_ok=False)
    original_client, original_reserve, original_settle = app.client, app.reserve_request, app.settle_request
    total = 0
    estimated = 0
    complete_usage = True

    def reserve(amount):
        nonlocal total
        if total + amount > ARM_CAP:
            raise RuntimeError("Arm model reservation limit reached.")
        month = original_reserve(amount) if args.live else "offline"
        if month:
            total += amount
        return month

    def settle(month, amount, usage):
        nonlocal total
        if args.live:
            original_settle(month, amount, usage)
        counts = [usage.get(k) for k in ("inputTokens", "outputTokens")]
        if all(type(n) is int and n >= 0 for n in counts):
            measured = app.cost_bound(*counts)
            total += measured - amount

    class Runtime:
        def converse(self, **kwargs):
            if args.oss_medium:
                kwargs["modelId"] = OSS_MODEL
                kwargs.pop("additionalModelRequestFields", None)
                # gpt-oss specifies effort through its system prompt. Preserve all course instructions.
                kwargs["system"] = [{"text": "Reasoning: medium\n\n" + kwargs["system"][0]["text"]},
                                    *kwargs["system"][1:]]
            elif args.nova_effort:
                if "nova-2" not in kwargs["modelId"]:
                    raise ValueError("The effort override only supports Nova 2.")
                extra = dict(kwargs.get("additionalModelRequestFields", {}))
                extra["reasoningConfig"] = {"type": "enabled", "maxReasoningEffort": args.nova_effort}
                kwargs["additionalModelRequestFields"] = extra
            info = {"model": kwargs["modelId"], "inference": kwargs.get("inferenceConfig", {}),
                    "additional": kwargs.get("additionalModelRequestFields", {})}
            if kwargs["modelId"] not in TOKEN_NANODOLLARS:
                raise ValueError("No verified Oregon rate for this model.")
            if args.oss_medium:
                info["system_effort"] = "medium"
            calls.append(info)
            if args.live:
                response = original_client("bedrock-runtime").converse(**kwargs)
            else:
                response = {"stopReason": "end_turn", "usage": {"inputTokens": 0, "outputTokens": 0},
                            "output": {"message": {"content": [{"text": "Offline probe only. [1]"}]}}}
            info.update(stop=response.get("stopReason"), usage=response.get("usage", {}))
            tokens = [info["usage"].get(k) for k in ("inputTokens", "outputTokens")]
            if all(type(n) is int and n >= 0 for n in tokens):
                info["estimated_price_nanodollars"] = sum(n * rate for n, rate in zip(tokens, TOKEN_NANODOLLARS[info["model"]]))
            return response

    def client(service):
        if service == "bedrock-runtime":
            return Runtime()
        return original_client(service) if args.live else object()

    with ExitStack() as stack:
        stack.enter_context(patch.dict(os.environ, {"CODE_HASH": hashlib.sha256(b"synthetic-benchmark").hexdigest()}))
        stack.enter_context(patch.object(app.responses, "issue", return_value="test-receipt"))
        stack.enter_context(patch.object(app.course_index, "corpus", return_value=book))
        stack.enter_context(patch.multiple(app, reserve_request=reserve, settle_request=settle, client=client))
        with (args.out / "answers.jsonl").open("x") as answers, (args.out / "usage.jsonl").open("x") as usage:
            for c in cases:
                calls = []
                before = total
                started = time.monotonic()
                event = {"routeKey": "POST /ask", "headers": {"x-class-code": "synthetic-benchmark"},
                         "body": json.dumps(request(c))}
                response = app.handler(event, None)
                reply = json.loads(response["body"])
                # Keep only the student-visible parts needed for grading.
                visible = {k: reply[k] for k in ("answer", "detail", "sources", "suggestedReading", "error") if k in reply}
                print(json.dumps({"id": c["id"], "status": response["statusCode"], "section": reply.get("section"),
                                  "reply": visible}, ensure_ascii=False), file=answers, flush=True)
                seconds = round(time.monotonic() - started, 3)
                costs = [call.get("estimated_price_nanodollars") for call in calls]
                invoice_estimate = sum(costs) if all(type(cost) is int for cost in costs) else None
                if invoice_estimate is None:
                    complete_usage = False
                else:
                    estimated += invoice_estimate
                print(json.dumps({"id": c["id"], "seconds": seconds, "calls": calls,
                                  "estimated_price_nanodollars": invoice_estimate,
                                  "model_microdollars": total - before}), file=usage, flush=True)
                print(c["id"], response["statusCode"], len(calls), "model calls,", total - before, "microdollars", flush=True)
                if response["statusCode"] != 200:
                    raise RuntimeError("Stopped after unsuccessful handler response. Completed rows and usage are preserved.")
    manifest = {"fixture": EXPECTED_SHA, "corpus": digest(args.corpus), "live": args.live,
                "model_microdollars": total, "model_cap_microdollars": ARM_CAP,
                "estimated_price_nanodollars": estimated if complete_usage else None,
                "price_list_region": "us-west-2", "price_list_version": "20261129014822",
                "code": {f.name: digest(f) for f in sorted(args.app_dir.glob("*.py"))}}
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


def mask(args, cases):
    arms, usage, mode, corpus_hash = [], [], set(), set()
    if len(set(p.resolve() for p in args.arms)) != len(args.arms) or len(args.arms) not in (2, 3):
        raise ValueError("Choose two or three distinct completed captures.")
    for d in args.arms:
        meta = json.loads((d / "manifest.json").read_text())
        rows = [json.loads(l) for l in (d / "answers.jsonl").read_text().splitlines()]
        usage_rows = [json.loads(l) for l in (d / "usage.jsonl").read_text().splitlines()]
        if meta["fixture"] != EXPECTED_SHA or [r["id"] for r in rows] != [r["id"] for r in cases]:
            raise ValueError("Partial or mismatched capture.")
        if [r["id"] for r in rows] != [r["id"] for r in usage_rows]:
            raise ValueError("Partial or mismatched usage.")
        mode.add(meta["live"])
        corpus_hash.add(meta["corpus"])
        arms.append(rows)
        usage.append(usage_rows)
    if len(mode) != 1 or len(corpus_hash) != 1:
        raise ValueError("Captures require the same corpus and sampling mode.")
    args.out.mkdir(parents=True, exist_ok=False)
    key = {}
    with (args.out / "scorecard.jsonl").open("x") as out, (args.out / "telemetry.jsonl").open("x") as metering:
        for i, c in enumerate(cases):
            indices = list(range(len(arms)))
            secrets.SystemRandom().shuffle(indices)
            key[c["id"]] = dict(zip("ABC", indices))
            card = {"case": c, **{label: arms[j][i] for label, j in key[c["id"]].items()}}
            print(json.dumps(card, ensure_ascii=False), file=out)
            trace = {"id": c["id"]}
            for label, j in key[c["id"]].items():
                record = usage[j][i]
                trace[label] = {"seconds": record["seconds"], "tokens": [call.get("usage", {}) for call in record["calls"]],
                                "quota_microdollars": record["model_microdollars"],
                                "estimated_price_nanodollars": record["estimated_price_nanodollars"]}
            print(json.dumps(trace), file=metering)
    (args.out / "key.json").write_text(json.dumps(key, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    run = sub.add_parser("capture")
    run.add_argument("--app-dir", required=True, type=Path, help="Prepared app incl. passages.json and checks.json")
    run.add_argument("--corpus", type=Path, required=True)
    run.add_argument("--out", type=Path, required=True)
    run.add_argument("--live", action="store_true", help="Call the selected app's actual metered inference provider.")
    variants = run.add_mutually_exclusive_group()
    variants.add_argument("--nova-effort", choices=("low", "medium"), help="Trial override for Nova 2 only")
    variants.add_argument("--oss-medium", action="store_true", help="Use gpt-oss-120b with medium reasoning in this experiment.")
    blind = sub.add_parser("mask")
    blind.add_argument("--out", type=Path, required=True)
    blind.add_argument("arms", type=Path, nargs="+")
    args = p.parse_args()
    if digest(FIXTURE) != EXPECTED_SHA:
        p.error("Frozen questions or grading criteria changed.")
    (capture if args.action == "capture" else mask)(args, json.loads(FIXTURE.read_text()))
