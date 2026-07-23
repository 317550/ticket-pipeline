"""
Defines the state structure used across the ticket processing pipeline.

This module contains the State TypedDict, which acts as the single source of truth
for data flowing between different nodes in the LangGraph workflow. It ensures
type consistency and provides clear expectations for each step of the pipeline.
"""

from typing import Optional, List
from typing_extensions import TypedDict


class State(TypedDict):
    """
    Represents the state of the ticket processing pipeline.

    This state is passed between nodes (search, extract, report) and is gradually
    populated with data as the workflow progresses.

    Attributes:
        user_input: The original text input from the user.
        search_results: List of results from the search node (optional).
        order_id: Extracted order ID from the user input.
        issue_type: Extracted issue category.
        sentiment: User sentiment as a string, constrained to the enum values.
        summary: A concise summary of the user's issue.
        report: The final formatted report.
    """
    user_input: str
    search_results: Optional[List[str]]
    order_id: Optional[str]
    issue_type: Optional[str]
    sentiment: Optional[str]
    summary: Optional[str]
    report: Optional[str]