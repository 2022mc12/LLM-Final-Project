from gtts import gTTS
import os


data_folder = "../tests"
for filename in os.listdir(data_folder):
	if filename.endswith(".txt"):
		with open(os.path.join(data_folder, filename), "r", encoding = "utf-8") as file:
			text = file.read()

	tts = gTTS(text = text, lang = "en")

	output_filename = filename.replace(".txt", "") + ".mp3"

	tts.save(os.path.join(data_folder, output_filename))