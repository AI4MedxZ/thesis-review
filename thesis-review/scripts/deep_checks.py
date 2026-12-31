"""Recompute explicitly scoped comparisons. Never infer comparability from proximity."""
from decimal import Decimal
import re
from discourse import GENERAL_FRAME

FRAME = ("population", "baseline", "model", "target", "endpoint", "metric",
         "time", "unit", "adjustment")
NUMBER = re.compile(r"(?<![\d.,])[+−-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][+-]?\d+)?(?!\d|[.,]\d)")


def require(obj, keys):
    if not isinstance(obj, dict) or any(not isinstance(obj.get(k), str) or not obj[k].strip() for k in keys):
        raise ValueError("Missing Deep fields: " + ", ".join(keys))


def frame_fields(frame):
    if not isinstance(frame, dict):
        raise ValueError("Expected a comparison frame")
    fields = GENERAL_FRAME if any(k in frame for k in ("subject", "approach", "basis")) else FRAME
    require(frame, fields)
    if set(frame) != set(fields):
        raise ValueError("Use one complete general or quantitative frame")
    return fields


class Source:
    def __init__(self, doc, visual):
        self.rows = {r["id"]:r for r in doc["rows"]}
        self.tables = {t["caption"]:t["cells"] for t in doc.get("table_data", [])}
        self.visual = visual or {}

    def text(self, ref):
        p = ref["p"]
        if type(p) is not int or p not in self.rows:
            raise ValueError("Unknown evidence paragraph")
        text = self.rows[p]["text"]
        if "r" in ref or "c" in ref:
            if p not in self.tables or any(type(ref.get(k)) is not int or ref[k]<1 for k in ("r","c")):
                raise ValueError("Expected a Word table caption with positive row and column")
            try:
                text = str(self.tables[p][ref["r"]-1][ref["c"]-1])
            except IndexError:
                raise ValueError("Cell outside table") from None
        return text

    def anchor(self, ref):
        require(ref, ["quote"])
        if ref["quote"] not in self.text(ref):
            raise ValueError("Deep excerpt does not match P" + str(ref["p"]))
        if "page" in ref:
            page = ref["page"]
            if (type(page) is not int or not 1 <= page <= len(self.visual.get("pages", []))
                    or self.visual.get("matched", 0) < .4):
                raise ValueError("Unverified page reference")
            located = (self.rows[ref["p"]].get("page")
                       or self.visual.get("anchors", {}).get(str(ref["p"])))
            if located and int(located) != page:
                raise ValueError("Page differs from the located paragraph")
        return ref


def calculate(op, refs):
    """Operands reference one-based positions in an already validated evidence list."""
    require(op, ["kind","scope"])
    def excerpt(x):
        i = x["ref"]
        if type(i) is not int or not 1 <= i <= len(refs):
            raise ValueError("Bad comparison reference")
        return refs[i-1]["quote"]

    def number(x):
        require(x, ["value"])
        raw = x["value"]
        if raw not in (m[0] for m in NUMBER.finditer(excerpt(x))):
            raise ValueError("Numeric operand is absent or ambiguous")
        return Decimal(raw.replace(",", "").replace("−", "-"))

    def positive_int(x):
        v = number(x)
        if v <= 0 or v != int(v):
            raise ValueError("Expected a positive count")
        return int(v)

    def members(xs):
        found=set()
        for x in xs:
            require(x, ["name"])
            name=x["name"]
            if name not in excerpt(x):
                raise ValueError("Unanchored member")
            found.add(name)
        return found

    kind = op["kind"]
    if kind == "rank":
        require(op, ["metric","unit","direction"])
        if op["direction"] not in ("higher","lower"):
            raise ValueError("Rank direction required")
        values = {}
        for x in op["values"]:
            require(x, ["name"])
            if x["name"] in values:
                raise ValueError("Duplicate rank label")
            values[x["name"]] = number(x)
        if len(values)<2:
            raise ValueError("Need at least two comparable estimates")
        ordered = sorted(set(values.values()), reverse=op["direction"]=="higher")
        return [dict(rank=1+sum(v > val if op["direction"]=="higher" else v < val
                                 for v in values.values()), value=str(val),
                     names=[k for k,v in values.items() if v==val]) for val in ordered]
    if kind == "overlap":
        return sorted(members(op["excluded"]) & members(op["used"]))
    if kind == "flow":
        if not op["excluded"]:
            raise ValueError("Missing mutually exclusive exclusion counts")
        expected = number(op["initial"]) - sum(number(x) for x in op["excluded"])
        return dict(expected=str(expected), difference=str(number(op["final"])-expected))
    if kind == "schedule":
        period = positive_int(op["every"])
        epochs = positive_int(op["epochs"])
        batches = positive_int(op["batches"])
        return dict(per_batch=epochs*batches//period, per_epoch=epochs//period)
    if kind == "range":
        require(op, ["unit"])
        low, high = number(op["min"]), number(op["max"])
        a, b = number(op["observed_min"]), number(op["observed_max"])
        if high <= low or b <= a:
            raise ValueError("Invalid bounds")
        return dict(declared=str(high-low), observed=str(b-a), same_bounds=(low,high)==(a,b))
    if kind == "attribution":
        fields = []
        for frame in (op["claimed"],op["reported"]):
            fields.append(frame_fields({k:v for k,v in frame.items() if k != "ref"}))
            excerpt(frame)
        if fields[0] != fields[1]:
            raise ValueError("Use the same comparison dimensions for both sources")
        return [k for k in fields[0] if op["claimed"][k].strip()!=op["reported"][k].strip()]
    if kind == "adjustment":
        require(op, ["family","criterion"])
        primary, adjusted = members(op["nominal"]), members(op["adjusted"])
        return dict(nominal_only=sorted(primary-adjusted), adjusted=sorted(adjusted),
                    additional=sorted(adjusted-primary))
    raise ValueError("Unknown Deep calculation")
