from datetime import time
import re


DAILY_HOURS = re.compile(
    r"Ежедневно\s+([0-2]\d:[0-5]\d)\s*[-–—]\s*([0-2]\d:[0-5]\d)(?:\s*\(МСК\))?",
    re.IGNORECASE,
)


def pickup_status(opening_hours, local_time):
    match = DAILY_HOURS.fullmatch(opening_hours.strip())
    if not match:
        return None
    try:
        opens, closes = (time.fromisoformat(value) for value in match.groups())
    except ValueError:
        return None
    if opens == closes:
        return None
    if opens < closes:
        return opens <= local_time < closes
    return local_time >= opens or local_time < closes
