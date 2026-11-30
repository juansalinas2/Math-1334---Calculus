# Can Ask finish the exercise a student requested?

The seven synthetic questions in [the fixed fixture](worked-requests-nov30.json) test numbered solutions and the difference between asking for a complete answer and for one hint. One case reproduces a student-reported phrase. Two send exactly the same question on different pages. A separate optimization problem requires a global justification. These cases include previously observed exercises. They constitute a targeted regression check and small model comparison.

## What the routing test found

On the same frozen 499-passage index, the November 29 release (`8562a5e`) selected the intended exercise in 5 of 7 requests. The revised code selected it in 7 of 7. The two misses used the same words, “what's the solution to 6b?”, on the §2.7 Exam practice page and the related-rates lecture. The old code selected an unrelated l'Hôpital exercise both times. The new code selected the exam's problem 6 and the conical tank, respectively. These counts measure retrieval only.

The earlier live release answered “solution to problem 12 a” correctly on one replay from Exam 3 review, obtaining 1. The shorter “solution to 12(a)” reproduced the wrong-exercise bug in an offline check. Keep the selection checks separate from grading the reasoning shown to the student.

## Reproduce the comparison

Use the same published course index and run each arm in a separate process. Each app directory needs its production modules, course checks and passages. The harness sends the normal class-code-authenticated request shape through the Lambda handler. It substitutes a synthetic code and suppresses only the test feedback receipt. Supplies used by the tutor, including its retrieval state, prompt and model response checks, come from the selected application code.

```sh
python3 worked_trial.py capture --app-dir "$BASELINE" --corpus "$COURSE" --out base --live
python3 worked_trial.py capture --app-dir "$CANDIDATE" --corpus "$COURSE" --out candidate --live
python3 worked_trial.py capture --app-dir "$CANDIDATE" --corpus "$COURSE" --out model --live --oss-medium
python3 worked_trial.py mask --out grade base candidate model
```

Without `--live`, the script exercises the same routing and masking with a synthetic model response and no AWS calls. A live run requires the existing class quota table, valid inference permissions, and a fresh output directory. Each arm can reserve at most $0.046 for model use. The three-arm ceiling is $0.138, leaving room within $0.15 for one separately bounded public-endpoint check. A failed request stops its capture. Inspect its retained usage before retrying; a fresh directory starts a new arm allowance.

## Grade

1. Read only `grade/scorecard.jsonl`. Each case assigns random A/B/C labels. Award one point each for the correct primary passage, the case's mathematics and the case's teaching criterion. Accept equivalent valid methods and notation. A consequential wrong mathematical assertion fails the math criterion even if a later sentence gives the right number.
2. Record all three marks, a brief reason, and whether the response passed all three. A precise hint can pass the hint case; giving only a hint when the student requests a solution fails the teaching criterion. Lock the grades before opening `key.json` or `telemetry.jsonl`.
3. Count paired wins, losses and ties; report raw totals out of seven. Record latencies, model calls and token counts separately. A deterministic answer uses zero model tokens. Costs based on observed usage and the dated Oregon price list are estimates for inference before credits; the app's separate conservative quota charge protects its allowance. Neither measure establishes an account bill.

One sample per question measures the behavior observed in this comparison. It does not establish reliable reproduction of an intermittent failure or effectiveness for real students. A public smoke test and a handler experiment can produce different answers to the same text.
