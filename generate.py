"""Build static Pages files from the latest schedule snapshot."""
import json
import re
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from jinja2 import Environment, FileSystemLoader, StrictUndefined

ROOT = Path(__file__).parent
TZ = ZoneInfo("Asia/Jerusalem")
DAYS = "ראשון שני שלישי רביעי חמישי שישי שבת".split()
GROUPS = {
    "hasadot": "השדות",
    "haifa": "חיפה",
    "amakim": "העמקים",
    "menashe": "רצי מנשה",
    "tivon": "טבעון/רמת ישי/מגידו",
}
SHARED = "כל הקבוצות"


def week_start(title, reference):
    match = re.search(r"(\d{1,2})(?:\.(\d{1,2}))?\s*[-–]\s*(\d{1,2})\.(\d{1,2})", title)
    if not match:
        raise ValueError(f"Missing week in {title!r}")
    day, month, _, end_month = match.groups()
    candidates = []
    for year in range(reference.year - 1, reference.year + 2):
        try:
            candidates.append(date(year, int(month or end_month), int(day)))
        except ValueError:
            continue  # February 29
    start = min(candidates, key=lambda d: abs(d - reference))
    if start.weekday() != 6:
        raise ValueError(f"Expected Sunday as week start, got {start}")
    return start


def classify(label):
    parts = re.split(r"\s*[:–-]\s*", label, maxsplit=1)
    name = re.sub(r"^פנו דרך\s+", "", parts[0])
    name = re.sub(r"\s*/\s*", "/", name)
    for key, display in {**GROUPS, "all": SHARED}.items():
        if name == display:
            return key, display, parts[1] if len(parts) > 1 and parts[1] else None
    return None, label, None


def normalize(data):
    updated = datetime.fromisoformat(data["scraped_at"]).astimezone(TZ)
    start = week_start(data["title"], updated.date())
    sessions = []
    for day in data["days"]:
        when = start + timedelta(days=DAYS.index(day["day"]))
        if not day["sessions"]:
            raise ValueError(f"No sessions parsed for {when}")
        for raw in day["sessions"]:
            clock = datetime.strptime(raw["time"], "%H:%M").time()
            instant = datetime.combine(when, clock, TZ)
            key, name, workout = classify(raw["group"])
            independent = raw["location"].strip() == "שיעורי בית"
            sessions.append(dict(
                starts_at=instant.isoformat(), group_id=key, group_name=name,
                workout=workout, original_label=raw["group"],
                location=None if independent else raw["location"] or None,
                instructions=raw["location"] if independent else None,
            ))
    if not sessions:
        raise ValueError("Refusing to publish an empty schedule")
    sessions.sort(key=lambda s: s["starts_at"])
    return dict(schema_version=1, title=data["title"], timezone=TZ.key,
                week_start=start.isoformat(), week_end=(start + timedelta(days=6)).isoformat(),
                scraped_at=data["scraped_at"], sessions=sessions)


def previous_json(path):
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def build(data, output=ROOT):
    schedule = normalize(data)
    previous = previous_json(output / "schedule.json")
    # Keep the scrape time of the published snapshot until its contents change.
    if (previous.get("scraped_at") and previous.get("days") == data["days"]
            and all(previous.get(k) == v for k, v in schedule.items() if k != "scraped_at")):
        schedule["scraped_at"] = previous["scraped_at"]
    template = Environment(
        loader=FileSystemLoader(ROOT / "templates"), autoescape=True,
        undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True,
    ).get_template("index.html")
    files = {}
    for key, name in {None: SHARED, **GROUPS}.items():
        prefix = f"groups/{key}" if key else "schedule"
        page = f"groups/{key}/index.html" if key else "index.html"
        selected = [s for s in schedule["sessions"]
                    if not key or s["group_id"] in (key, "all")]
        feed = dict(schedule, sessions=selected)
        if key:
            feed["for_group"] = key
        else:
            feed.pop("scraped_at")
            feed["days"] = data["days"]  # Preserve existing consumers.
            feed["scraped_at"] = schedule["scraped_at"]
        files[prefix + ".json"] = json.dumps(feed, ensure_ascii=False, indent=2)
        days = {}
        for session in selected:
            d = date.fromisoformat(session["starts_at"][:10])
            days.setdefault(d, []).append(session)
        files[page] = template.render(
            feed=feed, days=days, weekdays=DAYS, groups=GROUPS, selected=key,
            name=name, json_url=f"/{prefix}.json",
            updated=datetime.fromisoformat(feed["scraped_at"]).astimezone(TZ),
        )
    for path, content in files.items():
        target = output / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    build(json.loads((ROOT / "schedule.json").read_text(encoding="utf-8")))
