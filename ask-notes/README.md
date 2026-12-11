# Ask the Notes

Open **Ask** in the Calculus I notes, enter the class code, and ask for a hint, a check on your work, or a worked solution. “Help with problem 8” selects problem 8 on the open page. “How do I start this one?” uses the exercise on screen. Replies link back to the notes. [Open the course notes](https://juansalinas2.github.io/Math-1334---Calculus/)

## Run and test locally

From the course repository root, build the book with Quarto and run the offline tests with Python 3.11+ and Node.js.

```sh
quarto render
python3 -m unittest discover -s ask-notes -p 'test_*.py'
node --test ask-notes/test_*.cjs
```

Use `quarto preview` to open the site locally. Set `COURSE_ASK_BILLING_MODE=off` before rendering or previewing to use the browser-only version. For retrieval tests and sample questions, see the [benchmark guide](benchmark/README.md).

## Update the live tutor

The backend uses a copy of the published search index. After publishing revised notes, refresh that copy from the course repository using AWS CLI and SAM CLI in Oregon (`us-west-2`).

```sh
python3 ask-notes/deploy.py --published-notes --metered \
  --class-code-file ~/.math1334-class-code
```

The deployer creates the class code file on first use. Share the code privately through the course LMS. The site reads its public API address from `ask-notes/pilot-endpoint.txt`.

To package the tutor for CloudShell, run `python3 ask-notes/bundle.py` after rendering (requires Tectonic). Inside the extracted `math1334-cloudshell` directory, use `python3 deploy.py --prepared --metered --class-code-file ~/.math1334-class-code` to deploy the bundled index.

The tutor enforces a $5 monthly allowance for estimated Bedrock inference. The separate $8 AWS Budget tracks account spending. Total charges can exceed that target. For architecture, cost controls, and troubleshooting, see the [illustrated instructor guide (PDF)](Ask-the-Notes-System-Guide.pdf).
