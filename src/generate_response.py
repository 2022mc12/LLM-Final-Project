import os
from groq import Groq
from dotenv import load_dotenv
import json
load_dotenv()

from generate_embeddings import retrieve

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
LLM_MODEL = "openai/gpt-oss-20b"


_client = Groq(api_key=GROQ_API_KEY)



def analyze_tasks(query):
    """
    Given the prompt, the LLM will determine the tasks that still need time estimates. 
    Then it will run retrieval for all tasks that need the time estimates, and return a string with all the context.
    """

    system_prompt = """
    You are an AI task analysis assistant for a scheduling system.
    Determine which tasks need time duration retrieval.

    Rules:
    - Tasks with a user-provided duration do not need retrieval.
    - Tasks with missing or null durations need retrieval.
    - Never invent durations. If there is no exact match, suggest a time estimate based on similar tasks.
    - Generate a descriptive semantic retrieval query for each task missing a duration.
    - Return valid JSON only.

    Output Format: 
    {
        "tasks_requiring_retrieval": [
            {
              "original_task": "Do laundry",
              "retrieval_query": "On average, how many hours does a person take to do their laundry?"
            }
    }
    """


    completion = _client.chat.completions.create(
          model=LLM_MODEL,
          messages=[
              {"role": "system", "content": system_prompt},
              {"role": "user", "content": query},
          ],
          temperature=0.2,
          max_completion_tokens = 2048,
          response_format={"type": "json_object"}
      )

    required_retrievals = json.loads(completion.choices[0].message.content)

    list_of_retrievals = required_retrievals["tasks_requiring_retrieval"]
    retrieval_results = {}

    for task in list_of_retrievals:
        task_retrieval_query = task["retrieval_query"]
        context_chunks = retrieve(task_retrieval_query)['documents'][0]

        context_str = "\n".join(
            f"Result {i+1}: {context_chunks[i]}" for i in range(len(context_chunks))
        )

        retrieval_results[task["original_task"]] = context_str

    return retrieval_results
    



def generate_response(query):
    """
    Run the given query to get the retrieved context (time estimates)
    Using the context (tasks, deadlines, time estimates), run it through an LLM to determine final plan.
    Returns JSON
    """

    retrieval_results = analyze_tasks(query)

    if not retrieval_results:
        context = ""
    else:
        # combine relevant chunks to form context for prompt
        context = "\n\n".join(
            f"Task: {task} Context: {retrieval_results[task]}" for task in retrieval_results
        )

    system_prompt = """
        You are an AI task duration estimation assistant.

        Your job is to estimate how long each task will take based on:
        1. The original time estimation provided by the user.
        2. Relevant historical averaged retrieved from a vector database (labeled context).
        3. The duration and complexity of those historical tasks.

        INSTRUCTIONS:

        1. If the user provides a time estimate, use that estimate as the final estimate and do not generate further estimates.
        2. If the user does not provide an estimate, estimate a realistic duration in hours for each task using the retrieved historical examples as supporting evidence.
        3. Consider differences in scope, complexity, and requirements between the current task and historical examples.
        4. Historical estimates are provided in order. Result 1 should hold more influence on the final result than result 2, and result 2 than result 3. 
        5. Do not invent information about the tasks.
        6. Round the time estimates to one decimal point.
        7. State the deadline or date constraints that the user provided for each task. If no deadline or constraint is provided, write no constraints.

        OUTPUT REQUIREMENTS:

        Return valid JSON only.

        Use exactly this structure:

        {
          "estimates": [
            {
              "task": "finishing assignment",
              "estimated_hours": 4.0,
              "deadline": "due on Friday",
              "reasoning": "This time estimate and deadline was provided by the user."
            },
            {
              "task": "doing laundry",
              "estimated_hours": 1.0,
              "deadline": "do on Monday",
              "reasoning": "The retrieved examples involved similar work and scope. The constraint was provided by the user."
            }
          ]
        }

        IMPORTANT:
        - Include every task provided for estimation.
        - estimated_hours must be a positive number.
        - Do not include Markdown formatting.
        - Do not include any text outside the JSON.
    """

    user_prompt = f"""
        Provide task duration estimations using the below context and user query
        --- SOURCE EXCERPTS ---
        {context}
        --- END SOURCE EXCERPTS ---
        User Query: {query}
    """

    completion = _client.chat.completions.create(
          model=LLM_MODEL,
          messages=[
              {"role": "system", "content": system_prompt},
              {"role": "user", "content": user_prompt},
          ],
          temperature=0.2,  # low: want faithful, not creative, answers
          max_completion_tokens = 2048,
          response_format={"type": "json_object"}
      )

    return completion.choices[0].message.content



def update_with_feedback(initial_estimates, feedback = None):
    """
    Update initial time estimates with user feedback
    Input and output JSON
    """
    print("Is there anything you'd like to change?")

    if not feedback:
        feedback = "No edits needed. Return the initial estimate"

    system_prompt = """
    You are an AI task duration estimation assistant.

    You have generated initial duration estimates for a user's tasks.
    The user has now provided general feedback.

    Your job is to interpret the feedback and update the estimates
    where appropriate.

    RULES:
    - Update any estimates affected by the feedback.
    - Keep estimates unchanged if the feedback does not affect them.
    - Respect explicit duration corrections from the user.
    - Do not invent new tasks.
    - Return an estimate for every task and include a short explanation for each estimate.
    - ONLY change the time estimates and nothing else.


    Return valid JSON only in this format:

    {
      "estimates": [
        {
          "task": "finishing assignment",
          "estimated_hours": 4.0,
          "deadline": "due on Friday",
          "reasoning": "This time estimate and deadline was provided by the user."
        },
        {
          "task": "doing laundry",
          "estimated_hours": 1.0,
          "deadline": "do on Monday",
          "reasoning": "The retrieved examples involved similar work and scope. The constraint was provided by the user."
        }
      ]
    }
    """


    user_prompt = f"""
        Update the time estimates given the user feedback
        {feedback}
        --- Initial time estimates ---
        {json.dumps(initial_estimates)}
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

    return completion.choices[0].message.content





if __name__ == "__main__":

    query = "I need to go grocery shopping and finish my assignment. My assignment will take me about 4 hours and it is due on Friday. I want to do grocery shopping on Saturday."
    print(f"\nQuery: {query}\n")
    print("=" * 50)

    print(analyze_tasks(query))
    print("=" * 50)

    estimates = generate_response(query)
    print(estimates)
    print("=" * 50)

    print(update_with_feedback(estimates))

