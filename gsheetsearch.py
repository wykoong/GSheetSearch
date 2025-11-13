import requests
import json
import os
from dotenv import load_dotenv # New import

# Ensure you have the google-genai library installed: pip install google-genai
from google import genai
from google.genai import types

# Load environment variables from .env file
load_dotenv() # New line

# --- Configuration (REPLACE THESE VALUES) ---

# 1. Your Gemini API Key
# It is highly recommended to set this as an environment variable (GEMINI_API_KEY)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY environment variable not set. Please set it in your .env file or as an environment variable.")

# 2. Details from your API Executable deployment
SCRIPT_ID = os.getenv("SCRIPT_ID")
if not SCRIPT_ID:
    raise ValueError("SCRIPT_ID environment variable not set. Please set it in your .env file or as an environment variable.")

SPREADSHEET_ID = os.getenv("SPREADSHEET_ID")
if not SPREADSHEET_ID:
    raise ValueError("SPREADSHEET_ID environment variable not set. Please set it in your .env file or as an environment variable.")

# 3. The OAuth 2.0 Access Token obtained via Postman/your OAuth flow
# This token is required to call the Google Apps Script Execution API
ACCESS_TOKEN = os.getenv("ACCESS_TOKEN")
if not ACCESS_TOKEN:
    raise ValueError("ACCESS_TOKEN environment variable not set. Please set it in your .env file or as an environment variable.")

# --- Tool Definition (Schema for the LLM) ---

# This schema tells Gemini what external function is available, what it does, 
# and what arguments it accepts.
execute_keyword_search_tool = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name='execute_keyword_search',
            description='Searches all given columns in a Google Sheet for a keyword and returns all matching sentences, sorted by occurrence count.',
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    'keyword': types.Schema(
                        type=types.Type.STRING,
                        description='The keyword or phrase to search for within the sentences (e.g., "urgent delivery").'
                    ),
                    'range': types.Schema(
                        type=types.Type.STRING,
                        description='The A1 notation range of the column to search (e.g., "Sheet1!A2:A100").'
                    )
                },
                required=['keyword', 'range']
            )
        )
    ]
)

# --- Python Function to Call the Deployed Apps Script API ---

def execute_keyword_search(keyword: str, range: str) -> dict:
    """
    Executes the deployed Google Apps Script function via the Execution API.
    
    Args:
        keyword: The keyword to search for.
        range: The A1 range of the data column.
        
    Returns:
        A dictionary containing the API response (results or error).
    """
    # The check for ACCESS_TOKEN validity is now handled by the initial environment variable check.
    # However, if the token itself is invalid (e.g., expired), the API call will fail.
    url = f"https://script.googleapis.com/v1/scripts/{SCRIPT_ID}:run"
    
    print(url)
    
    # Payload matches the structure defined in your execution_guide.md
    payload = {
        "function": "executeKeywordSearch",
        "parameters": [
            {
                "spreadsheetId": SPREADSHEET_ID,
                "range": range,
                "keyword": keyword
            }
        ],
        "devMode": False
    }
    
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    
    print(f"\n[Agent Action] Calling Google Sheets API with Keyword: '{keyword}' and Range: '{range}'")
    
    try:
        response = requests.post(url, headers=headers, json=payload)
        response.raise_for_status() # Raises an HTTPError for bad responses (4xx or 5xx)
        
        api_result = response.json()
        # print(f"\n====================================api_result")
        # print(api_result)

        # Extract the nested result from the API response
        if 'response' in api_result and 'result' in api_result['response']:
            raw_results = api_result['response']['result']
            
            # print(f"\n====================================raw_results")
            # print(raw_results)

            # <--- HIGHLIGHT: START OF FIX FOR INCOMPLETE SUMMARIES (Updated Logic)
            
            # FIX 1 (NEW): Handle the structure provided by the user: {'success': true, 'results': [...]}
            if isinstance(raw_results, dict) and 'results' in raw_results and isinstance(raw_results['results'], list):
                print("[Agent Pre-processing] Extracted clean list from 'results' key.")
                return raw_results['results'] # Return the clean list of strings
                
            # FIX 2 (Original Check 1): Handle the case where the script returns a list of objects 
            # (e.g., [{'sentence': '...', 'count': 3}, ...]) - for robustness.
            if isinstance(raw_results, list):
                if raw_results and isinstance(raw_results[0], dict) and 'sentence' in raw_results[0]:
                    print("[Agent Pre-processing] Flattening list of result objects to list of sentences.")
                    return [item['sentence'] for item in raw_results]
                
                # FIX 3 (Original Check 2): If it's already a list of strings, return it directly.
                if all(isinstance(item, str) for item in raw_results):
                    return raw_results

            # <--- HIGHLIGHT: END OF FIX

            # Otherwise, return the raw result structure if the expected format wasn't found
            return raw_results
        
        # Handle API execution errors returned by the script service
        if 'error' in api_result:
            return api_result['error']
        
        return api_result
        
    except requests.exceptions.HTTPError as e:
        print(f"[API Error] HTTP error: {e}")
        return {"error": f"HTTP Error during API call: {e}"}
    except Exception as e:
        print(f"[API Error] General error: {e}")
        return {"error": f"General error during API call: {e}"}

# --- Core Agent Logic ---

def run_gemini_agent(user_prompt: str):
    """Initializes the client and runs the agent loop."""
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
    except Exception as e:
        print(f"Failed to initialize Gemini Client: {e}")
        return

    # 1. Initial LLM Call with Tool Definition
    print(f"-> User: {user_prompt}")
    
    try: # <--- HIGHLIGHT: Added try block for initial API call
        initial_response = client.models.generate_content(
            model='gemini-2.5-pro', # Use a capable model for complex reasoning/tools
            contents=user_prompt,
            config=types.GenerateContentConfig(
                tools=[execute_keyword_search_tool]
            )
        )
    except Exception as e:
        print(f"\n[Gemini Error] Initial API call failed: {e}")
        return

    # <--- HIGHLIGHT: Added check for content blocking/rejection
    if not initial_response.candidates:
        print("\n[Gemini Error] Initial prompt was rejected or blocked by safety filters.")
        if initial_response.prompt_feedback:
             print(f"Feedback: {initial_response.prompt_feedback}")
        return
        
    # 2. Check for Tool Call
    if not initial_response.function_calls:
        print("\n[Agent Decision] No tool required. Direct response:")
        print(initial_response.text)
        return

    # 3. Execute Tool Call(s)
    tool_results = []
    try:
        for function_call in initial_response.function_calls:
            function_name = function_call.name
            args = dict(function_call.args)
            
            if function_name == 'execute_keyword_search':
                # Execute the local Python function which calls the external Google API
                result = execute_keyword_search(**args)
                
                if isinstance(result, str):
                    try:
                        parsed_result = json.loads(result)
                        tool_results.append(
                            types.Part.from_function_response(
                                name=function_name,
                                response=parsed_result
                            )
                        )
                    except json.JSONDecodeError:
                        tool_results.append(
                            types.Part.from_function_response(
                                name=function_name,
                                response={"result": result}
                            )
                        )
                elif isinstance(result, list):
                    tool_results.append(
                        types.Part.from_function_response(
                            name=function_name,
                            response={"results": result} # Wrap list in a dictionary
                        )
                    )
                else:
                    tool_results.append(
                        types.Part.from_function_response(
                            name=function_name,
                            response=result
                        )
                    )
            else:
                print(f"Error: Unknown function call requested: {function_name}")
                return
    except Exception as e:
        print(f"\n[Function Error] Execute response tool call failed: {e}")
        return


    # 4. Second LLM Call with Tool Results
    print("\n[Agent Status] Sending tool results back to Gemini...")
    
    # Construct the conversation history to include the user prompt, LLM's decision, and tool result
    contents_with_tool_results = [
        types.Content(role='user', parts=[types.Part(text=user_prompt)]), # <--- HIGHLIGHT: Fixed TypeError by using explicit constructor
        initial_response.candidates[0].content,
        types.Content(role='tool', parts=tool_results)
    ]


    try: # <--- HIGHLIGHT: Added try block for final API call
        final_response = client.models.generate_content(
            model='gemini-2.5-pro',
            contents=contents_with_tool_results,
            config=types.GenerateContentConfig(
                tools=[execute_keyword_search_tool]
            )
        )
    except Exception as e:
        print(f"\n[Gemini Error] Final API call failed: {e}")
        return

    # <--- HIGHLIGHT: Added check for final content blocking/rejection
    if not final_response.candidates:
        print("\n[Gemini Error] Final generation was rejected or blocked by safety filters.")
        if final_response.prompt_feedback:
             print(f"Feedback: {final_response.prompt_feedback}")
        return

    # 5. Final Answer
    print("\n[Final Agent Answer]")
    print(final_response.text)




if __name__ == "__main__":
    prompt = (
        "I need a list of all sentences from my Google Sheet that contain the phrase 'agentic'. "
        "The data is located in the range sheet1!A2:E6. Please summarize the findings."
    )
    
    run_gemini_agent(prompt)


