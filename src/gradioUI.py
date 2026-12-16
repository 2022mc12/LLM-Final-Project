import gradio as gr
import os
import time
from collections import defaultdict
from dotenv import load_dotenv
import json 

load_dotenv()

from generate_embeddings import build_index
from generate_response import _client, generate_response, update_with_feedback
from scheduling import generate_events, update_calendar

latency_dict = defaultdict(list)

def transcribe_audio(audio):
	"""This transcribes the audio input and converts it to text"""
	if audio is None:
		raise gr.Error("Please record or upload audio first.")

	with open(audio, "rb") as audio_file:
		result = _client.audio.transcriptions.create(
			file=(os.path.basename(audio), audio_file.read()),
			model="whisper-large-v3",
			temperature=0.0
		)

	query = result.text

	return query


def submit_request(initial_estimates, feedback, prompting_method = "chain_of_thought"):
	"""This takes the inital time estimates, updates it with feedback, and create the events on Google Calendar"""

	final_estimates = measure_time(update_with_feedback,initial_estimates, feedback)
	print(final_estimates)
	print("=" * 50)

	events = measure_time(generate_events,final_estimates, prompting_method)
	if "tasks" not in events: # if error message instead:
		return "Failure! Your request is not able to be scheduled. Try modifying your list of tasks."
	measure_time(update_calendar,events)

	return "Success! Your request has been processed successfully."



def measure_time(function, *args, **kwargs):
	"""
	Measure latency of each step
	latency_dict will contain a list of times for each step
	"""
	start = time.perf_counter()
	result = function(*args, **kwargs)
	end = time.perf_counter()

	latency_dict[function.__name__].append(end-start) 
	save_latency()

	return result


def transcribe_to_inital_proposal_timed(audio):
	"""
	Function to attach to transcribe button 
	Runs the transcription function and records the time it takes
	Then generates the initial proposal and records the time it takes
	"""
	query = measure_time(transcribe_audio, audio)

	initial_estimates = measure_time(generate_response,query)
	print(initial_estimates)
	print("=" * 50)

	return query, initial_estimates


def save_latency():
	"""Saves the latencies so it can be accessed by evaluation file"""
	with open("../experiments/latency_results.json", "w") as file:
		json.dump(dict(latency_dict), file)


with gr.Blocks(title="AutoScheduler Application") as demo:

	gr.Markdown("# AutoScheduler Application")
	gr.Markdown("Record audio, review the proposed time estimates, and submit your feedback.")

	# Audio input
	gr.Markdown("Audio Input")
	audio_input = gr.Audio(
		sources=["microphone", "upload"],
		type="filepath",
		label="Record or Upload Audio"
	)

	transcribe_btn = gr.Button("Transcribe Audio")

	# Transcription output
	gr.Markdown("Transcription Result")
	transcription_output = gr.Textbox(
		label="Transcribed Text",
		placeholder="Your transcription will appear here...",
		interactive = False,
		lines=4
	)

	# Proposed Time Estimates and Plan
	gr.Markdown("Initial Proposal")
	initial_estimates = gr.Textbox(
		label="Initial Proposal",
		placeholder="Proposed time estimates will appear here...",
		interactive = False,
		lines=4
	)

	# User feedback input
	gr.Markdown("Enter any changes you want to make")
	user_feedback = gr.Textbox(
		label="Your Text",
		placeholder="Enter your feedback here...",
		lines=5
	)

	submit_btn = gr.Button("Submit Plan")

	# Success message
	gr.Markdown("Status")
	success_message = gr.Textbox(
		label="Submission Status",
		interactive=False,
		lines=2
	)

	# Button to start audio
	transcribe_btn.click(
		fn=transcribe_to_inital_proposal_timed,
		inputs=audio_input,
		outputs=[transcription_output, initial_estimates],
		api_name = "transcribe"
	)

	prompt_type = gr.State("chain_of_thought") # final application uses chain of thought prompting 

	# button to submit final plan
	submit_btn.click(
		fn=submit_request,
		inputs=[initial_estimates, user_feedback, prompt_type], 
		outputs=success_message,
		api_name = "submit"
	)

if __name__ == "__main__":
	print("Creating embeddings...")
	build_index()
	print("Finished creating embeddings.")
	demo.launch()
