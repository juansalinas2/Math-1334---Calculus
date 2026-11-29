# Does Ask help the student on this page?

Eight invented student turns pair real course exercises with a mathematical answer key and a teaching criterion. Two also ask for a visual representation. The frozen questions cover four course pages and include a changed variable convention, a first hint, an alternate explanation, and a scroll between exercises. One sends an old turn from a different lecture deliberately. This tests how the API handles stale history. A normal full-page navigation clears the widget's in-memory history.

## 1. Check the selected exercise for free

From the repository root, run the following command. The default uses the local Ask Python source and the frozen course snapshot when a bundled course.json is absent.

```sh
python3 ask-notes/benchmark/student_acceptance.py
```

Each line shows the primary passage returned by the student request handler. A miss gives exit code 1. The offline run replaces model generation and blocks AWS calls. Both modes use synthetic access and skip feedback storage. For a release comparison, use separate directories from the exact baseline and candidate commits with `--app-dir`.

## 2. Capture the replies

In the same AWS region and with the same model, run each arm with its actual application code, a shared corpus, and the existing quota table in `QUOTA_TABLE`. Use new output directories. The normal monthly model allowance still applies. Each capture permits at most five cents in model reservations. An interrupted capture retains its completed answers and needs a new directory for a retry.

The frozen snapshot below predates figure support. To grade the figure students actually receive, pass the same newly exported `build/function/course.json` to both arms. The saved reply includes the selected figure and its description when available.

```sh
python3 ask-notes/benchmark/student_acceptance.py --app-dir "$BASELINE_APP" \
  --corpus ask-notes/benchmark/corpus.json.gz --live results/base
python3 ask-notes/benchmark/student_acceptance.py --app-dir "$CANDIDATE_APP" \
  --corpus ask-notes/benchmark/corpus.json.gz --live results/candidate
python3 ask-notes/benchmark/student_acceptance.py \
  --blind results/base results/candidate --out results/grade
```

The capture calls the same course router and answer generator as ordinary questions. It supplies fixed browser fields and dialogue histories, so it measures the backend without involving real students. A routing miss can still yield a completed capture. Each manifest records the code, corpus, fixture, model, and estimated model spend. For an ingestion experiment, use each build's own corpus and record that choice alongside the comparison.

## 3. Grade before opening the key

One grader reads `results/grade/scorecard.jsonl`. The runner randomly swaps A and B independently for each question. Save grades before looking in `key.json`, where “first” and “second” denote the order given to `--blind`.

| Mark | Award one point when |
| --- | --- |
| Route | The primary key is the exercise in the case. |
| Mathematics | The answer meets the case's math criterion, with no consequential error. |
| Teaching | The reply meets the case's teaching criterion at the requested level of help. |
| Visual, if requested | The student can use the representation described by the visual criterion. |

A case passes when all applicable marks pass. Record one short reason for every failure. Accept equivalent mathematics and equivalent accessible representations. For answers that reference a figure, inspect the actual rendered figure, labels and caption. An unavailable figure is unverified. Report the eight paired case outcomes and separate route, math, teaching and visual counts. Two visual cases alone give little precision.

One answer per prompt is a small acceptance check. It cannot establish a change in student learning or model reliability across repeated generations. Once a team changes its implementation in response to these prompts, label subsequent runs as regressions. For a fresh comparison, write new questions and grading criteria before inspecting replies.

Frozen fixture SHA-256: `eea9ac9a74d23287edef8f5c8504e595478e57b7b91992b5452e49ec609d3984`.

## Recorded results, November 29, 2026

| Evaluation | Primary passage | Answer quality |
| --- | ---: | --- |
| Pinned baseline `d0b9acad` | 7/8 | Awaiting metered replies |
| First candidate, before disclosing the miss | 7/8 | Awaiting metered replies |
| Revised candidate, regression after repair | 8/8 | Awaiting metered replies |

All three rows use the same eight requests and the same 495-passage snapshot. The first two versions retrieved the implicit differentiation passage when a request about Exam 3 contained “In 9(b) I got …” after a previous-page turn. The revised version selects the review exercise and still passes the other seven cases. First-candidate SHA-256 prefixes are `2d32646106c7ac5a` for app.py and `796ae7c68b02d074` for course_index.py. The revised prefixes are `fec3a416ec47f87d` and `e070fccb56b55f40`, respectively.

### What earlier student simulations revealed

The separate November 27 teaching trial saved real Nova 2 Lite replies to eight exercises with the correct passages supplied. Its original prompt met the grounding, mathematics and teaching criteria on 8/8, 8/8 and 6/8 cases respectively. Adding four generic dialogue demonstrations yielded 8/8, 6/8 and 3/8. These are eight pairs on an older prompt comparison. The file includes the actual answers, previous grades and grading reasons. [Teaching trial results](results/teaching-trial.json)

Two older end-to-end replies show why checking the citation alone can miss a teaching failure. On the triangle exercise, the student asked whether the changing height contributes 12 square centimeters per minute. Ask gave the correct term and sent the calculation back to the student. A direct check would have confirmed that half of 8 times 3 is 12. On a one-sided limit problem, Ask described the sign near 1 and omitted the two requested limits, both negative infinity. Both replies linked to the right exercise. [Saved dialogue replies](results/dialogues-release.json) · [Prior rubric marks](results/dialogue-grades.csv)
