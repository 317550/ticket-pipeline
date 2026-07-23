"""
Contains the individual node functions for the ticket processing graph.

Each node represents a distinct processing step:
1. search_node: Retrieves relevant information via an external API.
2. extract_node: Uses an LLM to extract structured ticket data.
3. report_node: Assembles the final markdown report from all collected data.

All nodes follow a standard signature: they accept the current State and return
a dictionary of updates to merge into the state.
"""

import json
import os
from typing import Dict, Any, List, Optional

from tavily import TavilyClient
from dotenv import load_dotenv
from .state import State

# Load environment variables for API keys
load_dotenv()

# Initialize the Tavily client for external search
tavily_client = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

# Import the extraction function and its models from the structured_output module
# Note: Ensure structured_output.py is in your PYTHONPATH or adjust the import
from structured_output import extract_ticket_from_text, TicketExtraction


def search_node(state: State) -> Dict[str, Any]:
    """
    Executes a search using the Tavily API based on the user's input.

    This node is the first step in the pipeline. It takes the user's original
    question, performs a web search, and returns the results.

    Args:
        state: The current pipeline state, which must contain 'user_input'.

    Returns:
        A dictionary containing the search results under the 'search_results' key.

    Raises:
        RuntimeError: If the Tavily API call fails.
    """
    query: str = state.get("user_input", "")
    if not query:
        return {"search_results": []}

    try:
        # Perform the search using the Tavily client
        response = tavily_client.search(query=query, search_depth="basic", max_results=3)
        # Extract text content from the search results
        results: List[str] = [result["content"] for result in response.get("results", [])]
        return {"search_results": results}
    except Exception as e:
        # In a production system, this would be logged. For now, we return an empty list.
        print(f"Search API error: {e}")
        return {"search_results": []}


def extract_node(state: State) -> Dict[str, Any]:
    """
    Extracts structured ticket data from the user's input using a configured LLM.

    This node utilizes the `extract_ticket_from_text` function, which handles
    communication with the LLM and performs validation using Pydantic models.

    Args:
        state: The current pipeline state, which must contain 'user_input'.

    Returns:
        A dictionary containing the extracted ticket fields if successful,
        otherwise returns placeholder values to indicate failure.

    Raises:
        RuntimeError: If the extraction process encounters an unrecoverable error.
    """
    user_input: str = state.get("user_input", "")
    if not user_input:
        return {
            "order_id": None,
            "issue_type": None,
            "sentiment": None,
            "summary": None,
        }

    # Implement a simple retry mechanism for robustness
    for attempt in range(2):  # Try up to 2 times
        try:
            ticket: TicketExtraction = extract_ticket_from_text(user_input)
            # Return the extracted fields to update the state
            return {
                "order_id": ticket.order_id,
                "issue_type": ticket.issue_type,
                "sentiment": ticket.sentiment.value,  # Extract the string value from enum
                "summary": ticket.summary,
            }
        except Exception as e:
            print(f"Extraction attempt {attempt + 1} failed: {e}")
            # If it's the last attempt, return an empty/error state
            if attempt == 1:
                return {
                    "order_id": None,
                    "issue_type": None,
                    "sentiment": None,
                    "summary": f"Error extracting data: {e}",
                }
            # Otherwise, continue to the next retry attempt
            continue
    # Fallback return (should not be reached)
    return {"summary": "Extraction failed after retries."}


def report_node(state: State) -> Dict[str, Any]:
    """
    Generates a final markdown report summarizing the ticket processing result.

    This node is the final step in the pipeline. It compiles the search results
    and the structured ticket data into a human-readable report format.

    Args:
        state: The current pipeline state containing all processed information.

    Returns:
        A dictionary containing the generated report under the 'report' key.
    """
    # Safely access state fields, using defaults for safety
    order_id: str = state.get("order_id", "N/A")
    issue_type: str = state.get("issue_type", "N/A")
    sentiment: str = state.get("sentiment", "N/A")
    summary: str = state.get("summary", "N/A")
    search_results: List[str] = state.get("search_results", [])

    # Format the search results into a bullet list
    search_summary: str = ""
    if search_results:
        search_summary = "\n".join(f"- {res[:100]}..." for res in search_results)
    else:
        search_summary = "No search results available."

    # Construct the final report as a Markdown string
    report: str = f"""
# Customer Ticket Processing Report

## Summary
- **Order ID:** {order_id}
- **Issue Type:** {issue_type}
- **User Sentiment:** {sentiment}
- **Summary:** {summary}

## Supporting Information
### Search Results
{search_summary}

---
*Report generated by the Ticket Processing Pipeline.*
"""
    return {"report": report}