# Ex. No. 7 — Personal Productivity Assistant

**Title:** Develop a prompt-based application tailored to personal needs using a Large Language Model (LLM).

## Aim
To design and demonstrate a personal productivity assistant that manages daily tasks, organises schedules, suggests wellness habits, answers general queries, and adapts to changing user preferences through natural-language-oriented prompts and a simple command-line prototype.

## Prompt
> Design a personal productivity assistant that can help manage daily tasks, schedule reminders, suggest wellness tips, and answer general queries. The assistant should interact using natural language and be adaptable to the user's changing preferences over time.

## Tools required
- ChatGPT (or another LLM) for prompt design and response generation
- Python 3.9 or later for the command-line prototype
- Any code editor or terminal

## System architecture diagram

The diagram below summarises the prototype flow, its four main feature areas, and the local JSON memory used to retain tasks, events, and preferences.

![Personal Productivity Assistant system overview](assets/productivity-assistant-overview.svg)

## Core requirements
| Feature | Requirement | Prototype implementation |
|---|---|---|
| Daily task manager | Add tasks, set due dates, choose priority, view pending work | Add/list/complete tasks and daily summary |
| Smart scheduler | Add events, check overlapping time slots | Event list and overlap warning before saving |
| Wellness assistant | Give practical wellness suggestions | Topic-based suggestions |
| General queries | Accept a question in natural language | Demonstration response; connect an LLM API for live answers |
| Preference adaptation | Remember changing interests | Preferences saved in local JSON file |

## Procedure

### 1. Define the core requirements
The assistant should accept task descriptions, deadlines, priorities, event details, wellness preferences, and general questions. It should provide clear, concise responses and avoid silently inventing dates or reminder delivery.

### 2. Construct prompts for each task
Use the following prompt templates with an LLM.

**A. Daily task manager**
```text
You are a personal productivity assistant. Convert the user's message into a task.
Extract the task title, due date/time (if explicitly provided), and priority.
If an essential detail is missing, ask one short clarification question.
Do not invent dates or claim that a notification was sent.
User: "Remind me to call mom at 6 PM."
```

**Example response**
```text
Task: Call mom
Time: 6:00 PM
Priority: Medium (default)
Status: Added to the task list. No external notification has been sent.
```

**B. Smart scheduler**
```text
You are a scheduling assistant. Read the event title, date, start time,
and duration. Compare it with existing events. If times overlap, explain
the conflict and ask whether the user wants to choose another time.
Never claim to create a real calendar notification unless a calendar
integration confirms it.
```

**Example response**
```text
Event: Project meeting
Start: 3:00 PM
Duration: 60 minutes
Schedule check: A possible overlap was found with the existing class.
Suggestion: Choose another free time or confirm that both events should remain.
```

**C. Wellness tips generator**
```text
You are a supportive wellness assistant. Suggest one or two general,
low-risk habits based on the user's selected topics. Keep advice practical,
optional, and non-medical. Ask for feedback and use it to update preferences.
```

**Example response**
```text
Today's suggestions:
1. Keep a water bottle nearby and take regular water breaks.
2. Stand up and stretch briefly between long study sessions.
Would you prefer more hydration, movement, sleep, or screen-break tips?
```

**D. General query assistant**
```text
You are a clear and helpful general assistant. Answer the user's question
in simple language. If the question is ambiguous, ask for clarification.
Separate verified facts from assumptions and do not invent sources.
```

### 3. Simulate natural user interaction
The Python command-line program in `productivity_assistant.py` provides a menu to add, list, and complete tasks; add and view events; view wellness suggestions; change preferences; ask a sample general query; and view a daily summary. Task and event details are entered through guided prompts rather than unrestricted natural-language parsing.

Run it:
```bash
python productivity_assistant.py
```

No third-party Python packages are required. The program saves tasks, events, and preferences in `productivity_data.json` in the current folder.

### 4. Collect feedback and adapt
Select **Update preferences** and enter topics such as `sleep, breathing`. The assistant saves these choices and uses them for later wellness suggestions. This demonstrates preference adaptation using user feedback.

### 5. Basic memory
The JSON file acts as simple local memory. It stores task status, scheduled events, and wellness preferences between program runs. It is a demonstration only; it is not cloud-synchronised or connected to a real notification service.

## Expected output

### Personal Productivity Assistant Features

**1. Daily Task Manager**
- Accepts task descriptions and optional due dates.
- Supports high, medium, and low priority.
- Displays pending and completed tasks.
- Provides a daily summary.

**2. Smart Scheduler**
- Stores event title, start date/time, and duration.
- Checks whether a new event overlaps an existing event.
- Warns the user and asks before saving a conflicting event.

**3. Wellness Tips Generator**
- Suggests hydration, movement, screen breaks, sleep, and breathing habits.
- Uses saved preferences to select suggestions.
- Allows the user to update preferences at any time.

**4. General Query Support**
- Accepts a question through the command-line interface.
- The current prototype echoes the question and displays a demonstration guidance response; it does not generate a live answer from an LLM.
- Live LLM answers require an API integration.

## Sample interaction

```text
PERSONAL PRODUCTIVITY ASSISTANT

Choose an option: 1
Task description: Complete Computer Networks assignment
Due date/time: 2026-12-04 18:00
Priority: high
Task saved.

Choose an option: 4
Event title: Project discussion
Start date/time: 2026-12-04 15:00
Duration in minutes: 60
Event saved.

Choose an option: 7
Enter preferred topics: sleep, screen breaks
Preferences saved.

Choose an option: 6
WELLNESS SUGGESTION
- Keep a consistent sleep routine and reduce screen use before bedtime.
- Try looking away from the screen regularly and relax your eyes.

Choose an option: 9
DAILY SUMMARY: 1 pending task(s), 0 completed task(s), 1 scheduled event(s).
```

*The dates and entries above are sample demonstration data, not actual user appointments. A copy of the representative terminal transcript is available in [`sample_output.txt`](sample_output.txt).*

## Result
A prompt-based personal productivity assistant prototype was designed and implemented. The exercise demonstrates guided task entry and organisation, schedule-conflict checking, wellness suggestions, a demonstration general-query interface, and preference adaptation through local JSON memory. It also shows how task-specific prompts can guide an LLM to produce structured and useful responses. Real reminders and live LLM answers would require integration with notification and LLM services.

## Limitations and future enhancements
- Integrate an LLM API for real open-ended answers and natural-language task extraction.
- Connect a calendar and notification service for actual reminders.
- Add authentication and encrypted storage before handling personal data.
- Add recurring tasks, time-zone support, and richer scheduling suggestions.
