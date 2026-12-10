"""Gradescope connector.

Gradescope has no calendar export, so this uses the unofficial `gradescopeapi`
library, which logs in with a Gradescope email + password. If you sign in to
Gradescope through school SSO, set a Gradescope password first via
"Forgot password" on gradescope.com.
"""
from datetime import timezone

from gradescopeapi.classes.connection import GSConnection

from ..models import Event

BASE = "https://www.gradescope.com"


def fetch(email: str, password: str) -> list[Event]:
    conn = GSConnection()
    conn.login(email, password)  # raises ValueError on bad credentials
    events: list[Event] = []
    try:
        courses = conn.account.get_courses().get("student", {})
        for course_id, course in courses.items():
            for a in conn.account.get_assignments(course_id):
                if not a.due_date:
                    continue
                due = a.due_date if a.due_date.tzinfo else a.due_date.replace(tzinfo=timezone.utc)
                events.append(
                    Event(
                        id=f"gradescope-{course_id}-{a.assignment_id or a.name}",
                        source="gradescope",
                        title=a.name,
                        course=course.name,
                        kind="due",
                        start=due,
                        url=f"{BASE}/courses/{course_id}"
                        + (f"/assignments/{a.assignment_id}" if a.assignment_id else ""),
                        # Treat anything already submitted as done
                        done=(a.submissions_status or "").lower() not in ("", "no submission"),
                    )
                )
    finally:
        try:
            conn.logout()
        except Exception:
            pass
    return events
