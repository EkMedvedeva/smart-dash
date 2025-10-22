import json
import anthropic
from anthropic import APIError, APIConnectionError, APITimeoutError, RateLimitError, InternalServerError
from database_tools import DATABASE_TOOL
from code_executor import execute_database_query
from ai_assistant_prompts import CHATBOT_ASSISTANT_SYSTEM_PROMPT, INSIGHT_ASSISTANT_SYSTEM_PROMPT

def handle_anthropic_errors(func):
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except InternalServerError as e:
            print(f"Anthropic API Overloaded: {e}")
            return "The AI service is currently overloaded. Please try again in a few moments."
        except RateLimitError as e:
            print(f"Rate Limit Exceeded: {e}")
            return "Rate limit exceeded. Please wait a moment before trying again."
        except APITimeoutError as e:
            print(f"API Timeout: {e}")
            return "The request timed out. Please try again."
        except APIConnectionError as e:
            print(f"Connection Error: {e}")
            return "Unable to connect to AI service. Please check your internet connection."
        except APIError as e:
            print(f"API Error: {e}")
            if "overloaded" in str(e).lower():
                return "The AI service is currently overloaded. Please try again in a few moments."
            return "AI service error. Please try again later."
        except Exception as e:
            print(f"Unexpected Error: {e}")
            import traceback
            traceback.print_exc()
            return f"An unexpected error occurred: {str(e)}"
    return wrapper

CLAUDE_API_KEY = '🔑'
CLAUDE_MODEL = "claude-sonnet-4-5-20250929"

if not CLAUDE_API_KEY:
    print("⚠️ Warning: CLAUDE_API_KEY not set. AI insights will not work.")

# Format chart data into human-readable text for AI analysis
def format_chart_data(chart_data, chart_type="chart"):
    
    # Special case: line chart with actual + forecast data
    if chart_type == "line_chart" and isinstance(chart_data, dict) and "actual" in chart_data and "forecast" in chart_data:
        actual = chart_data["actual"]
        forecast = chart_data["forecast"]
        actual_pairs = []
        for label, value in zip(actual.get("labels", []), actual.get("values", [])):
            if value is not None:
                actual_pairs.append(f"- {label}: {value:,.0f}")
        forecast_pairs = []
        for label, value in zip(forecast.get("labels", []), forecast.get("values", [])):
            if value is not None:
                forecast_pairs.append(f"- {label}: {value:,.0f}")
        return f"""Sales Data (Actual):
{chr(10).join(actual_pairs) if actual_pairs else "No actual values"}
Sales Forecast (Prophet):
{chr(10).join(forecast_pairs) if forecast_pairs else "No forecast values"}"""

    # Standard case: any chart with labels + values
    if isinstance(chart_data, dict):
        labels = chart_data.get("labels", [])
        values = chart_data.get("values", []) 
        if labels and values:
            pairs = []
            for label, value in zip(labels, values):
                if value is not None:
                    pairs.append(f"- {label}: {value}")
            if pairs:
                return "\n".join(pairs)
            
    return json.dumps(chart_data, indent=2)

# Execute database query and return results
def execute_query(python_code, query_description):
    try:
        print(f"[Executing: {query_description}]")
        print(f"[Code preview: {python_code}]")
        result = execute_database_query(python_code)
        print(f"[Result: {result}]")
        return result
    except Exception as e:
        error_msg = f"Error executing query: {str(e)}"
        print(f"[ERROR: {error_msg}]")
        return error_msg

# 1: AI Chatbot
# Process user questions about the database using Claude AI
# Claude can write and execute Python queries to answer questions
@handle_anthropic_errors
def chat_with_database(user_message, conversation_history=None):
    if conversation_history is None:
        conversation_history = []
    
    if not CLAUDE_API_KEY:
        return "AI chat unavailable: API key not set.", conversation_history
    
    client = anthropic.Anthropic(api_key=CLAUDE_API_KEY)
    messages = conversation_history + [{"role": "user", "content": user_message}]  
    response = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=2000,
        system=CHATBOT_ASSISTANT_SYSTEM_PROMPT,
        tools=[DATABASE_TOOL],
        messages=messages
    )          
    if response.stop_reason == "tool_use":
        tool_use_block = next((block for block in response.content if block.type == "tool_use"), None)
        if tool_use_block:
            python_code = tool_use_block.input.get("python_code", "")
            query_description = tool_use_block.input.get("query_description", "Unknown query")
            print(f"\n[Claude is executing: {query_description}]")
            query_result = execute_query(python_code, query_description)
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": [{
                "type": "tool_result",
                "tool_use_id": tool_use_block.id,
                "content": query_result
            }]}) 
            response = client.messages.create(
                model=CLAUDE_MODEL,
                max_tokens=1000,
                tools=[DATABASE_TOOL],
                messages=messages
            )
    response_text = next((block.text for block in response.content if hasattr(block, 'text')), "No response generated")
    messages.append({"role": "assistant", "content": response.content})
    return response_text, messages

# 2: AI Insight Generator
# Generate automated business insights for dashboard charts
@handle_anthropic_errors
def generate_ai_insight(chart_data, chart_type="chart"):
    if not CLAUDE_API_KEY:
        return "AI insights unavailable: API key not set."
    
    if not chart_data or (isinstance(chart_data, dict) and not any(chart_data.values())):
        return "No data available for analysis."
    
    formatted_data = format_chart_data(chart_data, chart_type)
    if not formatted_data or formatted_data == "No valid data points available":
        return "Insufficient data available for meaningful analysis."       

    client = anthropic.Anthropic(api_key=CLAUDE_API_KEY)
    user_prompt = f"Analyze this {chart_type.replace('_', ' ')} currently displayed on the dashboard:\n\n{formatted_data}"
    messages = [{"role": "user", "content": user_prompt}]
    response = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=1000,
        system=INSIGHT_ASSISTANT_SYSTEM_PROMPT,
        tools=[DATABASE_TOOL],
        messages=[
            {"role": "user", "content": user_prompt}
        ]
    )      
    iteration = 0      
    while response.stop_reason == "tool_use" and iteration < 3:
        iteration += 1
        
        tool_use_blocks = [block for block in response.content if block.type == "tool_use"]            
        if not tool_use_blocks:
            break

        messages.append({"role": "assistant", "content": response.content})
        tool_results = []

        for block in tool_use_blocks:
            python_code = block.input.get("python_code", "")
            query_description = block.input.get("query_description", "Unknown query")
            print(f"[AI is querying database ({iteration}): {query_description}]")
            query_result = execute_query(python_code, query_description)
            tool_results.append({"type": "tool_result", "tool_use_id": block.id, "content": query_result})

        messages.append({"role": "user", "content": tool_results})
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=800,
            system=INSIGHT_ASSISTANT_SYSTEM_PROMPT,
            tools=[DATABASE_TOOL],
            messages=messages
        )
    text_blocks = [block.text for block in response.content if hasattr(block, "text") and block.text.strip()]
    return " ".join(text_blocks).strip() if text_blocks else "Unable to generate insight. Please try again."


