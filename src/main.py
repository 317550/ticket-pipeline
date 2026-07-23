"""
Entry point for the Ticket Processing Pipeline Gradio Web Application.

This module sets up a Gradio interface to interact with the pipeline.
It allows users to input text and view the resulting report and structured data.
"""

import json
import gradio as gr

from .graph import build_ticket_pipeline
from .storage import init_db, save_ticket

# Build the pipeline application once
app = build_ticket_pipeline()
init_db()

def run_pipeline(user_input: str):
    """
    Runs the ticket processing pipeline with the user's input.

    This is the primary function triggered by the Gradio interface. It invokes
    the compiled LangGraph application and returns the final report and
    structured data in a formatted manner.

    Args:
        user_input: The text input from the user.

    Returns:
        A tuple containing:
            - The final report as a string.
            - A formatted JSON string of the structured data.
    """
    if not user_input:
        return "Please enter some text.", ""

    try:
        # Invoke the pipeline with the user's input
        result = app.invoke({"user_input": user_input})
        # --- Persist to database ---
        try:
            row_id = save_ticket(result)
            print(f"Ticket saved to database with ID: {row_id}")
        except Exception as e:
            # Log error but don't break the main flow
            print(f"Warning: Failed to save ticket: {e}")

        # Extract the report and structured data from the final state
        report: str = result.get("report", "No report generated.")
        # Create a clean dictionary of the extracted ticket data
        ticket_data = {
            "order_id": result.get("order_id"),
            "issue_type": result.get("issue_type"),
            "sentiment": result.get("sentiment"),
            "summary": result.get("summary"),
        }
        structured_json: str = json.dumps(ticket_data, indent=2, ensure_ascii=False)

        return report, structured_json

    except Exception as e:
        # Provide a user-friendly error message
        error_report = f"# Error Processing Request\n\nAn error occurred: {e}"
        return error_report, json.dumps({"error": str(e)}, indent=2)


# --- Gradio Interface Definition ---
# Define the interface with a textbox input and two text outputs
iface = gr.Interface(
    fn=run_pipeline,
    inputs=gr.Textbox(
        label="User Input",
        placeholder="e.g., My order ORD-20260315 hasn't shipped in 3 days, too slow!",
        lines=5
    ),
    outputs=[
        gr.Markdown(label="Final Report"),
        gr.JSON(label="Extracted Ticket Data")
    ],
    title="Customer Ticket Processing Pipeline",
    description=(
        "Enter a customer's ticket text. The system will search for relevant "
        "information, extract structured data (order ID, issue type, sentiment, "
        "summary), and generate a final report."
    ),
)

if __name__ == "__main__":
    # Launch the Gradio web application
    iface.launch(share=False, server_name="0.0.0.0", server_port=7860)