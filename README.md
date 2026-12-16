# Setup 
Create Python Environment 
```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

.env file
1. Create a .env file
2. Set `GROQ_API_KEY=...` by getting a API key from https://console.groq.com/keys free of charge.

Google Calendar API Setup
1. Go to Google Cloud > APIs and Services > Google Calendar API Enable
2. Create Oauth credentials (be sure to add `.../auth/calendar` and `.../auth/calendar.events` scopes)
3. In the "OAuth Client ID" section choose "Desktop App".
4. Download the JSON file provided, and rename it as credentials.json.
 

# Data Collection 

The data used in this project is from the American Time Use Survey. To get the data, you will have to go to: https://www.bls.gov/tus/database.htm

To get the data files: 
1. Select One Screen.
2. Select Both genders, 18 years and over, all persons, all activities, all days, and average hours per day for participants in an activity.
3. Select Get Data.
4. Go to "More Formatting Options", "Mulit-series table" view, and click on "Retrieve Data"
5. Download the xlsx file provided. This is the `data_preprocessing/AverageActivityTimes.xlsx` file
6. Go to https://download.bls.gov/pub/time.series/tu/ and install `tu.series` file

Test Data
* The test data is a custom suite of manually created files in the `tests` folder. These are the files ending in .txt

# Data Preprocessing
1. Run `python3 data_preprocessing.py` in the data preprocessing folder to get `data_preprocessing/atus_activity_reference.txt`
2. Run `python3 text_to_audio_test.py` in the data preprocessing folder to get the .mp3 files in the `tests` folder.



# Tutorial  
1. Start the application by going into the src folder and running `python3 gradioUI.py`
2. This should start the application, and a link should be provided in the terminal (should be `http://127.0.0.1:7860`)
3. On the UI, click the record button to speak and describe a list of tasks to do and their duration/deadlines. (If you need an example, use `tests/test1.txt`)
4. Click `Stop` when you are done, and click on transcribe audio. The transcribed text and initial proposal should be populated.
5. In the feedback textbox, enter something like "Change the duration of the first task to an hour".
6. Click Submit Plan, and a success message should show up, and the events will be scheduled on the Google Calendar.
(See the Demo recording for example run-through and outputs)

# Evaluation 
The accuracy evaluations were done manually by looking at the Google Calendar events that are scheduled. Here is an example output:


To run the latency evaluation, run `python3 gradioUI.py` in one terminal to start the application, then run `python3  evaluation.py` in the `experiments` folder. 
(Remember to activate the environment in both terminals)
