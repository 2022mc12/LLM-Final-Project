import os
import sys
sys.path.append(os.path.abspath("../src"))
from collections import defaultdict
from gradio_client import Client, handle_file
from generate_response import _client, LLM_MODEL
from scheduling import service
import json

num_iterations = 3
gradio_app_client = Client("http://127.0.0.1:7860") # default IP and port for the Gradio app
test_data_folder = "../tests"
latency_test_file = os.path.join(test_data_folder, "test1.mp3") # for latency running it for test1 to get consistent results


# latency evaluation
for _ in range(num_iterations):
	transcription_result, initial_estimates= gradio_app_client.predict(handle_file(latency_test_file), api_name = "/transcribe")
	feedback = "Change the first task to be one hour long instead"
	final_output = gradio_app_client.predict(initial_estimates, feedback, api_name = "/submit") 

with open("latency_results.json", "r") as file:
    latency_dict = json.load(file)


for func in latency_dict:
	print("="*50)
	average_latency = round(sum(latency_dict[func])/len(latency_dict[func]),2)
	print(f"Average latency for {func}: {average_latency} seconds")


