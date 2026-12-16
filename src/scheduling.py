import json
import os.path
from datetime import datetime, timezone
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from generate_response import GROQ_API_KEY, LLM_MODEL, _client
from generate_response import generate_response, update_with_feedback

SCOPES = ["https://www.googleapis.com/auth/calendar"]

token_json_path = "../src/token.json"
credentials_json_path = "../src/credentials.json"

def get_calendar_service():
	"""Log in with credentials to Calendar"""
	credentials = None

	# Load previously saved OAuth token, do not need to sign in again
	if os.path.exists(token_json_path):
		credentials = Credentials.from_authorized_user_file(
			token_json_path, SCOPES
		)

	# Authenticate if no previous logins
	if not credentials or not credentials.valid:

		if credentials and credentials.expired and credentials.refresh_token:
			# refresh so you don't have to sign in again
			credentials.refresh(Request())
		else:
			# open browser to log in
			flow = InstalledAppFlow.from_client_secrets_file(
				credentials_json_path, SCOPES
			)
			credentials = flow.run_local_server(port=0)

		# Save token for future use
		with open(token_json_path, "w") as token:
			token.write(credentials.to_json())

	return build("calendar", "v3", credentials=credentials)

service = get_calendar_service()

def add_event(title, description, start, end):
	"""Adds one event to calendar, returns JSON with info about the event"""

	event = {
		"summary": title,
		"description": description,
		"start": {
			"dateTime": start,
			"timeZone": "America/New_York"
		},
		"end": {
			"dateTime": end,
			"timeZone": "America/New_York"
		}
	}

	# assuming inserting in primary calendar
	result = service.events().insert(
		calendarId="primary",
		body=event
	).execute()

	print("Event created:", result.get("htmlLink"))
	return result


def update_calendar(events):
	"""Given list of events, add all events"""
	events = events["tasks"]

	for event in events:
		created_events.append(add_event(event["summary"], event["description"], event["start"], event["end"]))


def get_existing_events():
	"""
	Get a list of future events 
	Will be passed to the LLM so new events do not overlap with old ones
	Returns a dictionary of events and their start/end times
	"""
	service = get_calendar_service()


	events_result = service.events().list(
		calendarId="primary",
		timeMin=datetime.now(timezone.utc).isoformat(), # want future events
		singleEvents=True,
		orderBy="startTime",
		maxResults=2500
	).execute()

	events = events_result.get("items", [])

	# extract existing events
	existing_events = []
	for event in events:
		start = event["start"].get("dateTime", event["start"].get("date"))
		end = event["end"].get("dateTime", event["end"].get("date"))

		existing_events.append({
			"title": event.get("summary", "Busy"), # default value of Busy if no title
			"start": start,
			"end": end
		})

	return existing_events




prompts = {"direct": 
	"""
	You are an intelligent task scheduling assistant.

	Your job is to schedule tasks based on:
	- The current time
	- Task duration
	- Task deadlines
	- Existing calendar events
	- Available working hours (9AM to 5PM on weekdays, and only schedule on weekends and holidays if strictly necessary)

	RULES:
	- Schedule every task if possible.
	- Never overlap existing calendar events.
	- Never overlap scheduled tasks.
	- Every task must finish before its deadline and follow the given constraints.
	- Prefer scheduling tasks earlier rather than waiting until their deadlines.
	- Do not change task durations.
	- Do not invent tasks.
	- Return unscheduled tasks separately.
	- Tasks must be scheduled after the current time

	Return:
	- summary: Short event title
	- description: Task description
	- start: ISO 8601 datetime with UTC offset
	- end: ISO 8601 datetime with UTC offset

	Return valid JSON in this format:

	{
		"tasks": [
			{
				"summary": "Studying for exam",
				"description": "Prepare for computer science algorithms exam",
				"start": "2026-12-09T09:00:00-05:00",
				"end": "2026-12-09T12:00:00-05:00"
			}
		],
	}

	IF it is not possible to schedule all the tasks without overlaps, return this message in valid JSON:
	{"error": "Not able to schedule all tasks"}

	"""}

prompts["few-shot"] = f"""
	{prompts['direct']}
	Example 1: 
	
	Input: 
	I need to study for 2 hours on Monday and complete an assignment due on Friday that will take 2 hours. 
	Assume the time is 2026-12-06T09:00:00-05:00 and there are no other events scheduled. 
	
	Output: 
		{{
			"tasks": [
				{{
					"summary": "Studying",
					"description": "Prepare for exam",
					"start": "2026-12-07T09:00:00-05:00",
					"end": "2026-12-07T11:00:00-05:00"
				}},
				{{
					"summary": "Assignment",
					"description": "Finishing assignment",
					"start": "2026-12-07T11:00:00-05:00",
					"end": "2026-12-07T13:00:00-05:00"
				}}
			],
		}}

	Example 2: 

	Input: 
	I need to study for 2 hours on Monday starting at 11AM. 
	Assume the time is 2026-12-06T09:00:00-05:00 and there is an event scheduled on Monday from 11AM t0 11:30AM. 
	
	Output: {{"error": "Not able to schedule all tasks"}}
	"""

prompts["chain_of_thought"] =f"""
	{prompts['few-shot']}

	Analyze the user's tasks step by step.

	For each task:
	1. Explain how you determined its estimated duration.
	2. Explain why you selected a particular time slot.
	3. Consider deadlines and existing calendar events.

	Based on your reasoning, generate a final schedule in the specified JSON format.
	"""



def generate_events(final_time_estimates, prompting_method = "chain_of_thought"):
	"""
	Input is JSON with tasks, time estimates, and deadlines (or date constraints).
	Outputs JSON containing list of events that can be used with the Google Calendar API.
	"""

	final_time_estimates = json.loads(final_time_estimates)
	existing_events = get_existing_events()

	system_prompt = prompts[prompting_method]

	user_prompt = f"""
		Create an event for each task considering task duration, deadlines and constraints, and existing calendar events\n\n
		--- Current Date ---
		{datetime.now()}
		--- Existing Events ---
		{existing_events}
		--- Final task data ---
		{json.dumps(final_time_estimates)}
	"""
	completion = _client.chat.completions.create(
		model=LLM_MODEL,
		messages=[
			{"role": "system", "content": system_prompt},
			{"role": "user", "content": user_prompt}
		],
		temperature=0.2,
		max_completion_tokens = 2048,
		response_format={"type": "json_object"}
	)

	return json.loads(completion.choices[0].message.content)



