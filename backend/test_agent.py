import sys
import os
# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from app.database import init_db, SessionLocal, Interaction
from app.agent import run_agent

def main():
    print("Initializing Database...")
    init_db()
    print("Database initialized successfully.")

    # Clean existing test records if any
    db = SessionLocal()
    try:
        countBefore = db.query(Interaction).count()
        print(f"Current interaction record count: {countBefore}")
    finally:
        db.close()

    groq_key = os.getenv("GROQ_API_KEY", "")
    if not groq_key:
        print("\n[WARNING] GROQ_API_KEY environment variable is not set!")
        print("Cannot run live LLM extraction test. Testing stub response capabilities...")
        return
        
    print("\nRunning live LangGraph extraction test...")
    test_msg = "Today I met with Dr. Smith and discussed product X efficiency. The sentiment was positive, and I shared the brochures."
    
    result = run_agent(
        message=test_msg,
        chat_history=[]
    )
    
    print("\nTest Result:")
    print(f"Assistant Message:\n{result['assistant_message']}\n")
    print(f"Updated Fields:\n{result['updated_fields']}\n")
    print(f"Suggested Follow-ups:\n{result['suggested_followups']}\n")
    print(f"Saved Interaction ID: {result['interaction_id']}")
    
    if result["interaction_id"]:
        print("\nVerifying DB Persistence...")
        db = SessionLocal()
        try:
            record = db.query(Interaction).filter(Interaction.id == result["interaction_id"]).first()
            if record:
                print(f"SUCCESS: Interaction with ID {record.id} successfully saved to Database!")
                print(f"Saved HCP: {record.hcp_name}")
                print(f"Saved Topics: {record.topics_discussed}")
                print(f"Saved Sentiment: {record.sentiment}")
                print(f"Saved Compliance: {record.compliance_status} ({record.compliance_notes})")
                print(f"Saved Samples Order: {record.scheduled_samples}")
                print(f"Saved Literature Recs: {record.recommended_literature}")
            else:
                print("FAILURE: Interaction was not found in DB.")
        finally:
            db.close()
    else:
        print("FAILURE: LangGraph execution did not return an interaction_id.")

if __name__ == "__main__":
    main()
