# Maintaining the course book

## After a lecture

1. Confirm the approved student PDF by its contents and revision history. Copy it to [downloads/](../downloads/) and check it against the original. Keep planning documents, grading materials, and drafts in the private workspace.
2. Transcribe the PDF in teaching order. Preserve wording, hypotheses, notation, example and worksheet numbering, derivations, proofs, recaps, and diagrams. Flag mathematical corrections for the instructor. [Lecture pages](../lectures/) · [New lecture template](../_templates/lecture.qmd)
3. Add the dated PDF and topic links to the [lecture archive](../lecture-pdfs.qmd). Set the [homepage](../index.qmd) to the latest class by meeting date, including reviews. Place a new lecture after its chapter overview in the [chapter list](../_quarto.yml). The [sidebar builder](../scripts/book_navigation.py) uses that order. Preserve public URLs and heading anchors.
4. Update the corresponding [definitions](../supplements/definitions.qmd), [theorems](../supplements/theorems.qmd), and [concept map](../assets/course-map/). Keep reference entries in teaching order, collect differentiation rules together, and link each result to its proof or example.

Keep formulas as text, describe figures with alt text, and replace print page references with section links. Show worked examples in full. For practice, show the complete question and collapse its solution and solution-only diagrams under **Show solution**. Put optional explorations and self-checks in [supplements/](../supplements/), with self-check hints and answers separate.

## Build and publish

Run these checks from the repository root. Quarto builds the book into `_site/` before the tests read the course index.

```sh
quarto render
python3 -m unittest discover -s ask-notes -p 'test_*.py'
node --test ask-notes/test_*.cjs
```

Open the revised page, follow its PDF link, and search for one of its headings. Check the latest-class link, archive, and sidebar. A push to `main` triggers the [GitHub Pages workflow](../.github/workflows/publish.yml).

| To change | Source |
| --- | --- |
| Reading controls and layout | [Reading preferences](../assets/reading-preferences.html), [page contents](../assets/page-contents.html), [layout CSS](../assets/reading-layout.css), [theme](../custom.scss) |
| Course search | [Index builder](../scripts/course_search.py) |
| Concept map and game | [Map and question sources](../assets/course-map/), [math renderer](../scripts/render-map-math.js), [map builder](../scripts/course_map.py) |
| Build steps shared by all pages | [Post-render script](../scripts/finish-site.py) |

After a theme change, add the previous published stylesheet to the [Bootstrap archive](../assets/legacy-styles.tar.xz) under its original filename. The build restores these files for cached pages. Preserve the [glossary redirect](../assets/glossary-redirect.html).
