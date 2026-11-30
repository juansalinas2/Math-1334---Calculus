# Ask the Notes · MATH 1334

On a course notes page, open **Ask**, start typing and use Tab to accept a matching suggestion, then press Enter. Enter the class code on first use. On a shared computer, uncheck **Remember on this browser for 90 days**. The answer links back to the worked example. Continue in the follow-up field or select **New question** for a fresh conversation about the example on screen. **Options → Read this passage** opens the current reading locally. §4.1 also has worked hints. Drag the header to move the panel or minimize it to keep your place.

## Build

Follow one student question from the notes through AWS in the [illustrated instructor guide (PDF)](Ask-the-Notes-System-Guide.pdf). It includes a local retrieval lab, release steps, troubleshooting and an interview example. To edit the guide, open the [LaTeX source](System-Guide.tex).

From the course checkout, run `quarto render`, then `python3 -m unittest discover -s ask-notes -p 'test_*.py'`. Use `python3 ask-notes/preview.py` for the offline page. Run `python3 ask-notes/bundle.py` to package the Lambda function, public passages and illustrated LaTeX guide.

### Check an extracted instructor ZIP

Open the extracted `math1334-cloudshell` folder in a terminal. With Python 3.11 or newer, run these commands before signing in to AWS.

```sh
python3 deploy.py --prepared
python3 benchmark/student_acceptance.py --app-dir build/function
python3 -m unittest test_benchmark test_teaching_scope test_further_reading test_walkthrough
```

The first command checks the deployer's default, unmetered entry point. The second routes eight simulated student questions against the index in the deployment package. The third checks the frozen benchmark and teaching behavior locally. The full test suite also reads rendered lecture pages and the course source. Run it from the Quarto checkout using the command above.

## AWS in Oregon

From the extracted instructor bundle, run `python3 deploy.py --prepared --metered --verify-feedback --class-code-file ~/.math1334-class-code`. From the repository checkout in CloudShell, run `python3 ask-notes/deploy.py` with `--published-notes` in place of `--prepared` and the same remaining options. Keep the generated class code private and distribute it through the course LMS. The deployment checks the visible heading for Exam 3 problem 8 and verifies that the sketch for problem 9(e) has separate branches on either side of $x=1$. Both run without Bedrock. It checks a generated ladder reply for its citation, then submits “solution to problem 12 a” from problem 9’s heading. The latter verifies the returned exercise and part, and prints the reply so you can check the mathematics against the expected limit of 1. These requests send the website’s page and heading fields. The feedback option verifies instructor read-back.

The public API address is in `pilot-endpoint.txt`. The Pages build attaches the same panel to the book pages. Set COURSE_ASK_BILLING_MODE=off when building a local-only version.

The stack sets an $8 account-wide monthly tracking budget before credits and refunds. In AWS Billing → Budgets, open `math1334-ask-notes-five-dollars` to see the amount and any configured alerts. Keeping its original name preserves its history and subscriptions. The template defines no notification recipient or shutdown action. The application enforces a $5 estimated inference allowance per UTC month. The $3 difference leaves room for API Gateway, Lambda, logs and storage. These services continue to accrue their own charges, and total account spend can exceed $8.

## How the tutor works

Try “Can you help me on 8?” from two review pages. Exam 2 opens implicit differentiation and Exam 3 opens the folding-box problem. Ask sends the open page and heading with every question. A student looking at problem 9 can type “solution to problem 12 a.” The visible heading remains problem 9. The reply should cite 12(a), work its logarithmic limit through to 1, and leave 12(b) for another question. After scrolling to a different exercise, “this problem” refers to the one on screen. A numbered request missing from the open page stays local and asks for clarification.

To check the behavior after an update, open Exam 3 Review, jump to Problem 8, and ask “How do I get started?” Then jump to Problem 12 and ask “What about (b)?” The first answer should use the dimensions of the box. The second should use the cosine limit. “What page am I on?” reports the page and heading directly. The browser remembers the previous heading for this conversation so that a follow-up can distinguish scrolling from continuing the same exercise.

The Quarto build already exports a public search index with heading links and LaTeX. The deployment reads it into one compact file, course.json, bundled with Lambda. Numbered examples get individual entries pointing to the heading that contains them. New lectures enter the index after publishing the book and rerunning deploy.py with --published-notes.

API Gateway accepts the question and Lambda checks the shared class code. Numbered questions resolve on the open page by its published headings. For “solution to problem 12 a,” the backend normally supplies the shared givens and the selected subpart. It preserves a referenced earlier part or a sentence shared by multiple parts when the wording requires it. A request for a worked answer asks the model to derive it from the givens when the notes omit a solution. On the same exercise, “Can you solve it?” can continue (a), while “Now solve 12(b)” switches the target. If that problem is missing, Ask requests the heading or first line. For a conceptual question, course_index.py ranks passages from the whole book by term rarity, title matches and the open reading. Lambda sends up to two passages and three recent exchanges to Bedrock. Source links come from the published index. Common boat-versus-rope and rectangle-width questions use reviewed explanations after live tests caught errors in distance comparisons and units. Other conversational questions use Bedrock. DynamoDB reserves a conservative cost estimate before each model call, atomically across concurrent requests in the UTC month. The code assumes $0.40 per million input tokens and $3.00 per million output tokens. It allows one input token per UTF-8 byte plus 1,024 framing tokens. Nova uses low reasoning effort in the same call. The output reservation covers 1,536 tokens for ordinary requests or 2,048 for explicit walkthroughs, including billed reasoning tokens. Students see only the final answer. Reported usage releases unused funds. Uncertain calls retain their reservations. [AWS guide to Nova reasoning](https://docs.aws.amazon.com/nova/latest/nova2-userguide/extended-thinking.html)

In the November 29 Nova 2 Lite sample, fourteen live generated answers cost $0.034389 at that release’s configured rates, about 0.246 cents per answer. At that sample mean, 50 generated questions per week across the class cost about **$0.53 per month** for inference (50 × 52 ÷ 12 × $0.034389 ÷ 14). Actual costs depend on usage. AWS service charges are separate from this inference estimate. Review the model rates before changing regions or models.

After a successful request, the browser can keep the shared class code and an expiry timestamp in local storage for 90 days. With remembering off or storage blocked, access lasts for the open page. **Options → About Ask → Forget class code** removes access from this browser. Each request still checks the code on the server. A rejected code prompts for a replacement. This convenience uses no student ID or IP lookup. Questions and replies stay out of local storage. **New question** clears the thread and hint progress while retaining class access. The backend keeps a feedback receipt for two hours. Sharing an exchange with Juan saves it for 90 days. Use **Comment or report** under a reply to send Juan a note. The default category is a comment or correction. An earlier reply keeps its form during the conversation. An expired form explains how to save the draft. Run `python3 review.py` privately to see shared responses.

Calculations lead with the argument and a short LaTeX computation. Students can follow “Show the computation for 12(a)” with “What about (b)? Give me just one hint.” Ask selects part (b) of the same problem and uses it to suggest a single move. When a solution compresses a nonobvious step, the model can include a question about that step and its explanation in the same answer. Opening it uses no additional inference.

For a numbered exercise without a published solution on that page, the index looks for the requested part's formula or a shared equation in the problem statement. A worked lecture can give that equation in its heading. A one-sided example can supply the method for a two-sided limit. The tutor receives the original problem and both directions as printed. This lookup uses the existing index and model call.

### Sketch a function

Try `Graph y = (x^2-1)/(x-1) on [-3,3]` in Ask. Look for the line $y=x+1$ and an open circle at $(1,2)$. For `Plot y = 1/(x-1)`, expect two separate branches. The server computes coordinates for supported explicit formulas. The browser draws them, and a graph-only request uses no Bedrock tokens. Implicit curves such as `x^2+y^2=1` are outside the formula plotter’s scope.

Run `python3 -m unittest discover -s ask-notes -p 'test_graphs.py'` from the checkout root to check the graph data without AWS. With Node.js installed, run `node --test ask-notes/test_graph_renderer.cjs` to check the browser drawing. The [illustrated guide](Ask-the-Notes-System-Guide.pdf) shows how to read the hole and distinguish it from an asymptote.

## Evaluate the course-wide tutor

The November 30 worked-answer comparison uses seven fixed student-style requests. It includes a request for 12(a) from another heading, the same words on two different pages, a complete solution, and a hint-only request. The deployed model baseline is Nova 2 Lite with low reasoning effort and one model call per generated reply. The November 30 model comparison is pending live grading. Its trial runs outside the student request. [Trial method and status](benchmark/worked-trial-nov30.md)

See how Ask answered a changed variable convention, a theorem check and a request for a sign chart. The [student-question evaluation](benchmark/student-acceptance.md) includes the questions, scored model replies and instructions for replaying the exercise selection for free.

Every generated reply uses the same teaching instructions in `app.py`. The student's words determine how much help to give. A first hint leaves a step for the student. When the hint did not help, Ask demonstrates that step differently. A work check explains the first error or confirms a correct step. A requested walkthrough shows the reasoning through the result. A passage with one marked solution supplies its question and worked solution as separate fields in the same model call.

To check a new release, try a hint, a second request for help, an incorrect attempt, a correct attempt, and a full walkthrough across different topics. Check the mathematics, the citation, and whether the reply gives the student the amount of help they asked for. The teaching approach draws on the [IES practice guide on instruction and study](https://ies.ed.gov/ncee/WWC/PracticeGuide/1).

Only a passage explicitly cited by a generated answer counts as a citation. When Ask supplies an uncited passage for context, its link reads **Suggested reading**. The instructor feedback record keeps the actual cited links.

Run the ordinary unit tests to check the offline benchmark floor. The benchmark folder contains a frozen public corpus, relevance labels, raw retrieval decisions, and scored synthetic answers. Its README gives the exact commands for a before-and-after comparison. The offline tests do not call AWS. The optional answer audit and two-turn conversations use the live class allowance.

## Related-rates pilot diagnostics

Run `python3 evaluate.py --endpoint https://YOUR-API/ask --class-code-file ~/.math1334-class-code`. This spends up to 20 short replies from the same allowance. Read both turns in pilot-evaluation.json against each mathematical rubric. A citation alone does not establish that the explanation was correct.

For a 403 check the class code. For a 429 use the linked reading or the §4.1 worked hints and distinguish API throttling from the monthly budget message. For a 503 inspect the Lambda log for the AWS error category and check the inference profile. To update a reading, render the lecture, rebuild the passage bundle and redeploy.
