from typing import List, Optional, Literal
from pydantic import BaseModel, Field

Role = Literal["admin", "citizen", "officer", "field"]
Status = Literal[
    "Submitted",
    "Under Review",
    "Assigned",
    "Acknowledged",
    "In Progress",
    "Escalated",
    "Resolved",
    "Closed",
    "Reopened",
    "Rejected",
]
Priority = Literal["Low", "Medium", "High", "Critical"]
Category = Literal[
    "Road Damage",
    "Garbage Collection",
    "Water Supply",
    "Drainage & Sewage",
    "Streetlight",
    "Traffic Signal",
    "Public Infrastructure",
    "Environmental Hazard",
]

class TimelineEvent(BaseModel):
    id: str
    at: str
    type: str
    actor: str
    message: str

class AiAssessment(BaseModel):
    category: Category
    priority: Priority
    departmentId: str
    explanation: str
    signals: List[str] = []
    at: str
    review: Literal["Pending", "Accepted", "Edited", "Rejected"] = "Pending"

class IncidentModel(BaseModel):
    id: str
    ref: str
    title: str
    description: str
    category: Category
    priority: Priority
    status: Status
    lat: float
    lng: float
    location: str
    ward: str
    reporterId: str
    departmentId: Optional[str] = None
    officerId: Optional[str] = None
    workerId: Optional[str] = None
    reportedAt: str
    ackDeadline: str
    slaDeadline: str
    resolvedAt: Optional[str] = None
    photos: List[str] = []
    beforePhotos: List[str] = []
    afterPhotos: List[str] = []
    resolutionNotes: str = ""
    timeline: List[TimelineEvent] = []
    ai: Optional[AiAssessment] = None

class DepartmentModel(BaseModel):
    id: str
    name: str
    description: str
    head: str
    active: bool = True

class UserModel(BaseModel):
    id: str
    name: str
    email: str
    role: Role
    departmentId: Optional[str] = None
    phone: Optional[str] = None
    active: bool = True
    ward: Optional[str] = None

class SlaRuleModel(BaseModel):
    priority: Priority
    ackHours: int
    resolveHours: int
    escalateTo: str

class NotificationModel(BaseModel):
    id: str
    userId: str
    incidentId: str
    title: str
    message: str
    at: str
    read: bool = False
    type: str

class AuditEntryModel(BaseModel):
    id: str
    at: str
    actor: str
    action: str
    target: str
    details: str

class NewIncidentInput(BaseModel):
    title: str
    category: Category
    description: str
    priority: Priority
    lat: float
    lng: float
    location: str
    ward: str
    photos: List[str] = []
    observedAt: str
    reporterId: Optional[str] = None

class AssignInput(BaseModel):
    departmentId: str
    officerId: Optional[str] = None
    actor: str
    note: Optional[str] = None

class AssignWorkerInput(BaseModel):
    workerId: str
    actor: str
    note: Optional[str] = None

class StatusInput(BaseModel):
    status: Status
    actor: str
    note: Optional[str] = None
    beforePhotos: Optional[List[str]] = None
    afterPhotos: Optional[List[str]] = None

class PriorityInput(BaseModel):
    priority: Priority
    actor: str

class TimelineNoteInput(BaseModel):
    actor: str
    message: str

class EscalateInput(BaseModel):
    actor: str
    reason: str

class ReviewAiInput(BaseModel):
    review: Literal["Pending", "Accepted", "Edited", "Rejected"]
    actor: str
    override: Optional[dict] = None

