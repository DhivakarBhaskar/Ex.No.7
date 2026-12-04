# Ex. No. 7 — Personal Productivity Assistant
# Name:Dhivakar B
# Register no:212225040075
**Title:** Develop a prompt-based application tailored to personal needs using a Large Language Model (LLM).

## Aim
Design a personal productivity assistant that manages daily tasks, reminders, schedules, wellness suggestions, general queries, and changing user preferences through natural-language interaction.

## Original prompt
> Design a personal productivity assistant that can help manage daily tasks, schedule reminders, suggest wellness tips, and answer general queries. The assistant should interact using natural language and be adaptable to the user's changing preferences over time.

## Features implemented

| Feature | What the application does |
|---|---|
| Natural-language task entry | Understands common commands such as "Remind me to call mom tomorrow at 6 PM". |
| Task manager | Saves tasks, deadlines, priorities, pending/completed status and daily summaries. |
| Reminders | Checks due tasks while the application is running; can show console reminders or desktop notifications. |
| Smart scheduler | Saves events and warns about overlapping appointments. |
| Free-time finder | Finds available slots between 9 AM and 6 PM for a selected date and duration. |
| Wellness assistant | Suggests hydration, movement, sleep, breathing and screen-break habits. |
| Preference adaptation | Saves preferred wellness topics and response style in local JSON memory. |
| General queries | Works offline with a clear fallback; optionally connects to an OpenAI-compatible chat-completions API. |

## System architecture

![Personal Productivity Assistant system overview](assets/productivity-assistant-overview.svg)

## Procedure

### 1. Define core requirements
- Accept task descriptions, due dates, priorities and event details.
- Identify scheduling conflicts and available time slots.
- Suggest practical, optional, non-medical wellness habits.
- Answer general questions and adapt responses to saved preferences.
- Preserve data between application runs.

### 2. Construct prompts for LLM tasks

**A. Task manager prompt**
\`\`\`text
You are a personal productivity assistant. Convert the user's message into
a task title, due date/time and priority. Extract dates only when clearly
provided. Ask a concise clarification question when the date or task is
ambiguous. Never claim a notification was delivered unless confirmed.
\`\`\`

**B. Smart scheduler prompt**
\`\`\`text
You are a scheduling assistant. Extract the event title, date, start time
and duration. Compare the proposed time with existing events. Explain
overlaps and suggest available alternatives. Never silently overwrite
an existing appointment.
\`\`\`

**C. Wellness prompt**
\`\`\`text
You are a supportive wellness assistant. Suggest one or two general,
low-risk habits based on the user's saved topics and feedback. Keep advice
optional, practical and non-medical. Adapt future suggestions when the
user changes their preferences.
\`\`\`

**D. General query prompt**
\`\`\`text
Answer the user's question accurately and clearly. Match the saved response
style. State uncertainty where appropriate. Do not invent sources, and do
not claim to perform task, calendar or notification actions.
\`\`\`

### 3. Run and simulate natural interaction

Install Python 3.9 or later, then run:

\`\`\`bash
python productivity_assistant.py
\`\`\`

Choose **1 — Natural-language command** and try:

- \`Remind me to call mom tomorrow at 6 PM\`
- \`Add task finish the lab record at 8 PM high priority\`
- \`Schedule project meeting tomorrow at 3 PM for 60 minutes\`
- \`Find free time tomorrow\`
- \`Show my tasks\`
- \`Give me a wellness tip\`

The parser supports common date/time phrases and explicit \`YYYY-MM-DD HH:MM\` dates. It is a lightweight rule-based parser, not a full conversational NLP engine.

### 4. Collect feedback and adapt
Choose **Update preferences** and enter topics such as \`sleep, screen breaks\`. Choose simple or detailed response style. The selections are saved and used in later wellness suggestions and LLM prompts.

### 5. Basic memory
The program creates \`productivity_data.json\` automatically. It stores tasks, reminder status, events and preferences locally. Do not commit this personal data file to GitHub.

## Reminder and LLM setup

### Console and desktop reminders
Due reminders are checked while the application is running. For Windows desktop notifications, install the optional package:

\`\`\`bash
pip install plyer
\`\`\`

If desktop notification support is unavailable, the application displays a console reminder. This is not an operating-system background service: close the program and reminder checks stop.

### Optional live LLM answers
The application uses an OpenAI-compatible chat-completions endpoint through Python's standard library. Set the API key in your terminal before starting the program.

**Windows PowerShell**
\`\`\`powershell
$env:OPENAI_API_KEY="your_api_key"
$env:OPENAI_MODEL="gpt-4o-mini"
python productivity_assistant.py
\`\`\`

**macOS/Linux**
\`\`\`bash
export OPENAI_API_KEY="your_api_key"
export OPENAI_MODEL="gpt-4o-mini"
python productivity_assistant.py
\`\`\`

You may set \`OPENAI_BASE_URL\` for a compatible provider. Never put API keys in source code or commit them to GitHub. Without a key, task management, scheduling, reminders and wellness features continue to work offline.

## Expected output — Personal Productivity Assistant Features

### 1. Daily Task Manager
- Accepts task descriptions through natural-language commands.
- Organises tasks by priority and deadline.
- Displays pending/completed tasks and a daily summary.
- Checks due tasks and raises reminders while the app is running.

### 2. Smart Scheduler
- Schedules events with a date, time and duration.
- Warns about overlapping appointments.
- Finds free slots between 9 AM and 6 PM for a selected date.

### 3. Wellness Tips Generator
- Suggests hydration, movement, sleep, breathing and screen-break habits.
- Uses saved preferences to select suggestions.
- Adapts when the user updates preferences.

### 4. General Query Assistant
- Provides an offline explanation of supported commands.
- Uses a configured LLM API for open-ended answers.
- Uses the saved response style when calling the LLM.

## Sample interaction

\`\`\`text
PERSONAL PRODUCTIVITY ASSISTANT

Choose an option: 1
You: Remind me to call mom tomorrow at 6 PM
Task saved: call mom
Reminder set for 05 Dec 2026, 06:00 PM.

You: Schedule project meeting tomorrow at 3 PM for 60 minutes
Event saved: project meeting at 05 Dec 2026, 03:00 PM

Choose an option: 7
Date: 2026-12-05
Minimum free time: 60
FREE SLOTS ON 05 Dec 2026 (09:00–18:00)
- 09:00 AM to 03:00 PM (360 min)
- 04:00 PM to 06:00 PM (120 min)
\`\`\`

*This is illustrative output. Actual dates depend on the system date and existing saved events.*

## Testing

Run the automated test suite:

\`\`\`bash
python -m unittest -v
\`\`\`

Tests cover date parsing, natural-language time extraction, event overlap, free-slot calculation, task persistence and preference updates.

## Result
A personal productivity assistant prototype was implemented with natural-language command handling, task management, due reminders, schedule-conflict detection, free-slot suggestions, wellness recommendations, preference memory and optional LLM integration.

## Limitations
- Natural-language date extraction supports common English phrases; ambiguous requests require a clearer date/time.
- Reminder checks run only while the application is open. Desktop alerts require the optional \`plyer\` package and platform support.
- LLM answers require the user's own API key and may incur provider charges.
- Data is stored locally as JSON and is not encrypted or cloud-synchronised.
