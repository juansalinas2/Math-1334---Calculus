# Evaluating Ask the Notes

## Passage selection

From `ask-notes/`, score the retriever against a frozen course index. These checks run offline with Python 3.11 or newer.

```sh
mkdir -p benchmark/results
python3 benchmark/run.py score --split dev --output benchmark/results/dev.json
python3 benchmark/run.py score --split test --output benchmark/results/test.json
python3 benchmark/student_acceptance.py --corpus benchmark/course-nov29.json.gz
```

The [retrieval cases](cases.csv) contain 22 development questions and 35 regression questions grouped by topic. A question passes when either of its first two passages matches an accepted heading. For an ambiguous or unsupported question, the retriever must return a clarification with no passages. The [student acceptance cases](student-acceptance.json) replay eight questions through the request handler and check the selected exercise.

To compare revisions, save two scores on the same split and run `python3 benchmark/run.py compare BEFORE.json AFTER.json --output benchmark/results/comparison.json`. The comparison lists which questions improved or regressed.

## Answer quality

The [worked-answer cases](worked-requests-nov30.json) specify the expected exercise, mathematics, and level of help. In the November 30 trial, the revised Nova tutor met all three criteria on 7 of 7 questions. The previous version passed 5 of 7. Each version answered each question once. [Recorded results and grading](https://github.com/juansalinas2/Math-1334---Calculus/blob/c04f65ac71dbf2c338b9fef1bb036655b5c7440e/ask-notes/benchmark/worked-trial-nov30.md)

For a new sample, `python3 benchmark/run.py live --class-code-file ~/.math1334-class-code --output benchmark/results/live.json` submits eight questions to the class endpoint. Replace `live` with `dialogues` to check four two-turn conversations. Both use the deployed service and can incur inference charges. Grade each reply against its case rubric.
