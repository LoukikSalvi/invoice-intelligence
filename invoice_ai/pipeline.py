"""Extract, check, then either accept the invoice or send it to a person."""
from .checks import problems
from .extract import flexible_extractor


def process(text, extractor=flexible_extractor):
    """`extractor` is any function from text to fields, including one that calls an LLM."""
    fields = extractor(text)
    issues = problems(fields)
    return {"fields": fields, "issues": issues, "route": "review" if issues else "accept"}
