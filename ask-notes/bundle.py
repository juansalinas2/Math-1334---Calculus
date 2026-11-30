"""Package the optional AWS deployment and its illustrated LaTeX guide."""
from pathlib import Path
import argparse
import shutil
import subprocess
from zipfile import ZipFile, ZIP_DEFLATED

from export import BUILD, HERE, ROOT, RUNTIME_FILES, export


def build_guide():
    tectonic = shutil.which("tectonic") or ROOT / ".tools/tectonic/tectonic"
    if not Path(tectonic).is_file():
        raise SystemExit("Install Tectonic to build the LaTeX guide.")
    BUILD.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(tectonic), "-X", "compile", str(HERE / "System-Guide.tex"),
                    "--outdir", str(BUILD)], check=True)
    pdf = HERE / "Ask-the-Notes-System-Guide.pdf"
    (BUILD / "System-Guide.pdf").replace(pdf)
    return pdf


def bundle(site=ROOT / "_site"):
    export(site)
    target = BUILD / "math1334-cloudshell.zip"
    files = [HERE / name for name in (*RUNTIME_FILES, "template.yaml", "deploy.py", "export.py",
             "review.py", "evaluate.py", "README.md", "System-Guide.tex", "preview-search.js",
             "practice.js", "widget.js", "widget.css", "site_assets.py", "pilot-endpoint.txt",
             "preview.py", "bundle.py")]
    files.extend(sorted(HERE.glob("test_*.cjs")))
    files.extend(sorted(HERE.glob("test_*.py")))
    benchmark = HERE / "benchmark"
    files.extend(benchmark / name for name in ("README.md", "run.py", "cases.csv", "corpus.json.gz",
                 "dialogues.json", "report.tex", "context_trial.py", "teaching_trial.py",
                 "teaching-cases.json", "teaching-trial.md", "student_acceptance.py",
                 "student-acceptance.json", "student-acceptance.md", "transfer-nov29.json", "validation-nov29.json",
                 "justification-nov29.json", "worked-requests-nov30.json", "worked_trial.py",
                 "worked-trial-nov30.md"))
    files.extend(sorted((benchmark / "results").glob("*.json")))
    files.extend(sorted((benchmark / "results").glob("*.csv")))
    files.append(benchmark / "results" / "course-nov29.json.gz")
    files.append(build_guide())
    files.extend(BUILD / "function" / name for name in (*RUNTIME_FILES, "passages.json", "course.json"))
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as archive:
        # Standalone tools import the same Quarto HTML parser as a course checkout.
        archive.write(ROOT / "scripts" / "course_search.py", "math1334-cloudshell/course_search.py")
        for file in files:
            archive.write(file, Path("math1334-cloudshell") / file.relative_to(HERE))
    print(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=ROOT / "_site")
    bundle(parser.parse_args().site)
