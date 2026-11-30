# Can Ask finish the exercise a student requested?

The seven synthetic questions in [the fixed fixture](worked-requests-nov30.json) test numbered solutions and the difference between asking for a complete answer and for one hint. One case reproduces a student-reported phrase. Two send exactly the same question on different pages. A separate optimization problem requires a global justification. These cases include previously observed exercises. They constitute a targeted regression check and small model comparison.

## November 30 release decision

Keep **Amazon Nova 2 Lite with page-aware exercise selection**. Two independent reviewers graded the 21 student-visible replies with model names hidden. They agreed on every mark. A full pass required the right exercise, correct mathematics and the amount of help requested.

| Configuration | Right exercise | Correct math | Requested help | Full pass | Median reply time | Inference for 7 replies |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Previous retrieval, Nova 2 Lite | 5/7 | 5/7 | 5/7 | 5/7 | 3.8 s | $0.0144 |
| Page-aware retrieval and focused prompt, Nova 2 Lite | 7/7 | 7/7 | 7/7 | **7/7** | 4.6 s | $0.0152 |
| Same retrieval and prompt, gpt-oss-120b | 7/7 | 5/7 | 6/7 | 5/7 | 5.9 s | $0.0039 |

The revised Nova tutor fixed both wrong-page answers to “what's the solution to 6b?” and preserved the five earlier passes. With the same retrieval, gpt-oss-120b found both exercises. On Exam 3 problem 12(a) it stated the limit and left the decisive differentiation to the student, who had requested a complete solution. On the flyer problem it found the correct outer dimensions, $12$ by $18$ cm, but gave an incorrect second derivative. All three configurations honored the request for a single hint on 11(c).

At 50 questions per week across the class, projecting the revised Nova sample gives **$0.47 per month for model inference** (about 217 monthly replies at $0.01522202 per seven). Each reply used one model call. The three experiments together used an estimated $0.0335 in model inference at Oregon list prices before credits. These figures exclude deployment checks, other AWS services and subscriptions. Actual student traffic and reply lengths will vary. [Student-visible replies, blind grades and token counts](results/worked-live-nov30.json) · [Amazon Bedrock pricing](https://aws.amazon.com/bedrock/pricing/)

In the separate production check, the current index contained 497 passages. With problem 9 visible in Chrome, “solution to problem 12 a” opened a worked solution to the review's $\lim_{x\to\infty}x\ln(1+1/x)=1$ and linked to **12. Products and powers, part (a)**. The deployment also verified an exercise location, a two-branch graph and instructor read-back of synthetic feedback.

## What the routing test found

On the same frozen 499-passage index, the November 29 release (`8562a5e`) selected the intended exercise in 5 of 7 requests. The revised code selected it in 7 of 7. The two misses used the same words, “what's the solution to 6b?”, on the §2.7 Exam practice page and the related-rates lecture. The old code selected an unrelated l'Hôpital exercise both times. The new code selected the exam's problem 6 and the conical tank, respectively. These counts measure retrieval only.

The earlier live release also answered “solution to problem 12 a” correctly on one replay from Exam 3 review. The shorter “solution to 12(a)” reproduced the wrong-exercise bug in an offline check. One successful replay cannot establish how often an intermittent problem occurs.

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

Each question was sampled once per configuration. The scores describe these seven requests. Estimating reliability across the course or learning gains for students would require more examples and a different study.
