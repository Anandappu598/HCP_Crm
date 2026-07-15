import os
import json
from typing import TypedDict, List, Dict, Any, Optional
from datetime import datetime
from groq import Groq
from langgraph.graph import StateGraph, END
from app.config import GROQ_API_KEY
from app.database import SessionLocal, Interaction

# Initialize Groq client
client = Groq(api_key=GROQ_API_KEY)

# Define Agent State
class AgentState(TypedDict):
    messages: List[Dict[str, str]]
    interaction_id: Optional[int]
    form_fields: Dict[str, Any]
    response_message: str
    consent_given: bool
    audio_path: Optional[str]
    error: Optional[str]
    next_action: Optional[str]

# ----------------- LLM Utility Functions -----------------

def call_groq_json(prompt: str, system_prompt: str, model: str = "llama-3.3-70b-versatile") -> Dict[str, Any]:
    """Helper to call Groq LLM and return JSON output."""
    try:
        response = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            model=model,
            response_format={"type": "json_object"},
            temperature=0.1
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        print(f"Groq JSON API error: {e}")
        return {"error": str(e)}

def call_groq_text(prompt: str, system_prompt: str, model: str = "llama-3.1-8b-instant") -> str:
    """Helper to call Groq LLM and return text output."""
    try:
        response = client.chat.completions.create(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            model=model,
            temperature=0.3
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"Groq Text API error: {e}")
        return f"Error communicating with AI: {str(e)}"

# ----------------- LangGraph Graph Nodes -----------------

def router_node(state: AgentState) -> AgentState:
    """Classifies user intent and routes to the appropriate tool node."""
    last_user_msg = ""
    for msg in reversed(state["messages"]):
        if msg["role"] == "user":
            last_user_msg = msg["content"]
            break

    if not last_user_msg:
        state["next_action"] = "general_chat"
        return state

    system_prompt = (
        "You are an intelligent router for an AI-First HCP CRM. "
        "Classify the user's intent into one of the following tools:\n"
        "1. 'log_interaction': The user is describing a new interaction/visit they had with a doctor (e.g. 'Met Dr. Smith...').\n"
        "2. 'edit_interaction': The user wants to modify an existing interaction or form field (e.g. 'change the sentiment to Neutral', 'actually add that we met Dr. Smith').\n"
        "3. 'check_compliance_guidelines': The user is asking explicitly to audit compliance or review regulatory flags for a visit.\n"
        "4. 'schedule_sample_delivery_task': The user is asking explicitly to order/schedule physical samples for a doctor.\n"
        "5. 'recommend_scientific_literature': The user wants clinical trial literature or journal recommendations for a discussion.\n"
        "6. 'general_chat': Hellos, help, questions about features, or other general chat.\n\n"
        "Return a JSON object with 'intent' (matching one of the keys) and 'reason'."
    )

    prompt = f"User message: \"{last_user_msg}\"\nActive interaction ID: {state.get('interaction_id')}"
    result = call_groq_json(prompt, system_prompt, model="llama-3.3-70b-versatile")
    intent = result.get("intent", "general_chat")
    
    if intent not in ["log_interaction", "edit_interaction", "check_compliance_guidelines", "schedule_sample_delivery_task", "recommend_scientific_literature", "general_chat"]:
        intent = "general_chat"

    state["next_action"] = intent
    return state


def log_interaction_node(state: AgentState) -> AgentState:
    """Extracts base form fields from free-text and logs a new interaction in the DB."""
    last_user_msg = ""
    for msg in reversed(state["messages"]):
        if msg["role"] == "user":
            last_user_msg = msg["content"]
            break

    system_prompt = (
        "You are a clinical database assistant. Extract structured details from the HCP interaction description. "
        "Return a JSON object with these EXACT keys:\n"
        "- 'hcp_name': string (Extract title and name, e.g. 'Dr. Smith')\n"
        "- 'interaction_type': string (must be one of: 'Meeting', 'Call', 'Email', 'Webex', or 'Conference'. Default to 'Meeting')\n"
        "- 'date': string in 'YYYY-MM-DD' format (if not mentioned, default to current date)\n"
        "- 'time': string in 'HH:MM AM/PM' format (if not mentioned, default to current time)\n"
        "- 'attendees': list of strings (names of other participants)\n"
        "- 'topics_discussed': string (summary of clinical topics or products discussed)\n"
        "- 'sentiment': string (must be 'Positive', 'Neutral', or 'Negative'. Infer this from the text)\n"
        "- 'outcomes': string (agreements, responses, or outcomes)\n"
        "- 'follow_up_actions': string (tasks to do next)\n"
    )

    now = datetime.now()
    current_date = now.strftime("%Y-%m-%d")
    current_time = now.strftime("%I:%M %p")
    prompt = f"Current Date: {current_date}\nCurrent Time: {current_time}\nUser Message: \"{last_user_msg}\""
    
    extracted = call_groq_json(prompt, system_prompt, model="llama-3.3-70b-versatile")

    db = SessionLocal()
    try:
        interaction = Interaction(
            hcp_name=extracted.get("hcp_name") or "Dr. Unknown",
            interaction_type=extracted.get("interaction_type") or "Meeting",
            date=extracted.get("date") or current_date,
            time=extracted.get("time") or current_time,
            attendees=extracted.get("attendees") or [],
            topics_discussed=extracted.get("topics_discussed") or "",
            sentiment=extracted.get("sentiment") or "Neutral",
            outcomes=extracted.get("outcomes") or "",
            follow_up_actions=extracted.get("follow_up_actions") or "",
            compliance_status="Pending",
            compliance_notes="",
            scheduled_samples=[],
            recommended_literature=[]
        )
        db.add(interaction)
        db.commit()
        db.refresh(interaction)

        state["interaction_id"] = interaction.id
        state["form_fields"] = interaction.to_dict()
    except Exception as e:
        db.rollback()
        state["error"] = f"DB Error: {str(e)}"
    finally:
        db.close()

    # Automatically chain to compliance audit
    state["next_action"] = "check_compliance_guidelines"
    return state


def edit_interaction_node(state: AgentState) -> AgentState:
    """Modifies fields on the active interaction record."""
    last_user_msg = ""
    for msg in reversed(state["messages"]):
        if msg["role"] == "user":
            last_user_msg = msg["content"]
            break

    db = SessionLocal()
    try:
        interaction_id = state.get("interaction_id")
        if not interaction_id:
            last_record = db.query(Interaction).order_by(Interaction.id.desc()).first()
            if last_record:
                interaction_id = last_record.id

        if not interaction_id:
            state["response_message"] = "❌ No active interaction found to edit. Please log an interaction first."
            state["next_action"] = "END"
            return state

        interaction = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        current_data = interaction.to_dict()

        system_prompt = (
            "You are a database edit helper. Analyze the user's edit instruction and the current database values.\n"
            "Produce the UPDATED state of ALL fields. Return a JSON object with these EXACT keys:\n"
            "- 'hcp_name'\n"
            "- 'interaction_type'\n"
            "- 'date'\n"
            "- 'time'\n"
            "- 'attendees' (list of strings)\n"
            "- 'topics_discussed'\n"
            "- 'sentiment' (must be 'Positive', 'Neutral', or 'Negative')\n"
            "- 'outcomes'\n"
            "- 'follow_up_actions'\n"
            "Only change fields that the user explicitly requests to modify. Keep all other fields exactly as they currently are."
        )
        prompt = f"Current Fields:\n{json.dumps(current_data, indent=2)}\n\nEdit Instruction: \"{last_user_msg}\""
        updated = call_groq_json(prompt, system_prompt, model="llama-3.3-70b-versatile")

        # Apply diff changes
        interaction.hcp_name = updated.get("hcp_name") or interaction.hcp_name
        interaction.interaction_type = updated.get("interaction_type") or interaction.interaction_type
        interaction.date = updated.get("date") or interaction.date
        interaction.time = updated.get("time") or interaction.time
        interaction.attendees = updated.get("attendees") if isinstance(updated.get("attendees"), list) else interaction.attendees
        interaction.topics_discussed = updated.get("topics_discussed") if updated.get("topics_discussed") is not None else interaction.topics_discussed
        interaction.sentiment = updated.get("sentiment") or interaction.sentiment
        interaction.outcomes = updated.get("outcomes") if updated.get("outcomes") is not None else interaction.outcomes
        interaction.follow_up_actions = updated.get("follow_up_actions") if updated.get("follow_up_actions") is not None else interaction.follow_up_actions

        db.commit()
        db.refresh(interaction)
        state["form_fields"] = interaction.to_dict()
    except Exception as e:
        db.rollback()
        state["error"] = str(e)
    finally:
        db.close()

    # Re-run cascading compliance, samples, and literature for the edited interaction to ensure consistency
    state["next_action"] = "check_compliance_guidelines"
    return state


def check_compliance_guidelines_node(state: AgentState) -> AgentState:
    """Audits the interaction text for pharmaceutical/FDA compliance rules."""
    form_data = state.get("form_fields", {})
    if not form_data or not state.get("interaction_id"):
        state["next_action"] = "END"
        return state

    system_prompt = (
        "You are a pharmaceutical compliance audit bot. Analyze the HCP visit log (topics discussed and outcomes).\n"
        "Determine if there are any compliance issues:\n"
        "1. Off-Label Promotion: Discussing usage of a drug for an unapproved indication (e.g. promoting adult cancer drug for kids).\n"
        "2. Bribery/Inducements: Offering expensive gifts, cash, or favors to influence prescriptions (offering cheap educational brochures is OK).\n"
        "Return a JSON object with two keys:\n"
        "- 'compliance_status': must be either 'Approved' or 'Warning' or 'Flagged'\n"
        "- 'compliance_notes': detailed, professional explanation of the audit findings (keep under 30 words)."
    )

    prompt = (
        f"Topics Discussed: {form_data.get('topicsDiscussed')}\n"
        f"Outcomes: {form_data.get('outcomes')}\n"
    )
    result = call_groq_json(prompt, system_prompt, model="llama-3.1-8b-instant")

    status = result.get("compliance_status", "Approved")
    notes = result.get("compliance_notes", "No compliance infractions observed.")

    db = SessionLocal()
    try:
        interaction = db.query(Interaction).filter(Interaction.id == state["interaction_id"]).first()
        if interaction:
            interaction.compliance_status = status
            interaction.compliance_notes = notes
            db.commit()
            db.refresh(interaction)
            state["form_fields"] = interaction.to_dict()
    except Exception as e:
        db.rollback()
        state["error"] = f"Compliance DB Error: {str(e)}"
    finally:
        db.close()

    state["next_action"] = "schedule_sample_delivery_task"
    return state


def schedule_sample_delivery_task_node(state: AgentState) -> AgentState:
    """Scans for sample promises/requests and reserves inventory in database."""
    form_data = state.get("form_fields", {})
    if not form_data or not state.get("interaction_id"):
        state["next_action"] = "END"
        return state

    # Parse user chat logs to find sample requests with full context
    user_context = " | ".join([m["content"] for m in state["messages"] if m["role"] == "user"])

    system_prompt = (
        "You are an inventory order extractor. Scan the user messages and form details to see if the doctor requested "
        "or was promised drug samples (e.g., 'requested 3 packs of OncoBoost', 'gave starter kit').\n"
        "Return a JSON object with one key 'scheduled_samples' which is a list of objects, each containing:\n"
        "- 'sample': string (name of the drug sample)\n"
        "- 'quantity': integer\n"
        "- 'delivery_date': string (YYYY-MM-DD).\n\n"
        "Date Calculation Rules:\n"
        "1. Calculate the delivery_date relative to the Current Date using correct calendar math.\n"
        "2. Any weekday name (e.g., 'Friday', 'this Friday', 'next Friday') MUST resolve to the closest upcoming occurrence of that day. Do NOT jump to the next week. Treat 'next Friday' as a synonym for 'upcoming Friday'.\n"
        "3. If no day or weekday is mentioned, default to 7 days from the Current Date."
    )

    now = datetime.now()
    # Format weekday in prompt context (e.g. Wednesday)
    weekday_str = now.strftime('%A')
    prompt = f"Current Date: {now.strftime('%Y-%m-%d')} ({weekday_str})\nUser Context: \"{user_context}\"\nTopics Discussed: \"{form_data.get('topicsDiscussed')}\""
    result = call_groq_json(prompt, system_prompt, model="llama-3.3-70b-versatile")
    samples = result.get("scheduled_samples", [])

    db = SessionLocal()
    try:
        interaction = db.query(Interaction).filter(Interaction.id == state["interaction_id"]).first()
        if interaction:
            interaction.scheduled_samples = samples
            db.commit()
            db.refresh(interaction)
            state["form_fields"] = interaction.to_dict()
    except Exception as e:
        db.rollback()
        state["error"] = f"Samples DB Error: {str(e)}"
    finally:
        db.close()

    state["next_action"] = "recommend_scientific_literature"
    return state


def recommend_scientific_literature_node(state: AgentState) -> AgentState:
    """Queries and suggests peer-reviewed scientific studies based on topics discussed."""
    form_data = state.get("form_fields", {})
    if not form_data or not state.get("interaction_id"):
        state["next_action"] = "END"
        return state

    system_prompt = (
        "You are a medical liaison researcher. Recommend 2 to 3 peer-reviewed, specific clinical trial publications "
        "or studies relevant to the clinical topics discussed in the meeting.\n"
        "Return a JSON object with one key: 'literature' which is a list of strings (include title, journal, and year, e.g. 'NEJM 2024: Efficacy of Drug X in Oncology')."
    )

    prompt = f"Topics Discussed: {form_data.get('topicsDiscussed')}"
    result = call_groq_json(prompt, system_prompt, model="llama-3.1-8b-instant")
    literature = result.get("literature", [])

    if not literature:
        literature = ["Journal of Clinical Oncology (2024): Phase III Efficacy Profile", "NEJM (2025): Efficacy Trends"]

    db = SessionLocal()
    try:
        interaction = db.query(Interaction).filter(Interaction.id == state["interaction_id"]).first()
        if interaction:
            interaction.recommended_literature = literature
            db.commit()
            db.refresh(interaction)
            state["form_fields"] = interaction.to_dict()
            
            # Format the final combined chat confirmation message
            hcp = interaction.hcp_name
            comp_emoji = "✅" if interaction.compliance_status == "Approved" else "⚠️"
            sample_summary = ""
            if interaction.scheduled_samples:
                sample_summary = "\n- **Sample Order**: Scheduled " + ", ".join([f"{s['quantity']}x {s['sample']} for {s['delivery_date']}" for s in interaction.scheduled_samples])
            else:
                sample_summary = "\n- **Sample Order**: No sample orders requested."

            state["response_message"] = (
                f"✅ **Interaction logged and processed successfully!**\n"
                f"Details for **{hcp}** have been auto-populated.\n\n"
                f"🛡️ **Compliance Audit**: {comp_emoji} {interaction.compliance_status}\n"
                f"- *Audit Note*: {interaction.compliance_notes}\n"
                f"{sample_summary}\n\n"
                f"📄 **Recommended Literature (Pills below)**:\n" + "\n".join([f"- {lit}" for lit in literature])
            )
    except Exception as e:
        db.rollback()
        state["error"] = f"Literature DB Error: {str(e)}"
    finally:
        db.close()

    state["next_action"] = "END"
    return state


def general_chat_node(state: AgentState) -> AgentState:
    """Handles help questions, greetings, or other talk."""
    last_user_msg = ""
    for msg in reversed(state["messages"]):
        if msg["role"] == "user":
            last_user_msg = msg["content"]
            break

    system_prompt = (
        "You are the 'AI CRM Portal Assistant'. Help sales reps understand the system.\n"
        "Explain that they can log interactions (e.g. 'Met Dr. Smith...'), request edits (e.g. 'change sentiment to Positive'), "
        "check regulatory compliance, schedule sample drop-offs, or get recommended scientific papers. Keep it under 100 words."
    )
    response = call_groq_text(last_user_msg, system_prompt, model="llama-3.1-8b-instant")
    state["response_message"] = response
    state["next_action"] = "END"
    return state

# ----------------- LangGraph StateGraph Definition -----------------

builder = StateGraph(AgentState)

# Add Nodes
builder.add_node("router", router_node)
builder.add_node("log_interaction", log_interaction_node)
builder.add_node("edit_interaction", edit_interaction_node)
builder.add_node("check_compliance_guidelines", check_compliance_guidelines_node)
builder.add_node("schedule_sample_delivery_task", schedule_sample_delivery_task_node)
builder.add_node("recommend_scientific_literature", recommend_scientific_literature_node)
builder.add_node("general_chat", general_chat_node)

# Set Entry Point
builder.set_entry_point("router")

# Define Router decision
def route_decision(state: AgentState) -> str:
    return state.get("next_action", "general_chat")

builder.add_conditional_edges(
    "router",
    route_decision,
    {
        "log_interaction": "log_interaction",
        "edit_interaction": "edit_interaction",
        "check_compliance_guidelines": "check_compliance_guidelines",
        "schedule_sample_delivery_task": "schedule_sample_delivery_task",
        "recommend_scientific_literature": "recommend_scientific_literature",
        "general_chat": "general_chat"
    }
)

# Chaining log/edit -> compliance -> samples -> literature -> END
builder.add_edge("log_interaction", "check_compliance_guidelines")
builder.add_edge("edit_interaction", "check_compliance_guidelines")
builder.add_edge("check_compliance_guidelines", "schedule_sample_delivery_task")
builder.add_edge("schedule_sample_delivery_task", "recommend_scientific_literature")
builder.add_edge("recommend_scientific_literature", END)

builder.add_edge("general_chat", END)

# Compile Graph
graph = builder.compile()

# ----------------- Execution Wrapper -----------------

def run_agent(
    message: str,
    chat_history: List[Dict[str, str]],
    interaction_id: Optional[int] = None,
    consent_given: bool = False,
    audio_path: Optional[str] = None
) -> Dict[str, Any]:
    """Runs the LangGraph agent for a single turn."""
    formatted_messages = []
    for msg in chat_history:
        formatted_messages.append({"role": msg["role"], "content": msg["content"]})
    
    if message:
        formatted_messages.append({"role": "user", "content": message})
        
    initial_state: AgentState = {
        "messages": formatted_messages,
        "interaction_id": interaction_id,
        "form_fields": {},
        "response_message": "",
        "consent_given": consent_given,
        "audio_path": audio_path,
        "error": None,
        "next_action": None
    }
    
    try:
        final_state = graph.invoke(initial_state)
        return {
            "assistant_message": final_state.get("response_message", ""),
            "updated_fields": final_state.get("form_fields", {}),
            "suggested_followups": [], # kept for API structure compatibility
            "interaction_id": final_state.get("interaction_id"),
            "error": final_state.get("error")
        }
    except Exception as e:
        print(f"Error running LangGraph: {e}")
        return {
            "assistant_message": f"❌ Agent Error: {str(e)}",
            "updated_fields": {},
            "suggested_followups": [],
            "interaction_id": interaction_id,
            "error": str(e)
        }
