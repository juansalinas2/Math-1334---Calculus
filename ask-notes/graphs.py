"""Build a small numeric graph from a supported real function, without executing input."""

import ast
import math
import operator
import re
from statistics import median


FUNCTIONS = {
    "sqrt": math.sqrt,
    "abs": abs,
    "sin": math.sin,
    "cos": math.cos,
    "exp": math.exp,
    "ln": math.log,
    "log10": math.log10,
    "tan": math.tan,
}
OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: math.pow,
}
NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)"
# Endpoint literals intentionally exclude arbitrary expressions.
BOUND = rf"(?:{NUMBER}\s*\*?\s*pi|[+-]?pi)(?:\s*/\s*\d+(?:\.\d+)?)?|{NUMBER}"
BOUND = "(?:" + BOUND + ")"
ASSIGN = re.compile(r"^(?:y|[a-z]\s*\(\s*x\s*\))\s*=\s*", re.I)
COMMAND = re.compile(
    r"(?:^(?:please\s+)?|\b(?:can|could|would|will)\s+you\s+(?:please\s+)?|\bplease\s+)(?:graph|plot|sketch|draw)\b|\b(?:show|give|make)(?:\s+me)?\s+(?:a|an|the|this|its)\s+(?:graph|plot|sketch)\b|\b(?:can|could)\s+I\s+see\s+(?:a|the|its)\s+(?:graph|plot|sketch)\b",
    re.I,
)
NEGATED = re.compile(
    r"\b(?:don['’]?t|do not|without|no need to|instead of|no)\s+(?:(?:show|showing|draw|drawing|make|making)\s+)?(?:me\s+)?(?:a\s+|the\s+)?(?:graph|plot|draw|sketch)\w*\b",
    re.I,
)


APPEARANCE = re.compile(
    r"(?:what\s+(?:does|would)\s+|(?:show\s+(?:me\s+)?)what\s+)(?P<target>.+?)\s+looks?\s+like\s*[?.!]*$",
    re.I,
)
GEOMETRY = re.compile(
    r"\b(?:sign\s+(?:graph|diagram|chart|table)|(?:diagram|triangles?|ladder|rectangle|shadow|route|geometric construction|free.body diagram))\b",
    re.I,
)
CONTEXT_TARGET = re.compile(
    r"^(?:(?:problem|example|exercise|question|number|part|#)\s*)?\d+\s*(?:\(\s*[a-z]\s*\)|\s+[a-z])(?:\s+(?:please|from\s+(?:the\s+)?(?:notes|review)))?$|^(?:(?:the\s+)?(?:function|curve)\s+)?[fghpqrsty](?:\s*\(\s*x\s*\))?(?:\s+(?:in|for|from|of|on)\b.*)?$",
    re.I,
)


def wants_graph(question):
    if not isinstance(question, str) or len(question) > 650 or NEGATED.search(question):
        return False
    text = question.strip()
    if re.match(r"^(?:why|when)\b", text, re.I):
        return False
    appearance = APPEARANCE.search(text)
    if appearance and not re.search(
        r"\b(?:graph|plot|function|curve|[fghpqxy])\b|[=^²³]", appearance["target"], re.I
    ):
        return False
    if not (appearance or COMMAND.search(text)):
        return False
    return not GEOMETRY.search(text)


def _request_target(question):
    text = question.strip()
    appearance = APPEARANCE.search(text)
    if appearance:
        target = appearance["target"]
    else:
        match = COMMAND.search(text)
        if not match:
            return ""
        target = text[match.end() :].strip(" :,")
    target = re.sub(
        r"^(?:(?:me\s+)?(?:(?:a|the)\s+)?(?:graph|plot|sketch)(?:\s+of)?\s+|of\s+|the function\s+|the curve\s+)",
        "",
        target,
        flags=re.I,
    )
    return re.sub(r"(?:,?\s+please|\s+for me)?[?.!]*$", "", target.strip(), flags=re.I).strip()


def has_explicit_target(question):
    if not wants_graph(question):
        return False
    target = _request_target(question)
    context = _text(target)
    if re.search(
        r"\b(?:circles?|ellips(?:e|es)|hyperbolas?|spheres?|surfaces?|conics?|parabolas?|cubics?|(?:sine|cosine|tangent) curves?|3-?D)\b",
        context,
        re.I,
    ):
        return True
    # A range or unsupported explicit formula must never inherit the visible page's default plot.
    if re.search(
        r"(?:[<>]=?|≤|≥|[\[(]\s*[-+]?\d+(?:\.\d+)?\s*,|\b(?:from|between)\s+[-+]?\d+)", context
    ):
        return True
    if re.match(
        r"^\d+\s*(?:\(\s*[a-z]\s*\)|\s+[a-z]\b)(?:\s+(?:and|with|please|from)\b(?!.*[=^+*/])|$)",
        context,
        re.I,
    ):
        return False
    if CONTEXT_TARGET.fullmatch(context):
        return False
    return bool(
        re.search(
            r"(?:[=^²³√+*/<>≤≥]|\\(?:frac|sqrt|sin|cos|ln|begin)\b|\b(?:sin|cos|tan|exp|sqrt|ln|log\d*|abs)\s*\(|\b[xyzt]\b|\d[xy])",
            target,
            re.I,
        )
        or re.match(r"^[+-]?(?:\d|\.\d)(?!.*\b(?:example|problem)\b)", target, re.I)
    )


def from_question(question):
    if not has_explicit_target(question):
        return None
    return from_expression(_request_target(question))


def _text(s):
    s = s.translate(
        str.maketrans(
            {
                "−": "-",
                "–": "-",
                "×": "*",
                "·": "*",
                "÷": "/",
                "≤": "<=",
                "≥": ">=",
                "π": "pi",
                "√": "sqrt",
                "∞": "inf",
            }
        )
    )
    s = re.sub(
        r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+",
        lambda m: "^(" + m[0].translate(str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")) + ")",
        s,
    )
    s = re.sub(r"\\(?:left|right|displaystyle)\b|\\[!,;:]|\\[()\[\]]|\$", "", s)
    s = re.sub(r"\\(?:geq?|leq?)(?![a-zA-Z])", lambda m: ">=" if m[0].startswith("\\g") else "<=", s)
    s = re.sub(r"\\pi(?![A-Za-z])", "pi", s)
    s = re.sub(r"\\(?:times|cdot)\b", "*", s)
    return s.strip().rstrip(".,").strip()


def _expression(s):
    s = s.strip().lower()
    # Translate balanced LaTeX arguments inside out; never interpret macros as code.
    for _ in range(12):
        old = s
        s = re.sub(r"\\(?:dfrac|tfrac|frac)\s*\{([^{}]*)\}\s*\{([^{}]*)\}", r"((\1)/(\2))", s)
        s = re.sub(r"\\sqrt\s*\{([^{}]*)\}", r"sqrt(\1)", s)
        s = re.sub(r"\^\s*\{([^{}]*)\}", r"^(\1)", s)
        if s == old:
            break
    s = re.sub(r"\\(sin|cos|tan|exp|ln|pi)\b", r"\1", s)
    s = re.sub(r"\|([^|]+)\|", r"abs(\1)", s)
    s = re.sub(r"\b(sin|cos|tan|exp|ln|sqrt)\s+(x|pi)\b(?!\s*(?:\^|\*\*))", r"\1(\2)", s)
    tokens = re.findall(r"(?:\d+(?:\.\d*)?|\.\d+)|log10|[a-z]+|\*\*|[^\s]", s)
    if not tokens or len(tokens) > 110:
        raise ValueError
    parts = []
    prev = ""
    for token in tokens:
        if (
            token in FUNCTIONS
            or token in ("x", "pi", "e")
            or re.fullmatch(r"\d+(?:\.\d*)?|\.\d+", token)
        ):
            operand = True
        elif token in ("(", ")", "+", "-", "*", "/", "^", "**"):
            operand = False
        else:
            raise ValueError
        if prev in FUNCTIONS and token != "(":
            raise ValueError
        if (
            prev
            and (prev == ")" or prev in ("x", "pi", "e") or prev[0].isdigit() or prev[0] == ".")
            and (operand or token == "(")
        ):
            if prev[0] in ".0123456789" and token[0] in ".0123456789":
                raise ValueError
            parts.append("*")
        parts.append("**" if token == "^" else token)
        prev = token
    code = "".join(parts)
    node = ast.parse(code, mode="eval").body

    def check(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float) and abs(n.value) <= 1e6:
            return
        if isinstance(n, ast.Name) and n.id in ("x", "e", "pi"):
            return
        if isinstance(n, ast.UnaryOp) and type(n.op) in (ast.UAdd, ast.USub):
            check(n.operand)
            return
        if isinstance(n, ast.BinOp) and type(n.op) in OPS:
            check(n.left)
            check(n.right)
            return
        if (
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Name)
            and n.func.id in FUNCTIONS
            and len(n.args) == 1
            and not n.keywords
        ):
            check(n.args[0])
            return
        raise ValueError

    check(node)
    if sum(1 for _ in ast.walk(node)) > 200:
        raise ValueError
    return node, ast.unparse(node).replace("**", "^").replace("*", "·").replace(" ^ ", "^")


def _value(n, x):
    if isinstance(n, ast.Name):
        return {"x": x, "pi": math.pi, "e": math.e}[n.id]
    if isinstance(n, ast.Constant):
        return float(n.value)
    if isinstance(n, ast.UnaryOp):
        return -_value(n.operand, x) if isinstance(n.op, ast.USub) else _value(n.operand, x)
    if isinstance(n, ast.Call):
        return FUNCTIONS[n.func.id](_value(n.args[0], x))
    return OPS[type(n.op)](_value(n.left, x), _value(n.right, x))


def _at(n, x):
    try:
        y = _value(n, x)
        return y if math.isfinite(y) and abs(y) < 1e12 else None
    except (ValueError, OverflowError, ZeroDivisionError):
        return None


def _trim(p):
    while len(p) > 1 and not p[-1]:
        p.pop()
    if len(p) > 13 or any(not math.isfinite(c) or abs(c) > 1e60 for c in p):
        raise ValueError
    return p


def _mul(a, b):
    p = [0.0] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            p[i + j] += x * y
    return _trim(p)


def _rational(n):
    """Polynomial coefficients in ascending degree for an exact rational expression."""
    if isinstance(n, ast.Name):
        return ([0.0, 1.0] if n.id == "x" else [_value(n, 0.0)]), [1.0]
    if isinstance(n, ast.Constant):
        return [float(n.value)], [1.0]
    if isinstance(n, ast.UnaryOp):
        a, b = _rational(n.operand)
        return ([-x for x in a] if isinstance(n.op, ast.USub) else a), b
    if not isinstance(n, ast.BinOp):
        raise ValueError
    a, b = _rational(n.left)
    c, d = _rational(n.right)
    if isinstance(n.op, ast.Mult):
        return _mul(a, c), _mul(b, d)
    if isinstance(n.op, ast.Div):
        return _mul(a, d), _mul(b, c)
    if isinstance(n.op, ast.Pow):
        if len(c) != 1 or len(d) != 1 or not d[0]:
            raise ValueError
        exponent = c[0] / d[0]
        if not exponent.is_integer() or abs(exponent) > 12:
            raise ValueError
        p, q = [1.0], [1.0]
        for _ in range(abs(int(exponent))):
            p, q = _mul(p, a), _mul(q, b)
        return (q, p) if exponent < 0 else (p, q)
    left, right = _mul(a, d), _mul(c, b)
    left.extend([0.0] * (len(right) - len(left)))
    for i, x in enumerate(right):
        left[i] += x if isinstance(n.op, ast.Add) else -x
    return _trim(left), _mul(b, d)


def _roots(n):
    if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Mult):
        return _roots(n.left) + _roots(n.right)
    if (
        isinstance(n, ast.BinOp)
        and isinstance(n.op, ast.Pow)
        and isinstance(n.right, ast.Constant)
        and n.right.value > 0
    ):
        return _roots(n.left)
    p, q = _rational(n)
    if len(q) != 1 or not q[0]:
        raise ValueError
    if len(p) == 1:
        if not p[0]:
            raise ValueError
        return []
    if len(p) == 2:
        return [-p[0] / p[1]]
    if len(p) != 3:
        raise ValueError
    return _roots_of_coefficients(p)


def _poly_at(p, x):
    y = 0.0
    for a in reversed(p):
        y = y * x + a
    return y


def _first_nonzero(p, x):
    for k in range(len(p)):
        value = _poly_at(p, x)
        scale = sum(abs(c) * abs(x) ** i for i, c in enumerate(p))
        if value:
            if abs(value) < 16 * math.ulp(scale):
                raise ValueError  # Too close to classify cancellation reliably.
            return k, value
        p = [i * v for i, v in enumerate(p) if i]
    return 999, 0.0


def _bound_value(text):
    text = re.sub(r"\s+", "", text)
    if "pi" not in text:
        return float(text)
    coefficient, fraction = text.split("pi")
    coefficient = coefficient.rstrip("*")
    multiplier = {"": 1, "+": 1, "-": -1}.get(coefficient)
    if multiplier is None:
        multiplier = float(coefficient)
    return multiplier * math.pi / (float(fraction[1:]) if fraction else 1)


def _condition(s):
    s = re.sub(r"\\text\{\s*(?:if|for)\s*\}|\b(?:if|for)\b", "", s).strip(" ,")
    direction = re.fullmatch(rf"x\s*(<=|>=|<|>|=)\s*({BOUND})", s)
    if direction:
        comparison, boundary = direction.groups()
        value = _bound_value(boundary)
        if comparison == "=":
            return value, value, True, True
        if comparison.startswith("<"):
            return -math.inf, value, False, comparison == "<="
        return value, math.inf, comparison == ">=", False
    chain = re.fullmatch(rf"({BOUND})\s*(<=|<)\s*x\s*(<=|<)\s*({BOUND})", s)
    if chain:
        lo, left, right, hi = chain.groups()
        return _bound_value(lo), _bound_value(hi), left == "<=", right == "<="
    raise ValueError


def _split_input(s):
    # Keep an unspecified window distinct from a mathematical domain with endpoints.
    interval = re.search(
        rf"(?:,?\s+(?:on|over|for)\s+(?:(?:the interval|x\s*(?:in|∈|\\in))\s*)?|\s+)"
        rf"(?P<interval>[\[(]\s*({BOUND})\s*,\s*({BOUND})\s*[\])])\s*$",
        s,
        re.I,
    )
    window = None
    if interval:
        window = (
            _bound_value(interval[2]),
            _bound_value(interval[3]),
            interval["interval"][0] == "[",
            interval["interval"][-1] == "]",
        )
        s = s[: interval.start()].rstrip(" ,")
    else:
        extent = re.search(
            rf"\s+(?:(?:for\s+)?x\s+)?(?:from|between)\s+(?:x\s*=\s*)?({BOUND})"
            rf"\s+(?:to|and)\s+(?:x\s*=\s*)?({BOUND})\s*$",
            s,
            re.I,
        )
        if extent:
            window = (_bound_value(extent[1]), _bound_value(extent[2]), True, True)
            s = s[: extent.start()].rstrip(" ,")
    s = ASSIGN.sub("", s)
    if "\\begin{cases}" in s:
        if not s.startswith("\\begin{cases}") or not s.endswith("\\end{cases}"):
            raise ValueError
        chunks = s[len("\\begin{cases}") : -len("\\end{cases}")].split("\\\\")
    else:
        chunks = s.split(";")
    branches = []
    for chunk in chunks:
        parts = re.split(
            r"\s*&\s*|,?\s+\b(?:for|if|where|on|over)\s+", chunk.strip(), maxsplit=1, flags=re.I
        )
        node, label = _expression(parts[0].strip(" ,"))
        domain = _condition(parts[1]) if len(parts) == 2 else (-math.inf, math.inf, False, False)
        if domain[0] > domain[1] or (domain[0] == domain[1] and not all(domain[2:])):
            raise ValueError
        branches.append((node, label, domain))
    if len(branches) > 5:
        raise ValueError
    branches.sort(key=lambda b: (b[2][0], b[2][1]))
    for left, right in zip(branches, branches[1:]):
        a, b = left[2], right[2]
        if a[1] > b[0] or a[1] == b[0] and a[3] and b[2]:
            raise ValueError
    return branches, window


def _breaks(node, lo, hi):
    excluded = set()
    edges = set()
    vertical = set()
    for n in ast.walk(node):
        if isinstance(n, ast.BinOp):
            if isinstance(n.op, ast.Div):
                excluded.update(_roots(n.right))
            if isinstance(n.op, ast.Pow):
                constant_exponent = not any(
                    isinstance(v, ast.Name) and v.id == "x" for v in ast.walk(n.right)
                )
                if constant_exponent:
                    exp = _at(n.right, 0)
                    if exp is None or abs(exp) > 64:
                        raise ValueError
                    if not exp.is_integer():
                        if not (2 * exp).is_integer():
                            raise ValueError
                        edges.update(_roots(n.left))
                    if exp < 0:
                        excluded.update(_roots(n.left))
                # A nonconstant exponent on a nonpositive base need not define a real continuous curve.
                else:
                    if (
                        any(isinstance(v, ast.Name) and v.id == "x" for v in ast.walk(n.left))
                        or (_at(n.left, 0) or 0) <= 0
                    ):
                        raise ValueError
        if not isinstance(n, ast.Call):
            continue
        name = n.func.id
        arg = n.args[0]
        if name in ("sqrt", "ln", "log10"):
            zeros = _roots(arg)
            edges.update(zeros)
            if name != "sqrt":
                excluded.update(zeros)
                if n is node:
                    vertical.update(zeros)
        if name in ("sin", "cos", "tan"):
            # A finite sketch cannot resolve rapid oscillations or accumulation at a pole.
            p, q = _rational(arg)
            if len(q) > 1 or len(p) > 2 or not q[0]:
                raise ValueError
            if len(p) < 2:
                continue
            slope, base = p[1] / q[0], p[0] / q[0]
            if abs(slope) * (hi - lo) > (10 if name == "tan" else 40) * math.pi:
                raise ValueError
            if name == "tan":
                a, b = sorted((slope * lo + base, slope * hi + base))
                for k in range(
                    math.ceil((a - math.pi / 2) / math.pi), math.floor((b - math.pi / 2) / math.pi) + 1
                ):
                    root = (math.pi / 2 + k * math.pi - base) / slope
                    excluded.add(root)
                    if n is node:
                        vertical.add(root)
    return (
        {x for x in excluded if lo <= x <= hi},
        {x for x in edges if lo <= x <= hi},
        {x for x in vertical if lo <= x <= hi},
    )


def _roots_of_coefficients(p):
    if len(p) == 2:
        return [-p[0] / p[1]]
    if len(p) != 3:
        return []
    c, b, a = p
    d = b * b - 4 * a * c
    if d < 0:
        return []
    if d == 0:
        return [-b / (2 * a)]
    v = -0.5 * (b + math.copysign(math.sqrt(d), b))
    return [v / a, c / v]


def _num(v):
    return float(f"{v:.12g}") if v else 0.0


def _format(v):
    return f"{_num(v):g}"


def _formula_features(node, excluded, lo, hi):
    """Classify cancellations and poles before sampling; locate exact low-degree extrema."""
    try:
        p, q = _rational(node)
    except ValueError:
        return [], [], [], []
    if any(not math.isfinite(v) for v in (*p, *q)) or not any(q):
        raise ValueError
    marks = []
    poles = []
    horizontal = []
    slant = []
    for root in excluded:
        po, a = _first_nonzero(p, root)
        qo, b = _first_nonzero(q, root)
        if po < qo:
            poles.append(root)
        elif b:
            value = a / b if po == qo else 0.0
            marks.append({"x": _num(root), "y": _num(value), "open": True, "label": "Hole"})
    if len(q) > 1:
        if len(p) < len(q):
            horizontal.append(0.0)
        elif len(p) == len(q):
            horizontal.append(_num(p[-1] / q[-1]))
        elif len(p) == len(q) + 1:
            slope = p[-1] / q[-1]
            intercept = (p[-2] - slope * q[-2]) / q[-1]
            # A canceled denominator can leave the entire curve equal to this line.
            residual = [
                p[i] - (intercept * (q[i] if i < len(q) else 0) + slope * (q[i - 1] if i > 0 else 0))
                for i in range(len(p))
            ]
            if any(abs(c) > 1e-10 * max(abs(v) for v in p) for c in residual):
                slant.append({"slope": _num(slope), "intercept": _num(intercept)})
    d1 = _mul([i * c for i, c in enumerate(p) if i] or [0.0], q)
    d2 = _mul(p, [i * c for i, c in enumerate(q) if i] or [0.0])
    d1.extend([0.0] * (len(d2) - len(d1)))
    for i, c in enumerate(d2):
        d1[i] -= c
    derivative = _trim(d1)
    for x in _roots_of_coefficients(derivative):
        if not lo < x < hi or any(math.isclose(x, v, abs_tol=1e-8) for v in excluded):
            continue
        sign = _poly_at([i * c for i, c in enumerate(derivative) if i], x)
        y = _at(node, x)
        if sign and y is not None:
            marks.append(
                {"x": _num(x), "y": _num(y), "label": "Local minimum" if sign > 0 else "Local maximum"}
            )
    return marks, poles, horizontal, slant


def _domain_text(domain):
    a, b, left, right = domain
    if a == b:
        return "x = " + _format(a)
    parts = []
    if math.isfinite(a):
        parts.append(_format(a) + (" ≤ " if left else " < "))
    parts.append("x")
    if math.isfinite(b):
        parts.append((" ≤ " if right else " < ") + _format(b))
    return "".join(parts)


def _build(s, x_range):
    branches, interval = _split_input(s)
    if x_range is None:
        if interval:
            x_range = interval[:2]
        elif len(branches) == 1 and all(math.isfinite(x) for x in branches[0][2][:2]):
            x_range = branches[0][2][:2]
        elif len(branches) == 1 and math.isfinite(branches[0][2][0]) and branches[0][2][0] >= 5:
            x_range = (branches[0][2][0], branches[0][2][0] + 10)
        elif len(branches) == 1 and math.isfinite(branches[0][2][1]) and branches[0][2][1] <= -5:
            x_range = (branches[0][2][1] - 10, branches[0][2][1])
        else:
            x_range = (-5.0, 5.0)
    if (
        not isinstance(x_range, (list, tuple))
        or len(x_range) != 2
        or any(type(v) not in (int, float) for v in x_range)
    ):
        raise ValueError
    lo, hi = map(float, x_range)
    if not (-1e5 <= lo < hi <= 1e5 and hi - lo >= 1e-4):
        raise ValueError
    if interval and interval[0] >= interval[1]:
        raise ValueError
    marks = []
    poles = []
    horizontal = []
    slant = []
    lines = []
    formulas = []
    for node, label, domain in branches:
        formulas.append(
            label + (" for " + _domain_text(domain) if any(math.isfinite(x) for x in domain[:2]) else "")
        )
        a, b = max(lo, domain[0]), min(hi, domain[1])
        if interval:
            a, b = max(a, interval[0]), min(b, interval[1])
        if a > b:
            continue
        excluded, edges, known_poles = _breaks(node, a, b)
        features, vertical, flat, oblique = _formula_features(node, excluded, a, b)
        marks.extend(features)
        poles.extend(set(vertical) | known_poles)
        if len(branches) == 1 and not interval and not any(math.isfinite(x) for x in domain[:2]):
            horizontal.extend(flat)
            slant.extend(oblique)
        boundaries = set()
        if a == b and a not in (domain[0], domain[1]):
            continue
        for bound in [domain, interval] if interval else [domain]:
            for x, closed in zip(bound[:2], bound[2:]):
                if a <= x <= b:
                    boundaries.add(x)
        for x in boundaries - excluded:
            y = _at(node, x)
            if y is not None:
                closed = all(
                    (x != d[0] or d[2]) and (x != d[1] or d[3]) for d in [domain, interval] if d
                )
                marks.append(
                    {
                        "x": _num(x),
                        "y": _num(y),
                        "open": not closed,
                        "label": "Included endpoint" if closed else "Excluded endpoint",
                    }
                )
        cuts = sorted({a, b} | excluded | edges)
        for start, end in zip(cuts, cuts[1:]):
            n = max(12, math.ceil(360 * (end - start) / (hi - lo)))
            line = []
            for i in range(n + 1):
                x = start + (end - start) * i / n if i < n else end
                if (i == 0 and start in excluded) or (i == n and end in excluded):
                    continue
                y = _at(node, x)
                if y is None:
                    if len(line) > 1:
                        lines.append(line)
                    line = []
                else:
                    line.append([_num(x), _num(y)])
            if len(line) > 1:
                lines.append(line)
    # At coinciding piecewise endpoints, inclusion by either branch fills the point.
    merged = {}
    for mark in marks:
        key = (mark["x"], mark["y"])
        if key not in merged or not mark.get("open"):
            merged[key] = mark
    marks = list(merged.values())
    if not lines:
        raise ValueError
    values = sorted(y for line in lines for _, y in line)
    low, high = values[0], values[-1]
    if poles or len(values) > 20 and max(abs(low), abs(high)) > 100 * max(1, abs(median(values))):
        low, high = values[len(values) // 25], values[-1 - len(values) // 25]
    for p in marks:
        low, high = min(low, p["y"]), max(high, p["y"])
    span = high - low
    pad = 0.1 * span if span > 1e-8 else max(1.0, 0.1 * abs(high))
    ymin, ymax = low - pad, high + pad
    clipped = []
    for line in lines:
        visible = []
        for point in line:
            if ymin <= point[1] <= ymax:
                visible.append(point)
            else:
                if len(visible) > 1:
                    clipped.append(visible)
                visible = []
        if len(visible) > 1:
            clipped.append(visible)
    if not clipped or len(clipped) > 96 or len(marks) > 32:
        raise ValueError
    title = "y = " + "; ".join(formulas)
    result = {
        "title": title,
        "description": f"{title} for x from {_format(lo)} to {_format(hi)}.",
        "xRange": [lo, hi],
        "yRange": [_num(ymin), _num(ymax)],
        "segments": clipped,
    }
    if marks:
        result["points"] = marks
        result["description"] += (
            " "
            + "; ".join(f"{p['label']} at ({_format(p['x'])}, {_format(p['y'])})" for p in marks)
            + "."
        )
    asymptotes = {}
    if poles:
        asymptotes["vertical"] = sorted({_num(v) for v in poles})
    if horizontal:
        asymptotes["horizontal"] = sorted(set(horizontal))
    if slant:
        asymptotes["slant"] = slant
    if asymptotes:
        if any(len(group) > 12 for group in asymptotes.values()):
            raise ValueError
        result["asymptotes"] = asymptotes
        names = ["x = " + _format(v) for v in asymptotes.get("vertical", ())] + [
            "y = " + _format(v) for v in horizontal
        ]
        names.extend(f"y = {_format(v['slope'])}x {v['intercept']:+g}" for v in slant)
        result["description"] += " Asymptotes: " + ", ".join(names) + "."
    return result


def from_expression(expression, x_range=None):
    """Return graph coordinates or None when the exact target or its domain is unsupported."""
    if not isinstance(expression, str) or not 0 < len(expression) <= 650:
        return None
    try:
        return _build(_text(expression), x_range)
    except (ValueError, ArithmeticError, SyntaxError, TypeError, RecursionError):
        return None
