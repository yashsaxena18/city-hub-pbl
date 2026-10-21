from datetime import datetime, timezone
import uuid

CATEGORY_DEPT = {
    "Road Damage": "road",
    "Garbage Collection": "waste",
    "Water Supply": "water",
    "Drainage & Sewage": "drainage",
    "Streetlight": "electrical",
    "Traffic Signal": "traffic",
    "Public Infrastructure": "infrastructure",
    "Environmental Hazard": "environment",
}

DEFAULT_SLA = [
    {"priority": "Critical", "ackHours": 1, "resolveHours": 8, "escalateTo": "Commissioner's Office"},
    {"priority": "High", "ackHours": 4, "resolveHours": 24, "escalateTo": "Department Head"},
    {"priority": "Medium", "ackHours": 8, "resolveHours": 72, "escalateTo": "Department Head"},
    {"priority": "Low", "ackHours": 24, "resolveHours": 168, "escalateTo": "Ward Officer"},
]

DEPARTMENTS = [
    {"id": "road", "name": "Road Maintenance", "description": "Potholes, resurfacing, footpaths and road safety works.", "head": "Er. Vikram Joshi", "active": True},
    {"id": "waste", "name": "Waste Management", "description": "Door-to-door collection, bins, transfer stations and street sweeping.", "head": "Meera Kulkarni", "active": True},
    {"id": "water", "name": "Water Supply", "description": "Distribution network, leaks, pressure and supply schedules.", "head": "Er. Sanjay Patil", "active": True},
    {"id": "drainage", "name": "Drainage and Sanitation", "description": "Storm drains, sewer lines, manholes and public toilets.", "head": "Rahul Deshmukh", "active": True},
    {"id": "electrical", "name": "Electrical Maintenance", "description": "Streetlights, high-mast lamps and municipal electrical assets.", "head": "Er. Priya Nair", "active": True},
    {"id": "traffic", "name": "Traffic and Transport", "description": "Signals, signage, lane markings and bus stops.", "head": "Arjun Mehta", "active": True},
    {"id": "infrastructure", "name": "Public Infrastructure", "description": "Parks, public buildings, benches, bridges and civic property.", "head": "Kavita Shah", "active": True},
    {"id": "environment", "name": "Environmental Services", "description": "Tree falls, illegal dumping, burning and pollution complaints.", "head": "Dr. Neha Gokhale", "active": True},
]

OFFICER_NAMES = ["Rohan Kale", "Sneha Iyer", "Amit Bhosale", "Pooja Rane", "Nikhil Pawar", "Aditi Sawant", "Karan Malhotra", "Ritu Jadhav"]
WORKER_NAMES = ["Suresh Gaikwad", "Manoj Shinde", "Ganesh More", "Lata Wagh", "Imran Shaikh", "Deepak Salunke", "Sunita Chavan", "Prakash Mane"]
CITIZEN_NAMES = ["Aarav Sharma", "Isha Verma", "Farhan Qureshi", "Divya Menon", "Tanmay Kulkarni", "Zoya Fernandes"]
WARDS = ["Kothrud", "Shivajinagar", "Hadapsar", "Aundh", "Kasba Peth", "Yerawada", "Warje", "Kondhwa", "Baner", "Viman Nagar"]

BASE_USERS = [
    {"id": "u-admin", "name": "Ananya Rao", "email": "admin@nexus.demo", "role": "admin", "departmentId": None, "phone": "+91 98220 10001", "active": True},
    *[
        {
            "id": f"u-off-{d['id']}",
            "name": OFFICER_NAMES[i],
            "email": f"{OFFICER_NAMES[i].split()[0].lower()}@nexus.demo",
            "role": "officer",
            "departmentId": d["id"],
            "phone": f"+91 98220 2{str(i).zfill(4)}",
            "active": True
        }
        for i, d in enumerate(DEPARTMENTS)
    ],
    *[
        {
            "id": f"u-fw-{d['id']}",
            "name": WORKER_NAMES[i],
            "email": f"{WORKER_NAMES[i].split()[0].lower()}@nexus.demo",
            "role": "field",
            "departmentId": d["id"],
            "phone": f"+91 98220 3{str(i).zfill(4)}",
            "active": True
        }
        for i, d in enumerate(DEPARTMENTS)
    ],
    *[
        {
            "id": f"u-cit-{i}",
            "name": n,
            "email": f"{n.split()[0].lower()}@citizen.demo",
            "role": "citizen",
            "departmentId": None,
            "phone": f"+91 98220 4{str(i).zfill(4)}",
            "active": True,
            "ward": WARDS[i]
        }
        for i, n in enumerate(CITIZEN_NAMES)
    ]
]

def generate_uid(prefix: str = "id") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}"

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()

