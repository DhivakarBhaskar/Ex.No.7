"""
Personal Productivity Assistant
Natural-language CLI with local memory, reminders, schedule conflict checks,
free-slot suggestions, preference adaptation, and optional OpenAI-compatible LLM.

Run: python productivity_assistant.py
Optional LLM: set OPENAI_API_KEY and optionally OPENAI_MODEL.
Optional desktop notifications: pip install plyer
"""
from datetime import datetime, timedelta
from pathlib import Path
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request

DATA_FILE = Path("productivity_data.json")
DATA_LOCK = threading.Lock()
DEFAULT_DATA = {
    "tasks": [],
    "events": [],
    "preferences": {
        "wellness_topics": ["hydration", "movement", "screen breaks"],
        "response_style": "simple",
    },
}
ALLOWED_TOPICS = {"hydration", "movement", "screen breaks", "sleep", "breathing"}
TIPS = {
    "hydration": "Keep water nearby and take regular water breaks.",
    "movement": "Take a short walk or stretch between long study sessions.",
    "screen breaks": "Look away from the screen regularly and relax your eyes.",
    "sleep": "Keep a consistent sleep routine and reduce screen use before bedtime.",
    "breathing": "Pause for a minute and take a few slow, comfortable breaths.",
}


def load_data():
    if not DATA_FILE.exists():
        return json.loads(json.dumps(DEFAULT_DATA))
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        for key, value in DEFAULT_DATA.items():
            data.setdefault(key, json.loads(json.dumps(value)))
        data["preferences"].setdefault("wellness_topics", DEFAULT_DATA["preferences"]["wellness_topics"])
        data["preferences"].setdefault("response_style", "simple")
        return data
    except (json.JSONDecodeError, OSError):
        print("Warning: saved data could not be read. Starting with an empty profile.")
        return json.loads(json.dumps(DEFAULT_DATA))


def save_data(data):
    with DATA_LOCK:
        DATA_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def parse_datetime(value):
    value = value.strip()
    for fmt in ("%Y-%m-%d %H:%M", "%d-%m-%Y %H:%M", "%Y-%m-%dT%H:%M"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError("Use YYYY-MM-DD HH:MM (example: 2026-12-05 18:00).")


def parse_natural_datetime(text, now=None):
    """Parse common phrases such as 'tomorrow at 6 PM' without guessing silently."""
    now = now or datetime.now()
    value = text.lower()
    explicit = re.search(r"\b(\d{4}-\d{2}-\d{2})[ T](\d{1,2}:\d{2})\b", value)
    if explicit:
        return datetime.strptime(explicit.group(1) + " " + explicit.group(2), "%Y-%m-%d %H:%M")

    day = now.date()
    if "tomorrow" in value:
        day += timedelta(days=1)
    elif re.search(r"\bday after tomorrow\b", value):
        day += timedelta(days=2)

    time_match = re.search(r"\b(?:at\s*)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", value)
    if not time_match:
        time_match = re.search(r"\bat\s+(\d{1,2})(?::(\d{2}))?\b", value)
    if not time_match:
        return None

    hour = int(time_match.group(1))
    minute = int(time_match.group(2) or 0)
    meridiem = time_match.group(3) if len(time_match.groups()) >= 3 else None
    if minute > 59 or hour > 12 or hour < 1:
        return None
    if meridiem == "pm" and hour != 12:
        hour += 12
    elif meridiem == "am" and hour == 12:
        hour = 0
    elif meridiem is None and hour <= 12:
        # Without AM/PM, accept only an unambiguous 24-hour value.
        if hour > 12:
            return None
        if day == now.date() and hour <= now.hour:
            return None
    result = datetime.combine(day, datetime.min.time()).replace(hour=hour, minute=minute)
    if result <= now and "tomorrow" not in value and "today" not in value:
        result += timedelta(days=1)
    return result


def _priority(text):
    match = re.search(r"\b(high|medium|low)\s+priority\b|\bpriority\s+(high|medium|low)\b", text.lower())
    return next((part for part in (match.groups() if match else ()) if part), "medium")


def add_task(data, title, due=None, priority="medium"):
    title = title.strip()
    if not title:
        print("Task description cannot be empty.")
        return
    task = {
        "title": title,
        "due": due.isoformat(timespec="minutes") if due else None,
        "priority": priority if priority in {"high", "medium", "low"} else "medium",
        "done": False,
        "notified": False,
    }
    data["tasks"].append(task)
    save_data(data)
    print(f"Task saved: {title}")
    if due:
        print("Reminder set for " + due.strftime("%d %b %Y, %I:%M %p") + ". Keep the app running for notifications.")


def add_task_interactive(data):
    title = input("Task description: ").strip()
    due_text = input("Due date/time (YYYY-MM-DD HH:MM, blank for none): ").strip()
    due = None
    if due_text:
        try:
            due = parse_datetime(due_text)
        except ValueError as exc:
            print(exc)
            return
    priority = input("Priority (high/medium/low) [medium]: ").strip().lower() or "medium"
    add_task(data, title, due, priority)


def list_tasks(data):
    tasks = sorted(data["tasks"], key=lambda t: (t.get("done", False), {"high": 0, "medium": 1, "low": 2}.get(t.get("priority", "medium"), 1), t.get("due") or "9999"))
    if not tasks:
        print("No tasks yet.")
        return
    print("\nYOUR TASKS")
    for index, task in enumerate(tasks, 1):
        status = "Done" if task.get("done") else "Pending"
        print(f"{index}. [{status}] {task['title']} | {task.get('priority', 'medium')} | Due: {task.get('due') or 'Not set'}")


def complete_task(data):
    pending = [task for task in data["tasks"] if not task.get("done")]
    if not pending:
        print("No pending tasks.")
        return
    for index, task in enumerate(pending, 1):
        print(f"{index}. {task['title']}")
    try:
        selected = int(input("Task number to complete: ")) - 1
        pending[selected]["done"] = True
        save_data(data)
        print("Task marked complete.")
    except (ValueError, IndexError):
        print("Enter a valid pending task number.")


def events_overlap(start, duration_minutes, other_start, other_duration_minutes):
    return start < other_start + timedelta(minutes=other_duration_minutes) and start + timedelta(minutes=duration_minutes) > other_start


def add_event_record(data, title, start, duration):
    conflicts = []
    for event in data["events"]:
        old_start = parse_datetime(event["start"])
        if events_overlap(start, duration, old_start, int(event["duration"])):
            conflicts.append(event["title"])
    if conflicts:
        print("Scheduling conflict with: " + ", ".join(conflicts))
        if input("Save anyway? (y/n): ").strip().lower() != "y":
            print("Event not saved.")
            return False
    data["events"].append({"title": title, "start": start.isoformat(timespec="minutes"), "duration": duration})
    data["events"].sort(key=lambda item: item["start"])
    save_data(data)
    print(f"Event saved: {title} at {start.strftime('%d %b %Y, %I:%M %p')}")
    return True


def add_event_interactive(data):
    title = input("Event title: ").strip()
    try:
        start = parse_datetime(input("Start date/time (YYYY-MM-DD HH:MM): "))
        duration = int(input("Duration in minutes [60]: ").strip() or "60")
        if not title or duration <= 0:
            raise ValueError
    except ValueError:
        print("Enter a title, valid date/time, and positive duration.")
        return
    add_event_record(data, title, start, duration)


def show_schedule(data):
    if not data["events"]:
        print("No events scheduled.")
        return
    print("\nYOUR SCHEDULE")
    for event in sorted(data["events"], key=lambda item: item["start"]):
        start = parse_datetime(event["start"])
        print(f"- {start.strftime('%d %b %Y, %I:%M %p')} | {event['title']} ({event['duration']} min)")


def find_free_slots(data, target_date=None, duration=60, day_start=9, day_end=18):
    target_date = target_date or datetime.now().date()
    busy = []
    for event in data["events"]:
        start = parse_datetime(event["start"])
        if start.date() == target_date:
            busy.append((start, start + timedelta(minutes=int(event["duration"]))))
    busy.sort()
    cursor = datetime.combine(target_date, datetime.min.time()).replace(hour=day_start)
    end_of_day = datetime.combine(target_date, datetime.min.time()).replace(hour=day_end)
    slots = []
    for start, end in busy:
        if start > cursor and (start - cursor).total_seconds() >= duration * 60:
            slots.append((cursor, start))
        cursor = max(cursor, end)
    if end_of_day > cursor and (end_of_day - cursor).total_seconds() >= duration * 60:
        slots.append((cursor, end_of_day))
    return slots


def suggest_free_slots(data):
    raw = input("Date (YYYY-MM-DD, blank for today): ").strip()
    try:
        target = datetime.strptime(raw, "%Y-%m-%d").date() if raw else datetime.now().date()
        duration = int(input("Minimum free time in minutes [60]: ").strip() or "60")
        if duration <= 0:
            raise ValueError
    except ValueError:
        print("Enter a valid date and positive duration.")
        return
    slots = find_free_slots(data, target, duration)
    print(f"\nFREE SLOTS ON {target:%d %b %Y} (09:00–18:00)")
    if not slots:
        print("No matching free slot found.")
        return
    for start, end in slots:
        print(f"- {start:%I:%M %p} to {end:%I:%M %p} ({int((end-start).total_seconds()/60)} min)")


def wellness_tip(data):
    topics = data["preferences"].get("wellness_topics", DEFAULT_DATA["preferences"]["wellness_topics"])
    print("\nWELLNESS SUGGESTIONS")
    for topic in topics:
        if topic in TIPS:
            print("- " + TIPS[topic])


def update_preferences(data):
    print("Topics: hydration, movement, screen breaks, sleep, breathing")
    raw = input("Preferred topics (comma-separated): ").lower()
    topics = [part.strip() for part in raw.split(",") if part.strip() in ALLOWED_TOPICS]
    if not topics:
        print("No valid topics entered; preferences unchanged.")
        return
    data["preferences"]["wellness_topics"] = topics
    style = input("Response style (simple/detailed) [keep current]: ").strip().lower()
    if style in {"simple", "detailed"}:
        data["preferences"]["response_style"] = style
    save_data(data)
    print("Preferences saved and will be used in future suggestions.")


def check_due_reminders(data, send_desktop=True):
    now = datetime.now()
    due_tasks = []
    for task in data["tasks"]:
        if task.get("done") or task.get("notified") or not task.get("due"):
            continue
        try:
            due = datetime.fromisoformat(task["due"])
        except ValueError:
            continue
        if due <= now:
            due_tasks.append(task)
    for task in due_tasks:
        message = f"Task due: {task['title']}"
        delivered = False
        if send_desktop:
            try:
                from plyer import notification
                notification.notify(title="Personal Productivity Assistant", message=message, timeout=10)
                delivered = True
            except Exception:
                pass
        if not delivered:
            print("\n[REMINDER] " + message)
        task["notified"] = True
    if due_tasks:
        save_data(data)
    return len(due_tasks)


def reminder_worker(stop_event, data):
    """Check reminders periodically while the CLI is open."""
    while not stop_event.wait(15):
        check_due_reminders(data)


def natural_language_command(data):
    text = input("\nYou: ").strip()
    if not text:
        return
    lower = text.lower()

    if any(word in lower for word in ("wellness", "health tip", "wellbeing", "well-being")):
        wellness_tip(data)
        return
    if "free slot" in lower or "free time" in lower or "available time" in lower:
        target_dt = parse_natural_datetime(lower)
        target_date = target_dt.date() if target_dt else (datetime.now().date() + (timedelta(days=1) if "tomorrow" in lower else timedelta()))
        slots = find_free_slots(data, target_date)
        print(f"Free slots on {target_date:%d %b %Y}:")
        for start, end in slots:
            print(f"- {start:%I:%M %p} to {end:%I:%M %p}")
        if not slots:
            print("No free hour found between 9 AM and 6 PM.")
        return
    if lower.startswith(("schedule ", "add event ", "book ")):
        cleaned = re.sub(r"^(schedule|add event|book)\s+", "", text, flags=re.I)
        start = parse_natural_datetime(cleaned)
        if not start:
            print("Please include a time, for example: Schedule project meeting tomorrow at 3 PM.")
            return
        duration_match = re.search(r"\b(\d+)\s*(?:minutes?|mins?)\b", lower)
        duration = int(duration_match.group(1)) if duration_match else 60
        title = re.sub(r"\b(?:tomorrow|today|day after tomorrow|at\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?|\d{1,2}(?::\d{2})?\s*(?:am|pm)|for\s+\d+\s*(?:minutes?|mins?))\b", "", cleaned, flags=re.I).strip(" ,")
        add_event_record(data, title or "New event", start, duration)
        return
    if any(phrase in lower for phrase in ("remind me", "add task", "create task", "todo", "to-do")):
        due = parse_natural_datetime(text)
        title = re.sub(r"^(?:please\s+)?(?:remind me to|remind me|add task|create task|todo|to-do)\s*", "", text, flags=re.I)
        title = re.sub(r"\b(?:tomorrow|today|at\s+\d{1,2}(?::\d{2})?\s*(?:am|pm)?|\d{1,2}(?::\d{2})?\s*(?:am|pm))\b", "", title, flags=re.I).strip(" ,.")
        add_task(data, title, due, _priority(text))
        return
    if lower in {"show tasks", "list tasks", "my tasks"}:
        list_tasks(data)
        return
    if lower in {"show schedule", "my schedule", "list events"}:
        show_schedule(data)
        return
    if lower in {"summary", "daily summary", "today summary"}:
        daily_summary(data)
        return
    answer = ask_llm(text, data)
    print("\nAssistant: " + answer)


def ask_llm(question, data):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return ("I can manage tasks, reminders, schedules and wellness preferences offline. "
                "For open-ended AI answers, set OPENAI_API_KEY in your environment and restart the app.")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
    style = data["preferences"].get("response_style", "simple")
    system_prompt = (
        "You are a helpful personal productivity assistant. Answer accurately and concisely. "
        "Do not claim to create reminders, calendar events, or notifications; the local app handles those. "
        f"Use a {style} response style. Give general, non-medical wellness information only."
    )
    payload = json.dumps({
        "model": model,
        "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": question}],
        "temperature": 0.5,
    }).encode("utf-8")
    request = urllib.request.Request(
        os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/") + "/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
        return result["choices"][0]["message"]["content"].strip()
    except (urllib.error.URLError, KeyError, IndexError, json.JSONDecodeError, TimeoutError) as exc:
        return f"The LLM service could not be reached ({exc}). Your saved tasks and schedules are still available."


def daily_summary(data):
    now = datetime.now()
    pending = [task for task in data["tasks"] if not task.get("done")]
    completed = [task for task in data["tasks"] if task.get("done")]
    overdue = []
    for task in pending:
        if task.get("due"):
            try:
                if datetime.fromisoformat(task["due"]) < now:
                    overdue.append(task)
            except ValueError:
                pass
    today_events = [event for event in data["events"] if parse_datetime(event["start"]).date() == now.date()]
    print(f"\nDAILY SUMMARY: {len(pending)} pending, {len(completed)} completed, {len(today_events)} event(s) today.")
    print(f"Overdue tasks: {len(overdue)}")
    for task in sorted(pending, key=lambda item: {"high": 0, "medium": 1, "low": 2}.get(item.get("priority", "medium"), 1))[:5]:
        print(f"- {task['title']} [{task.get('priority', 'medium').upper()} | due {task.get('due') or 'not set'}]")


def main():
    data = load_data()
    stop_event = threading.Event()
    worker = threading.Thread(target=reminder_worker, args=(stop_event, data), daemon=True)
    worker.start()
    print("=" * 58)
    print("             PERSONAL PRODUCTIVITY ASSISTANT")
    print("Type a natural-language request using option 1.")
    print("Desktop notifications require: pip install plyer")
    print("=" * 58)
    try:
        while True:
            check_due_reminders(data, send_desktop=False)
            print("\n1 Natural-language command  2 Add task  3 List tasks  4 Complete task")
            print("5 Add event  6 View schedule  7 Find free slots  8 Wellness tips")
            print("9 Update preferences  10 General AI query  11 Daily summary  12 Exit")
            choice = input("Choose an option: ").strip()
            if choice == "1":
                natural_language_command(data)
            elif choice == "2":
                add_task_interactive(data)
            elif choice == "3":
                list_tasks(data)
            elif choice == "4":
                complete_task(data)
            elif choice == "5":
                add_event_interactive(data)
            elif choice == "6":
                show_schedule(data)
            elif choice == "7":
                suggest_free_slots(data)
            elif choice == "8":
                wellness_tip(data)
            elif choice == "9":
                update_preferences(data)
            elif choice == "10":
                ask = input("Ask a general question: ").strip()
                print("\nAssistant: " + ask_llm(ask, data))
            elif choice == "11":
                daily_summary(data)
            elif choice == "12":
                save_data(data)
                print("Your data is saved locally. Goodbye!")
                break
            else:
                print("Choose a number from 1 to 12.")
    except (KeyboardInterrupt, EOFError):
        print("\nExiting safely. Your data is saved.")
        save_data(data)
    finally:
        stop_event.set()


if __name__ == "__main__":
    main()
