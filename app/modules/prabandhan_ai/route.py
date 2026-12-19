import os
import json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from groq import Groq

from app.database import get_db
# Import your actual SQLAlchemy models as needed:
# from app.models import User, Attendance, CanteenOrder

route = APIRouter(tags=["Prabandhan AI Agent"])
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

MODEL = "openai/gpt-oss-20b"  # or "openai/gpt-oss-120b" for complex multi-step tasks

# --- 1. DEFINE AGENT TOOLS (Connect these to your real DB queries) ---

def get_student_attendance(enrollment_number: str, db: Session) -> str:
    """Fetch attendance summary for a student."""
    # TODO: Replace with real SQLAlchemy query against your Attendance table
    # records = db.query(Attendance).filter(...).all()
    return json.dumps({
        "enrollment_number": enrollment_number,
        "attendance_percentage": 84.5,
        "status": "Safe (above 75%)"
    })

def create_grievance_ticket(enrollment_number: str, category: str, description: str, db: Session) -> str:
    """Log a new campus grievance ticket."""
    # TODO: Insert into app/modules/grievance/samarth_grievance.db or SQLAlchemy model
    return json.dumps({
        "ticket_id": "GRV-2026-042",
        "enrollment_number": enrollment_number,
        "category": category,
        "status": "OPEN"
    })

def check_canteen_status(order_id: str, db: Session) -> str:
    """Check the live status of a canteen order."""
    # TODO: Query your canteen module table
    return json.dumps({
        "order_id": order_id,
        "status": "PREPARING",
        "eta_minutes": 6
    })

# Map tool names -> Python functions
TOOL_REGISTRY = {
    "get_student_attendance": get_student_attendance,
    "create_grievance_ticket": create_grievance_ticket,
    "check_canteen_status": check_canteen_status,
}

# --- 2. JSON SCHEMAS EXPOSED TO GROQ ---

TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "get_student_attendance",
            "description": "Get a student's current attendance percentage and eligibility status.",
            "parameters": {
                "type": "object",
                "properties": {
                    "enrollment_number": {"type": "string", "description": "Student enrollment ID, e.g. CS-101"}
                },
                "required": ["enrollment_number"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_grievance_ticket",
            "description": "File a new campus grievance or infrastructure complaint on behalf of a user.",
            "parameters": {
                "type": "object",
                "properties": {
                    "enrollment_number": {"type": "string", "description": "User enrollment ID"},
                    "category": {"type": "string", "enum": ["infrastructure", "academic", "hostel", "canteen", "other"]},
                    "description": {"type": "string", "description": "Clear summary of the issue"}
                },
                "required": ["enrollment_number", "category", "description"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_canteen_status",
            "description": "Check the preparation status and ETA of a canteen order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string", "description": "Canteen order ID"}
                },
                "required": ["order_id"]
            }
        }
    }
]

# --- 3. AGENTIC CHAT ENDPOINT ---

class ChatRequest(BaseModel):
    message: str
    enrollment_number: str = "UNKNOWN"
    history: list[dict] = []  # Optional: pass prior [{"role": ..., "content": ...}] turns

@route.post("/chat")
def agentic_chat(req: ChatRequest, db: Session = Depends(get_db)):
    messages = [
        {
            "role": "system",
            "content": (
                f"You are Prabandhan AI, the autonomous campus agent for Samarth OS. "
                f"The current logged-in user's enrollment_number is '{req.enrollment_number}'. "
                f"Use your tools whenever the user asks to check data or perform an action. "
                f"Be concise and confirm actions clearly."
            )
        },
        *req.history,
        {"role": "user", "content": req.message}
    ]

    actions_taken = []

    # Agentic ReAct loop (up to 5 tool-calling rounds)
    for _ in range(5):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS_SCHEMA,
            tool_choice="auto",
            temperature=0.2,
        )

        msg = response.choices[0].message
        tool_calls = msg.tool_calls

        # If no tool calls, the agent has its final answer
        if not tool_calls:
            return {
                "reply": msg.content,
                "actions_taken": actions_taken
            }

        # Append assistant's tool call request to conversation
        messages.append(msg.model_dump(exclude_none=True))

        # Execute each requested tool and feed results back to Groq
        for tc in tool_calls:
            fn_name = tc.function.name
            fn_args = json.loads(tc.function.arguments or "{}")

            if fn_name not in TOOL_REGISTRY:
                tool_result = json.dumps({"error": f"Unknown tool: {fn_name}"})
            else:
                try:
                    tool_result = TOOL_REGISTRY[fn_name](**fn_args, db=db)
                except Exception as e:
                    tool_result = json.dumps({"error": str(e)})

            actions_taken.append({"tool": fn_name, "args": fn_args})
            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "name": fn_name,
                "content": tool_result
            })

    raise HTTPException(status_code=500, detail="Agent exceeded maximum reasoning steps.")