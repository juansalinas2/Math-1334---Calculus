"""Resolve a graph target from the open book without a model call."""
import re

import course_index


MATH = re.compile(r"\\\((.*?)\\\)|\\\[(.*?)\\\]", re.S)
DEFINITION = re.compile(r"^(?:\\(?:displaystyle|textstyle)\s*)?([a-zA-Z](?:['′]{1,2})?\(x\)|y)\s*=\s*(.+)$", re.S)
NAMED_FUNCTION = re.compile(r"(?<!\w)([a-zA-Z](?:['′]{1,2})?)\s*\(\s*x\s*\)")
PLOTTED = re.compile(r"\b(?:graphs?|curves?|parabola|cubic|branches?|oscillat\w*|"
                     r"approach\w*|asymptote|open (?:circle|point)|local (?:maximum|minimum)|"
                     r"intercepts?|line (?:y|has|segments?)|function [a-z]|slope at)\b", re.I)
SIGN_CHART = re.compile(r"\bsign (?:chart|graph|table|diagram)s?\b", re.I)
SIGN_FIGURE = re.compile(r"\b(?:sign (?:chart|graph|table)|(?:has|have|changes?) (?:signs?|from [+-] to)|"
                         r"derivative changes from)\b", re.I)
DIAGRAM = re.compile(r"\b(?:draw|sketch|diagram|drawn|picture|illustrate|visualize)\b", re.I)
FUNCTION_TARGET = re.compile(r"\b(?:function|objective|graph|plot|cost|volume|area) (?:function|curve|of)\b|"
                             r"\b(?:function|objective|derivative)\b", re.I)
DERIVATIVE = re.compile(r"\b(?:derivative|f\s*['′])", re.I)
OTHER_OBJECT = re.compile(r"\b(tangent|normal|secant|asymptote|inverse|transform(?:ation)?|reflection|translation)s?\b", re.I)
BASE_WITH_FEATURES = re.compile(r"\b(?:graph|draw|plot|sketch)\s+(?:(?:the|this) )?(?:function|curve|[fgh]\(x\))"
                                r".{0,60}\b(?:show|label|mark|with|including)\b", re.I)
SOLUTION = re.compile(r"\b(?:Show solution|Worked solution|Solution|Graph method)\b")
PLOT_PART = re.compile(r"\b(?:plot|graph|sketch|draw)\s+(\d+\s*\([a-z]\))(?=\s*(?:$|[?!.:,;]|please\b))", re.I)
NUMBER = r"-?(?:\d+(?:\.\d+)?|\.\d+)"
INTERVAL = r"[\[(]\s*" + NUMBER + r"\s*,\s*" + NUMBER + r"\s*[\])]"
DOMAIN = re.compile(r"(?:\bon\s+(?:the interval\s+)?|\([a-z]\)\s*)\\\(\s*(" + INTERVAL + r")\s*\\\)")
CHAIN = re.compile(r"(" + NUMBER + r")\s*(\\leq?|<)\s*x\s*(\\leq?|<)\s*(" + NUMBER + r")")


def course_equations(text):
    """Read explicit assignments. Keep the original side of a chain such as (x²−4)/(x−2)=x+2."""
    found = []
    for inline, display in MATH.findall(text):
        formula = (inline or display).strip()
        pieces = [formula] if r"\begin{cases}" in formula else re.split(r",?\s*\\(?:qquad|quad)\b", formula)
        domain = ""
        if len(pieces) == 2 and (bounds := CHAIN.fullmatch(pieces[1].strip().rstrip("."))):
            a, left, right, b = bounds.groups()
            domain = " on " + ("(" if left == "<" else "[") + a + "," + b + (")" if right == "<" else "]")
            pieces = pieces[:1]
        elif any(not DEFINITION.match(p.strip()) and not re.fullmatch(r"x\\in\\mathbb\s*\{?R\}?\.?", p.strip())
                 for p in pieces[1:]):
            continue  # A restriction such as x>0 cannot be silently dropped.
        for piece in pieces:
            match = DEFINITION.fullmatch(piece.strip().rstrip(".,;").strip())
            if match:
                name, rhs = match.groups()
                if r"\begin{cases}" not in rhs:
                    rhs = rhs.split("=")[0].strip()
                definition = (name, rhs + domain)
                if rhs and definition not in found:
                    found.append(definition)
    return found


def course_figure(row, part, question, sign_chart, derivative):
    """Prefer the requested part; only the shared stem can supply a fallback figure."""
    figures = row.get("figures", ())
    local = [f for f in figures if f["part"] == part] or [f for f in figures if not f["part"]]
    diagram = DIAGRAM.search(question) and not (FUNCTION_TARGET.search(question) or re.search(r"\b(?:graph|plot|curve)\b", question, re.I))
    matches = []
    for item in local:
        alt = item["alt"]
        if re.search(r"\bblank\b", alt, re.I):
            continue
        if sign_chart:
            appropriate = SIGN_FIGURE.search(alt)
        elif derivative:
            appropriate = re.search(r"graph(?:s)? (?:of |showing )?(?:y\s*=\s*)?[fg] (?:prime|double prime)|"
                                    r"graph(?:s)? of (?:the )?derivative|[fg][′']\(x\)", alt, re.I)
        else:
            appropriate = PLOTTED.search(alt) or (diagram and not SIGN_FIGURE.search(alt))
            if SIGN_FIGURE.search(alt) and not re.search(r"\b(?:curve|parabola|cubic)\b", alt, re.I):
                appropriate = False
        if appropriate:
            matches.append({"src": item["src"], "alt": alt})
    return matches[0] if len(matches) == 1 else None


def resolve(book, page, section, question, *, part="", index=None):
    """Return section and one of figure, equation, sign_chart, or clarification."""
    if not isinstance(page, str) or page not in book or "#" in page:
        return {"section": "", "clarification": "Open the notes page that contains the exercise."}
    if not isinstance(section, str) or section not in book or book[section]["href"].split("#")[0] != page:
        section = page
    ref = course_index.problem_reference(question)
    # The course parser accepts "for 9(e)". A graph verb can introduce that
    # same notation. Keep algebraic expressions (e.g. 2(x)+1) untouched.
    if not ref and (short := PLOT_PART.search(question)):
        question = question[:short.start(1)] + "problem " + question[short.start(1):]
        ref = course_index.problem_reference(question)
    requested = course_index.requested_part(question, ref)
    part = requested or ("" if ref else part)
    if ref:
        index = index if index is not None else course_index.Index(book)
        matches, message = index.search(question, page, section)
        if not matches:
            return {"section": section, "clarification": message}
        section = matches[0]
    if "#" not in section:
        return {"section": section, "clarification": "Which exercise or formula on this page should I graph?"}
    row = book[section]
    if not course_index.NUMBERED_HEADING.match(row["title"]):
        # Some headings collect several numbered examples under one browser anchor.
        children = [k for k, r in book.items() if k != section and r["href"] == section]
        if len(children) == 1:
            section = children[0]
            row = book[section]
        elif children or not course_equations(row["title"]):
            return {"section": section, "clarification": "Which example number or function in this section should I graph?"}
    text = SOLUTION.split(row["text"], maxsplit=1)[0]
    labels = course_index.part_labels(text)
    if part and part not in labels:
        return {"section": section, "clarification": "Which labeled part or formula should I graph?"}
    stem = text[:labels.get("a", len(text))]
    selected = course_index.part_text(text, part) if part else ""
    other = OTHER_OBJECT.search(question)
    if other and not (other[1].lower() == "asymptote" and BASE_WITH_FEATURES.search(question)):
        target = other[1].lower()
        # A course figure can explicitly show both the curve and the requested line.
        # A different point supplied by the learner would require a fresh construction.
        figure = course_index.figure_for(row, part)
        if (figure and target in figure["alt"].lower() and "blank" not in figure["alt"].lower()
                and not re.search(r"\b(?:at|through)\b", question, re.I)):
            return {"section": section, "figure": figure}
        detail = "the point or equation" if target in ("tangent", "normal", "secant") else "the equation"
        return {"section": section, "clarification": f"Which {target} should I graph? Give {detail}."}
    names = {m.replace("′", "'") + "(x)" for m in NAMED_FUNCTION.findall(question)}
    sign_chart = SIGN_CHART.search(question) or (part and SIGN_CHART.search(selected) and not (names or FUNCTION_TARGET.search(question)))
    derivative = bool(DERIVATIVE.search(question))
    local = course_equations(selected)
    original = course_equations(row["title"] + " " + stem)
    definitions = local or original
    if names:
        definitions = [(n, v) for n, v in local + original if n.replace("′", "'") in names]
    elif local and original and all(n == "y" for n, _ in local):
        # A subpart can give the form of a line to find while the stem defines f.
        # Its undetermined coefficients are not a new, known function.
        answer = "Should I graph the given function or a particular line from this part?"
        return {"section": section, "clarification": answer}
    figure = course_figure(row, part, question, sign_chart, derivative)
    if figure and names:
        printed = figure["alt"].replace("′", "'")
        identified = {m + "(x)" for m in NAMED_FUNCTION.findall(printed)}
        if not names <= identified and (not definitions or len(set(n for n, _ in local + original)) > 1):
            figure = None
    if figure:
        return {"section": section, "figure": figure}
    if sign_chart:
        return {"section": section, "sign_chart": True}
    if len(names) > 1:
        return {"section": section, "clarification": "Which of those functions should I graph first?"}
    if not names:
        definitions = [(n, v) for n, v in definitions if bool(re.search("['′]", n)) == derivative]
    if len(definitions) == 1:
        _, rhs = definitions[0]
        intervals = set(DOMAIN.findall(stem + " " + selected)) if part else set(DOMAIN.findall(text))
        if len(intervals) > 1:
            return {"section": section, "clarification": "Which of the exercise's intervals should I graph?"}
        if intervals and " on " not in rhs:
            rhs += " on " + intervals.pop()
        # y= also serves named textbook functions such as H(x). The graph parser
        # independently validates the entire expression before sampling any points.
        return {"section": section, "equation": "y=" + rhs}
    prompt = "Which part or function should I graph?" if labels else "Which function should I graph? Type its formula in terms of x."
    return {"section": section, "clarification": prompt}
