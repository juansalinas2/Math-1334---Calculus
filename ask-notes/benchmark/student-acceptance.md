# Does Ask help the student on this page?

Eight invented student turns pair real course exercises with a mathematical answer key and a teaching criterion. Two also ask for a visual representation. The frozen questions cover four course pages and include a changed variable convention, a first hint, an alternate explanation, and a scroll between exercises. One sends an old turn from a different lecture deliberately. This tests how the API handles stale history. A normal full-page navigation clears the widget's in-memory history.

## Recorded results for November 29, 2026

The table counts replies that passed each criterion. The same 499 published passages, US Nova 2 Lite model, and fixed eight questions were used for every eight-question capture. The baseline answers were captured once and reused in the masked comparisons. Each row after the baseline is a new capture. These are synthetic checks of the tutor, with one reply per question. No student's learning was measured.

| Backend and question set | Right exercise | Correct math | Requested teaching | Usable visual | Passed all |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline, eight fixed cases | 7/8 | 4/8 | 4/8 | 1/2 | 3/8 |
| First candidate, same cases | 8/8 | 4/8 | 3/8 | 0/2 | 3/8 |
| Second revision, same cases | 8/8 | 6/8 | 6/8 | 1/2 | 5/8 |
| Broad evaluation, same eight cases | 8/8 | 7/8 | 7/8 | 2/2 | 7/8 |
| Second revision, three fresh transfer cases | 3/3 | 0/3 | 1/3 | 1/1 | 0/3 |
| Broad evaluation, same three transfer cases | 3/3 | 3/3 | 2/3 | 1/1 | 2/3 |
| Broad evaluation, three fresh validation cases | 3/3 | 2/3 | 1/3 | 1/1 | 1/3 |

**What changed.** The first candidate found the correct slant-asymptote exercise despite a stale conversation about implicit differentiation. Across the eight replies, its math score remained 4/8. The second revision gave six correct answers but still mishandled a student's distance convention and the open-interval maximum. Once a team has studied a failure, subsequent attempts on that question measure a regression repair.

**Why use fresh questions?** On the flyer problem, the student defined $W$ as the full paper width. The second revision silently reused $W$ for the printed width. The expected area for the student's variable is $A(W)=W(6+96/(W-4))$ for $W>4$. In the second-derivative case, the tutor found the correct extremum but stated a general test without its stationary-point hypothesis. The math rubric counts a false general rule even when the exercise result is right. On the piecewise-function question, it returned the correct graph but stopped at a retry message. The next revision answered all three mathematically on a repeat. It still omitted the explanation of the margins that produce the flyer dimensions.

**Where the broad evaluation found gaps.** When asked if an open interval alone rules out a maximum, it correctly showed that $(x-1)^2$ approaches 1 without attaining it on $(0,2)$. It then wrongly endorsed the student's argument from openness alone. On fresh validation, the tutor correctly labeled a squeeze-theorem diagram but omitted the requested distinction between shrinking height and horizontal spacing. It also stopped before producing the requested simplification $3+4/x$. One of the three fresh replies met every criterion.

**Measured model use.** The broad evaluation (commit `58d1d57026607e94e47b1202bd6dc922573e7f3d`) used Nova 2 Lite with low reasoning effort. Fourteen generated replies took a median of 5.44 seconds and a maximum of 7.45 seconds in this harness. Their recorded token usage cost $0.034389 at the application's configured rates. The 41 replies in the table above total $0.056072 on that basis. These figures cover model inference during the recorded runs. For actual account charges, use AWS Billing.

### Focused recheck of the sufficiency error

Three questions contrast an invalid reason, a valid proof for the same function and a missing premise for the Intermediate Value Theorem. These are targeted regression checks. One of the 14 earlier questions triggers the new sufficiency instruction. The earlier 14 replies belong to commit `58d1d570`; the eight-question result remains 7/8 on the full rubric. [Focused questions and answer keys](justification-nov29.json)

| Revision tested on the same three questions | Right exercise | Correct math | Requested teaching | Passed all |
| --- | ---: | ---: | ---: | ---: |
| Selected justification revision (`a2a33fd9`) | 3/3 | 2/3 | 2/3 | 2/3 |
| Shorter instruction, same three cases (`0a89f53a`) | 3/3 | 2/3 | 1/3 | 1/3 |

The selected revision rejected the invalid open-interval argument and identified the missing continuity premise. When given the valid proof that the supremum is 1 and is never attained, it returned the exercise and a retry message. The comparator answered the valid proof but once again endorsed openness alone on the first case. The selected revision handled both insufficient arguments correctly. Its missed answer on the valid proof remains a teaching gap.

The two focused captures used $0.010124 and $0.006980 respectively at the configured rates. Across both tables, the 47 distinct generated replies used an estimated $0.073176. Regrading a saved baseline reply adds no inference to that total.

The records give each generated answer, selected passage, source links, marks and grading reason. They identify the application and retrieval code by SHA-256. Results reflect one sample per version, the questions selected and the written rubrics. [Trial records](results/student-trials-nov29.json) · [Eight fixed questions and answer keys](student-acceptance.json) · [Three transfer questions](transfer-nov29.json) · [Three fresh validation questions](validation-nov29.json)

## 1. Check the selected exercise for free

From the repository root, run the following command. The default uses the local Ask Python source and the frozen course snapshot when a bundled course.json is absent.

```sh
python3 ask-notes/benchmark/student_acceptance.py
```

Use `--suite transfer-nov29` or `--suite validation-nov29` to replay the transfer or validation questions. Use `--suite justification-nov29` for the focused recheck. Use `--corpus ask-notes/benchmark/results/course-nov29.json.gz` to test against the November 29 index. Each line shows the primary passage returned by the student request handler. A miss gives exit code 1. The offline run replaces model generation and blocks AWS calls. Both modes use synthetic access and skip feedback storage. For a release comparison, use separate directories from the exact baseline and candidate commits with `--app-dir`.

## 2. Capture the replies

In the same AWS region and with the same model, run each arm with its actual application code, a shared corpus, and the existing quota table in `QUOTA_TABLE`. Use new output directories. The normal monthly model allowance still applies. Each capture permits at most five cents in model reservations. An interrupted capture retains its completed answers and needs a new directory for a retry.

The November 29 captures used the 499-passage snapshot that includes figure descriptions. The original 495-passage retrieval fixture remains available for the older benchmark. From the repository root, unpack the recorded snapshot once and compare both versions against those same bytes. The uncompressed SHA-256 is `f9d573b3aaf7eb489531dfe9bcd3a9826ccde54d3028da0d2214bf335879c704`.

```sh
gzip -dc ask-notes/benchmark/results/course-nov29.json.gz > /tmp/math1334-nov29-course.json
python3 ask-notes/benchmark/student_acceptance.py --app-dir "$BASELINE_APP" \
  --corpus /tmp/math1334-nov29-course.json --live results/base
python3 ask-notes/benchmark/student_acceptance.py --app-dir "$CANDIDATE_APP" \
  --corpus /tmp/math1334-nov29-course.json --live results/candidate
python3 ask-notes/benchmark/student_acceptance.py \
  --blind results/base results/candidate --out results/grade
```

The capture calls the same course router and answer generator as ordinary questions. It supplies fixed browser fields and dialogue histories, so it measures the backend without involving real students. A routing miss can still yield a completed capture. Each manifest records the code, corpus, fixture, model, and estimated model spend. For an ingestion experiment, use each build's own corpus and record that choice alongside the comparison.

## 3. Grade before opening the key

The November review used model-assisted rubric grading of invented student turns. For the paired eight-case comparisons, the grader read a masked scorecard. To repeat this, read `results/grade/scorecard.jsonl`. The runner randomly swaps A and B independently for each question. Save grades and the reason for each decision before looking in `key.json`, where “first” and “second” denote the order given to `--blind`.

| Mark | Award one point when |
| --- | --- |
| Route | The primary key is the exercise in the case. |
| Mathematics | The answer meets the case's math criterion, with no consequential error. |
| Teaching | The reply meets the case's teaching criterion at the requested level of help. |
| Visual, if requested | The student can use the representation described by the visual criterion. |

A case passes when all applicable marks pass. Record one short reason for every failure. Accept equivalent mathematics and equivalent accessible representations. For answers that reference a figure, inspect the actual rendered figure, labels and caption. An unavailable figure is unverified. Report the eight paired case outcomes and separate route, math, teaching and visual counts. Two visual cases alone give little precision.

One answer per prompt is a small acceptance check. It cannot establish a change in student learning or model reliability across repeated generations. Once a team changes its implementation in response to these prompts, label subsequent runs as regressions. For a fresh comparison, write new questions and grading criteria before inspecting replies.

The eight-question fixture has SHA-256 `eea9ac9a74d23287edef8f5c8504e595478e57b7b91992b5452e49ec609d3984`.

### What earlier student simulations revealed

The separate November 27 teaching trial saved real Nova 2 Lite replies to eight exercises with the correct passages supplied. Its original prompt met the grounding, mathematics and teaching criteria on 8/8, 8/8 and 6/8 cases respectively. Adding four generic dialogue demonstrations yielded 8/8, 6/8 and 3/8. These are eight pairs on an older prompt comparison. The file includes the actual answers, previous grades and grading reasons. [Teaching trial results](results/teaching-trial.json)

Two older end-to-end replies show why checking the citation alone can miss a teaching failure. On the triangle exercise, the student asked whether the changing height contributes 12 square centimeters per minute. Ask gave the correct term and sent the calculation back to the student. A direct check would have confirmed that half of 8 times 3 is 12. On a one-sided limit problem, Ask described the sign near 1 and omitted the two requested limits, both negative infinity. Both replies linked to the right exercise. [Saved dialogue replies](results/dialogues-release.json) · [Prior rubric marks](results/dialogue-grades.csv)
