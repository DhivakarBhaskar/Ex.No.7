"""
Personal Productivity Assistant
A simple command-line prototype for task management, scheduling,
wellness suggestions, general queries, and preference adaptation.

Run: python productivity_assistant.py
Data is stored locally in productivity_data.json.
"""
from datetime import datetime
import json
from pathlib import Path

DATA_FILE = Path("productivity_data.json")

DEFAULT_DATA = {"tasks": [], "events": [], "preferences": {"wellness_topics": ["hydration", "movement", "screen breaks"]}}

def load_data():
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            print("Could not read saved data. Starting with a fresh profile.")
    return DEFAULT_DATA.copy()

def save_data(data):
    DATA_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")

def parse_datetime(value):
    for fmt in ("%Y-%m-%d %H:%M", "%d-%m-%Y %H:%M"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            pass
    raise ValueError("Use YYYY-MM-DD HH:MM (example: 2026-12-03 18:00).")

def add_task(data):
    title = input("Task description: ").strip()
    if not title:
        print("Task description cannot be empty.")
        return
    due_text = input("Due date/time (YYYY-MM-DD HH:MM, or leave blank): ").strip()
    due = None
    if due_text:
        try:
            due = parse_datetime(due_text).isoformat(timespec="minutes")
        except ValueError as exc:
            print(exc)
            return
    priority = input("Priority (high/medium/low) [medium]: ").strip().lower() or "medium"
    if priority not in {"high", "medium", "low"}:
        print("Invalid priority. Using medium.")
        priority = "medium"
    data["tasks"].append({"title": title, "due": due, "priority": priority, "done": False})
    save_data(data)
    print("Task saved.")

def list_tasks(data):
    tasks = sorted(data["tasks"], key=lambda t: (t["done"], {"high": 0, "medium": 1, "low": 2}[t["priority"]], t["due"] or "9999"))
    if not tasks:
        print("No tasks yet.")
        return
    print("\nYOUR TASKS")
    for i, task in enumerate(tasks, 1):
        status = "Done" if task["done"] else "Pending"
        print(f"{i}. [{status}] {task['title']} | Priority: {task['priority']} | Due: {task['due'] or 'Not set'}")

def complete_task(data):
    pending = sorted(
        [task for task in data["tasks"] if not task["done"]],
        key=lambda task: (
            {"high": 0, "medium": 1, "low": 2}.get(task.get("priority", "medium"), 1),
            task.get("due") or "9999"
        )
    )
    if not pending:
        print("No pending tasks.")
        return

    print("\\nPENDING TASKS")
    for index, task in enumerate(pending, 1):
        print(
            f"{index}. {task['title']} | Priority: {task.get('priority', 'medium')} "
            f"| Due: {task.get('due') or 'Not set'}"
        )

    try:
        selected = int(input("Enter task number to mark complete: ")) - 1
        if not 0 <= selected < len(pending):
            raise ValueError
        pending[selected]["done"] = True
        save_data(data)
        print("Task marked complete.")
    except ValueError:
        print("Please enter a valid pending task number.")


def events_overlap(start, duration_minutes, other_start, other_duration_minutes):
    """Return True when two event time ranges overlap."""
    start_ts = start.timestamp()
    end_ts = start_ts + duration_minutes * 60
    other_start_ts = other_start.timestamp()
    other_end_ts = other_start_ts + other_duration_minutes * 60
    return start_ts < other_end_ts and end_ts > other_start_ts


def add_event(data):
    title = input("Event title: ").strip()
    if not title:
        print("Event title cannot be empty.")
        return
    when = input("Start date/time (YYYY-MM-DD HH:MM): ").strip()
    duration_text = input("Duration in minutes [60]: ").strip() or "60"
    try:
        start = parse_datetime(when)
        duration = int(duration_text)
        if duration <= 0:
            raise ValueError
    except ValueError:
        print("Enter a valid date/time and a positive duration.")
        return
    conflicts = []
    for event in data["events"]:
        old_start = parse_datetime(event["start"])
        if events_overlap(start, duration, old_start, event["duration"]):
            conflicts.append(event["title"])
    if conflicts:
        print("Scheduling conflict with: " + ", ".join(conflicts))
        if input("Save anyway? (y/n): ").strip().lower() != "y":
            print("Event not saved.")
            return
    data["events"].append({"title": title, "start": start.isoformat(timespec="minutes"), "duration": duration})
    data["events"].sort(key=lambda e: e["start"])
    save_data(data)
    print("Event saved.")

def show_schedule(data):
    if not data["events"]:
        print("No events scheduled.")
        return
    print("\nYOUR SCHEDULE")
    for event in sorted(data["events"], key=lambda e: e["start"]):
        print(f"- {event['start']} | {event['title']} ({event['duration']} min)")

def wellness_tip(data):
    topics = data["preferences"].get("wellness_topics", ["hydration", "movement", "screen breaks"])
    tips = {
        "hydration": "Keep water nearby and take regular water breaks.",
        "movement": "Take a short walk or stretch between long study sessions.",
        "screen breaks": "Try looking away from the screen regularly and relax your eyes.",
        "sleep": "Keep a consistent sleep routine and reduce screen use before bedtime.",
        "breathing": "Pause for a minute and take a few slow, comfortable breaths."
    }
    print("\nWELLNESS SUGGESTION")
    for topic in topics:
        print("- " + tips.get(topic, "Take a short pause and choose a healthy activity that feels comfortable."))

def update_preferences(data):
    print("Available topics: hydration, movement, screen breaks, sleep, breathing")
    raw = input("Enter preferred topics separated by commas: ").lower()
    topics = [x.strip() for x in raw.split(",") if x.strip()]
    allowed = {"hydration", "movement", "screen breaks", "sleep", "breathing"}
    topics = [x for x in topics if x in allowed]
    if not topics:
        print("No valid topics entered; preferences unchanged.")
        return
    data["preferences"]["wellness_topics"] = topics
    save_data(data)
    print("Preferences saved. Future wellness suggestions will use these topics.")

def general_query():
    question = input("Ask a general question: ").strip()
    print("\nThis prototype does not connect to a live LLM. Example response:")
    print(f"You asked: {question}")
    print("I can help break a topic into steps, explain it simply, or suggest a plan. Connect an LLM API to enable open-ended answers.")

def daily_summary(data):
    now = datetime.now()
    pending = [task for task in data["tasks"] if not task["done"]]
    completed = [task for task in data["tasks"] if task["done"]]
    overdue = []

    for task in pending:
        due = task.get("due")
        if due:
            try:
                if parse_datetime(due) < now:
                    overdue.append(task)
            except ValueError:
                continue

    print(
        f"\\nDAILY SUMMARY: {len(pending)} pending task(s), "
        f"{len(completed)} completed task(s), "
        f"{len(data['events'])} scheduled event(s)."
    )
    print(f"Overdue tasks: {len(overdue)}")
    if pending:
        print("Next actions:")
        for task in pending[:5]:
            status = "OVERDUE" if task in overdue else task.get("priority", "medium").upper()
            print(
                f"- {task['title']} [{status}, "
                f"due: {task.get('due') or 'not set'}]"
            )


def main():
    data = load_data()
    print("=" * 48)
    print("       PERSONAL PRODUCTIVITY ASSISTANT")
    print("=" * 48)
    while True:
        print("\n1 Add task  2 List tasks  3 Complete task")
        print("4 Add event  5 View schedule  6 Wellness tips")
        print("7 Update preferences  8 General query  9 Daily summary  0 Exit")
        choice = input("Choose an option: ").strip()
        actions = {"1": add_task, "2": list_tasks, "3": complete_task,
                   "4": add_event, "5": show_schedule, "6": wellness_tip,
                   "7": update_preferences, "8": general_query, "9": daily_summary}
        if choice == "0":
            save_data(data)
            print("Your data is saved locally. Goodbye!")
            break
        action = actions.get(choice)
        if action:
            action(data) if choice not in {"8"} else action()
        else:
            print("Choose a number from 0 to 9.")

if __name__ == "__main__":
    main()
