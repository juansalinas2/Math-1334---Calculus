"""Optional publisher reading pointers. Book text is never part of the model context."""
import re

STEWART = "https://www.stewartcalculus.com/"
STEWART_CHECKS = STEWART + "_update/19/Stewart_Calc_9e_ConceptCheckAnswers.pdf"
SPIVAK = "https://mathpop.com/pages/calculus-spivak-4th-edition-table-of-contents"

# A broad chapter is preferable to an exercise or page number from another edition.
CHAPTERS = (
    (r"exponential|logarithm", 18, "exponentials and logarithms"),
    (r"inverse function", 12, "inverse functions"),
    (r"continuity|continuous|intermediate value", 6, "continuity"),
    (r"optimiza|maxim|minim|extrem|mean value|concav|curve sketch|monotonic|derivative test", 11, "applications of derivatives"),
    (r"chain rule|implicit diff|product rule|quotient rule|differentiation rule|trigonometric derivative|related rate", 10, "differentiation rules"),
    (r"derivative|differentia|tangent line|rate of change", 9, "derivatives"),
    (r"limit|squeeze|asymptot", 5, "limits"),
    (r"function", 3, "functions"),
)
# PDF page numbers for the published ninth-edition Concept Check Answers handout.
STEWART_PAGES = {"functions": 1, "limits": 3, "continuity": 4, "derivatives": 5,
                 "differentiation rules": 6, "applications of derivatives": 7}

READING = re.compile(
    r"\b(?:further reading|additional reading|reading recommendation|"
    r"where\b.{0,32}\b(?:read|look .* up|find)|(?:which|what)\s+(?:textbook|book|chapter)|"
    r"(?:recommend|suggest)\b.{0,35}\b(?:readings?|books?|references?)|"
    r"(?:any|another|a good)\s+(?:good\s+)?(?:books?|readings?|references?)|"
    r"(?:is|are) there\b.{0,30}\b(?:books?|readings?|references?))\b", re.I)
BOOK = re.compile(r"\b(stewart|spivak|textbooks?)\b", re.I)
BOOK_QUERY = re.compile(
    r"\b(?:where|chapter|quote|wording|page|exercise|problem\s+\d|according to|"
    r"what (?:about|does|did)|(?:how|why) (?:does|did) (?:stewart|spivak))\b", re.I)


def topic(text):
    for pattern, chapter, description in CHAPTERS:
        if re.search(pattern, text, re.I):
            return chapter, description
    return None


def reading_reply(question, heading, page_title):
    wants_reading = READING.search(question)
    if not wants_reading and not (BOOK.search(question) and BOOK_QUERY.search(question)):
        return None
    if wants_reading and wants_reading.group().lower().startswith("where") and not (
            BOOK.search(question) or re.search(r"\bread\b|look .* up|reference", question, re.I)):
        return None
    authors = set(re.findall(r"\b(?:spivak|stewart)\b", question.lower()))
    match = topic(question)
    names_subject = re.search(r"\b(?:about|on)\s+(?!this\b|that\b|it\b|these\b|the topic\b)\w", question, re.I)
    if not match and not names_subject:
        match = topic(heading) or topic(page_title)
    links = []
    if not authors or "stewart" in authors:
        pdf_page = STEWART_PAGES.get(match[1]) if match else None
        if pdf_page:
            links.append({"title": f"Stewart, 9th ed. · concept checks on {match[1]} (PDF)",
                          "url": f"{STEWART_CHECKS}#page={pdf_page}"})
        else:
            links.append({"title": "Stewart · choose your edition", "url": STEWART})
    if not authors or "spivak" in authors:
        label = f"Spivak, 4th ed. · chapter {match[0]}" if match else "Spivak, 4th ed. · contents"
        links.append({"title": label, "url": SPIVAK})
    answer = (f"For background on {match[1]}, " if match else "For more reading, ")
    if authors == {"spivak"} and match:
        answer += f"start with chapter {match[0]} of Spivak’s fourth edition."
    elif authors == {"stewart"} and match:
        answer += ("try the concept checks in Stewart’s review sheet." if pdf_page
                   else "choose your Stewart edition and use its index.")
    else:
        answer += "use the reading links below."
    if re.search(r"\b(?:quote|says?|wording|proof|example|problem|exercise|page|solve|deriv(?:e|ation)|explain)\b", question, re.I):
        answer += " To work through a particular textbook argument or exercise together, paste the statement or the step you’re reading."
    return {"answer": answer, "sources": [], "furtherReading": links}
