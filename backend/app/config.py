import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Groq API Key
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "mysql+pymysql://root:AnandSQL%4007@localhost:3306/hcp_crm")

# Ensure keys are populated
if not GROQ_API_KEY:
    print("WARNING: GROQ_API_KEY is not set. The LangGraph agent will fail to query Groq.")
