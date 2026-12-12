"""Optional: let an LLM suggest career groups for the titles the rules sent to review.

The suggestion is written next to each title in outputs/career_review_queue.csv;
a person still makes the final call. Needs `pip install anthropic` and an
ANTHROPIC_API_KEY. Pass a fake client in tests.
"""
import json
import os

from .careers import GROUPS

PROMPT = """You sort job titles of former college athletes into career groups.
Groups (code: name): {groups}
Use GRD for students in grad school, UNK when the title doesn't name a job.
Return only a JSON list, one item per title, in the same order:
[{{"title": "...", "group": "<code>", "confidence": <0 to 1>}}]
Titles:
{titles}"""
VALID = set(GROUPS) | {"GRD", "UNK"}


def suggest_groups(titles, client=None, model=None):
    """-> {title: (group code or None, confidence)}"""
    if not titles:
        return {}
    if client is None:
        import anthropic  # only needed when this step is used
        client = anthropic.Anthropic()
    model = model or os.environ.get("CAREER_MODEL", "claude-haiku-5-5")
    groups = "; ".join(f"{k}: {v}" for k, v in GROUPS.items())
    msg = client.messages.create(model=model, max_tokens=2000, messages=[
        {"role": "user", "content": PROMPT.format(groups=groups, titles=json.dumps(titles, ensure_ascii=False))}])
    text = msg.content[0].text
    items = json.loads(text[text.find("["): text.rfind("]") + 1])
    out = {}
    for item in items:
        group = item.get("group")
        out[item.get("title")] = (group if group in VALID else None, float(item.get("confidence", 0)))
    return out
