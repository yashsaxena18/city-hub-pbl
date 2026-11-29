from motor.motor_asyncio import AsyncIOMotorClient
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    env_path = Path(__file__).resolve().parent / ".env"
    load_dotenv(dotenv_path=env_path)
except ImportError:
    pass

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
DATABASE_NAME = os.getenv("DATABASE_NAME", "smartcity_nexus")

client = AsyncIOMotorClient(MONGODB_URL)
db = client[DATABASE_NAME]

# Collections
incidents_col = db["incidents"]
departments_col = db["departments"]
users_col = db["users"]
notifications_col = db["notifications"]
audit_col = db["audit_logs"]
sla_col = db["sla_rules"]
duplicate_flags_col = db["duplicate_flags"]
counters_col = db["counters"]

