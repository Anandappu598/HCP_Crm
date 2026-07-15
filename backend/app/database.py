import json
from datetime import datetime
from urllib.parse import urlparse, unquote
import pymysql
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import DATABASE_URL

# Auto-create MySQL database if database does not exist
if DATABASE_URL.startswith("mysql"):
    try:
        parsed = urlparse(DATABASE_URL)
        username = unquote(parsed.username) if parsed.username else None
        password = unquote(parsed.password) if parsed.password else None
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 3306
        db_name = parsed.path.lstrip("/")
        
        # Connect to MySQL server (without selecting DB)
        conn = pymysql.connect(
            host=host,
            user=username,
            password=password,
            port=port
        )
        cursor = conn.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {db_name}")
        cursor.close()
        conn.close()
        print(f"MySQL database '{db_name}' verified/created successfully.")
    except Exception as e:
        print(f"Warning: Could not verify/create MySQL database on startup: {e}")

# Create SQLAlchemy engine and session
engine = create_engine(
    DATABASE_URL, 
    pool_recycle=3600,
    pool_pre_ping=True
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(Integer, primary_key=True, index=True)
    hcp_name = Column(String(255), nullable=False, index=True)
    interaction_type = Column(String(50), nullable=False)
    date = Column(String(20), nullable=False)  # Stored as YYYY-MM-DD
    time = Column(String(20), nullable=False)  # Stored as HH:MM or HH:MM AM/PM
    attendees = Column(JSON, default=list)      # JSON list of attendee names
    topics_discussed = Column(Text, nullable=True)
    compliance_status = Column(String(50), default="Pending") # Approved, Flagged, Warning
    compliance_notes = Column(Text, nullable=True)
    scheduled_samples = Column(JSON, default=list)            # JSON list of scheduled sample delivery dicts
    recommended_literature = Column(JSON, default=list)        # JSON list of study articles
    sentiment = Column(String(20), nullable=True)  # Positive, Neutral, Negative
    outcomes = Column(Text, nullable=True)
    follow_up_actions = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "hcpName": self.hcp_name,
            "interactionType": self.interaction_type,
            "date": self.date,
            "time": self.time,
            "attendees": self.attendees if isinstance(self.attendees, list) else json.loads(self.attendees or "[]"),
            "topicsDiscussed": self.topics_discussed or "",
            "complianceStatus": self.compliance_status or "Pending",
            "complianceNotes": self.compliance_notes or "",
            "scheduledSamples": self.scheduled_samples if isinstance(self.scheduled_samples, list) else json.loads(self.scheduled_samples or "[]"),
            "recommendedLiterature": self.recommended_literature if isinstance(self.recommended_literature, list) else json.loads(self.recommended_literature or "[]"),
            "sentiment": self.sentiment or "",
            "outcomes": self.outcomes or "",
            "followUpActions": self.follow_up_actions or "",
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

# Create tables
def init_db():
    Base.metadata.drop_all(bind=engine)  # Drop old table to apply new columns
    Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
