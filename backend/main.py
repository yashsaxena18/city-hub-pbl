from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from datetime import datetime, timezone, timedelta
import math

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import (
    db, incidents_col, departments_col, users_col, notifications_col,
    audit_col, sla_col, duplicate_flags_col, counters_col
)
from websocket import manager
from models import (
    IncidentModel, DepartmentModel, UserModel, SlaRuleModel, NotificationModel,
    AuditEntryModel, NewIncidentInput, AssignInput, AssignWorkerInput, StatusInput,
    PriorityInput, TimelineNoteInput, EscalateInput, ReviewAiInput
)
from seeds import BASE_USERS, DEPARTMENTS, DEFAULT_SLA, CATEGORY_DEPT, generate_uid, now_iso
from ai_service import assess_text

app = FastAPI(title="SmartCity Nexus Real-Time API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

async def get_next_ref():
    counter = await counters_col.find_one_and_update(
        {"_id": "incident_seq"},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=True
    )
    seq = counter.get("seq", 1001)
    return f"SCN-2026-{seq:04d}"

async def log_audit(actor: str, action: str, target: str, details: str):
    entry = {
        "id": generate_uid("aud"),
        "at": now_iso(),
        "actor": actor,
        "action": action,
        "target": target,
        "details": details
    }
    await audit_col.insert_one(entry)
    await manager.broadcast({"type": "AUDIT_NEW", "data": sanitize_doc(entry)})

async def create_notification(user_id: str, incident_id: str, title: str, message: str, notif_type: str):
    notif = {
        "id": generate_uid("notif"),
        "userId": user_id,
        "incidentId": incident_id,
        "title": title,
        "message": message,
        "at": now_iso(),
        "read": False,
        "type": notif_type
    }
    await notifications_col.insert_one(notif)
    await manager.broadcast({"type": "NOTIFICATION_NEW", "data": sanitize_doc(notif)})

def sanitize_doc(doc):
    if not doc:
        return doc
    if "_id" in doc:
        del doc["_id"]
    return doc

@app.on_event("startup")
async def startup_event():
    # Initialize base collections if empty
    user_count = await users_col.count_documents({})
    if user_count == 0:
        await users_col.insert_many([u.copy() for u in BASE_USERS])
        print("Initialized base demo users.")

    dept_count = await departments_col.count_documents({})
    if dept_count == 0:
        await departments_col.insert_many([d.copy() for d in DEPARTMENTS])
        print("Initialized base departments.")

    sla_count = await sla_col.count_documents({})
    if sla_count == 0:
        await sla_col.insert_many([s.copy() for s in DEFAULT_SLA])
        print("Initialized base SLA rules.")

    seq_doc = await counters_col.find_one({"_id": "incident_seq"})
    if not seq_doc:
        await counters_col.insert_one({"_id": "incident_seq", "seq": 1000})

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Keep-alive ping/pong
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)

@app.get("/api/state")
async def get_full_state():
    incidents = await incidents_col.find({}).to_list(1000)
    departments = await departments_col.find({}).to_list(100)
    users = await users_col.find({}).to_list(500)
    notifications = await notifications_col.find({}).sort("at", -1).to_list(200)
    audit = await audit_col.find({}).sort("at", -1).to_list(300)
    sla = await sla_col.find({}).to_list(50)
    duplicate_flags = await duplicate_flags_col.find({}).to_list(100)

    return {
        "incidents": [sanitize_doc(i) for i in incidents],
        "departments": [sanitize_doc(d) for d in departments],
        "users": [sanitize_doc(u) for u in users],
        "notifications": [sanitize_doc(n) for n in notifications],
        "audit": [sanitize_doc(a) for a in audit],
        "sla": [sanitize_doc(s) for s in sla],
        "duplicateFlags": [sanitize_doc(df) for df in duplicate_flags],
    }

@app.post("/api/reset-demo-data")
async def reset_demo_data():
    """Clear all dummy incidents, notifications, and audits, keeping clean base users & departments."""
    await incidents_col.delete_many({})
    await notifications_col.delete_many({})
    await audit_col.delete_many({})
    await duplicate_flags_col.delete_many({})
    await counters_col.update_one({"_id": "incident_seq"}, {"$set": {"seq": 1000}}, upsert=True)
    
    await log_audit("Administrator", "CLEARED_DATABASE", "system", "Cleaned all dummy records; database ready for real-time operation.")
    await manager.broadcast({"type": "FULL_RESET"})
    return {"status": "success", "message": "All dummy incidents cleared successfully."}

# --- INCIDENTS ENDPOINTS ---

@app.post("/api/incidents")
async def create_incident(data: NewIncidentInput):
    ref = await get_next_ref()
    inc_id = generate_uid("inc")
    now_dt = datetime.now(timezone.utc)
    now_str = now_dt.isoformat()

    # Determine SLA
    sla_rule = await sla_col.find_one({"priority": data.priority})
    ack_hrs = sla_rule.get("ackHours", 8) if sla_rule else 8
    res_hrs = sla_rule.get("resolveHours", 72) if sla_rule else 72

    ack_deadline = (now_dt + timedelta(hours=ack_hrs)).isoformat()
    sla_deadline = (now_dt + timedelta(hours=res_hrs)).isoformat()

    # Automated AI Assessment
    ai_result = assess_text(data.title, data.description)
    reporter_id = data.reporterId or "u-cit-0"

    doc = {
        "id": inc_id,
        "ref": ref,
        "title": data.title,
        "description": data.description,
        "category": data.category,
        "priority": data.priority,
        "status": "Submitted",
        "lat": data.lat,
        "lng": data.lng,
        "location": data.location,
        "ward": data.ward,
        "reporterId": reporter_id,
        "departmentId": None,
        "officerId": None,
        "workerId": None,
        "reportedAt": now_str,
        "ackDeadline": ack_deadline,
        "slaDeadline": sla_deadline,
        "resolvedAt": None,
        "photos": data.photos,
        "beforePhotos": [],
        "afterPhotos": [],
        "resolutionNotes": "",
        "timeline": [
            {
                "id": generate_uid("t"),
                "at": now_str,
                "type": "create",
                "actor": "Citizen Reporter",
                "message": f"Incident reported at {data.location} (Ward: {data.ward})"
            },
            {
                "id": generate_uid("t"),
                "at": now_str,
                "type": "ai",
                "actor": "AI Triage Engine",
                "message": f"AI suggested {ai_result['category']} · {ai_result['priority']} priority for {ai_result['departmentId']}"
            }
        ],
        "ai": ai_result
    }

    await incidents_col.insert_one(doc)
    clean_doc = sanitize_doc(doc)

    await log_audit("Citizen", "CREATE_INCIDENT", ref, f"Reported {data.title} in {data.ward}")
    await create_notification("u-admin", inc_id, f"New Incident: {ref}", f"{data.title} ({data.category}) in {data.ward}", "New incident")

    # Broadcast real-time creation
    await manager.broadcast({"type": "INCIDENT_CREATED", "data": clean_doc})

    return clean_doc

@app.patch("/api/incidents/{incident_id}/assign")
async def assign_incident(incident_id: str, data: AssignInput):
    inc = await incidents_col.find_one({"id": incident_id})
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")

    dept = await departments_col.find_one({"id": data.departmentId})
    dept_name = dept.get("name", data.departmentId) if dept else data.departmentId

    now_str = now_iso()
    new_status = "Assigned" if inc["status"] in ["Submitted", "Under Review"] else inc["status"]

    msg = f"Assigned to {dept_name}"
    if data.officerId:
        officer = await users_col.find_one({"id": data.officerId})
        if officer:
            msg += f" (Officer: {officer['name']})"
    if data.note:
        msg += f" — Note: {data.note}"

    timeline_entry = {
        "id": generate_uid("t"),
        "at": now_str,
        "type": "assign",
        "actor": data.actor,
        "message": msg
    }

    update_fields = {
        "departmentId": data.departmentId,
        "officerId": data.officerId,
        "status": new_status,
    }

    await incidents_col.update_one(
        {"id": incident_id},
        {
            "$set": update_fields,
            "$push": {"timeline": timeline_entry}
        }
    )

    updated_inc = await incidents_col.find_one({"id": incident_id})
    clean_inc = sanitize_doc(updated_inc)

    await log_audit(data.actor, "ASSIGN_INCIDENT", inc["ref"], msg)
    if data.officerId:
        await create_notification(data.officerId, incident_id, f"Assignment: {inc['ref']}", f"Assigned to your department ({dept_name})", "Incident assignment")

    await manager.broadcast({"type": "INCIDENT_UPDATED", "data": clean_inc})
    return clean_inc

@app.patch("/api/incidents/{incident_id}/assign-worker")
async def assign_worker(incident_id: str, data: AssignWorkerInput):
    inc = await incidents_col.find_one({"id": incident_id})
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")

    worker = await users_col.find_one({"id": data.workerId})
    worker_name = worker.get("name", "Field Crew") if worker else "Field Crew"
    now_str = now_iso()

    msg = f"Assigned to field worker {worker_name}"
    if data.note:
        msg += f" — {data.note}"

    timeline_entry = {
        "id": generate_uid("t"),
        "at": now_str,
        "type": "assign",
        "actor": data.actor,
        "message": msg
    }

    await incidents_col.update_one(
        {"id": incident_id},
        {
            "$set": {"workerId": data.workerId},
            "$push": {"timeline": timeline_entry}
        }
    )

    updated_inc = await incidents_col.find_one({"id": incident_id})
    clean_inc = sanitize_doc(updated_inc)

    await log_audit(data.actor, "ASSIGN_WORKER", inc["ref"], msg)
    await create_notification(data.workerId, incident_id, f"Field Task: {inc['ref']}", f"New task assigned: {inc['title']}", "Incident assignment")

    await manager.broadcast({"type": "INCIDENT_UPDATED", "data": clean_inc})
    return clean_inc

@app.patch("/api/incidents/{incident_id}/status")
async def update_status(incident_id: str, data: StatusInput):
    inc = await incidents_col.find_one({"id": incident_id})
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")

    now_str = now_iso()
    resolved_at = now_str if data.status == "Resolved" else (None if data.status == "Reopened" else inc.get("resolvedAt"))
    res_notes = data.note if data.status == "Resolved" and data.note else inc.get("resolutionNotes", "")

    timeline_entry = {
        "id": generate_uid("t"),
        "at": now_str,
        "type": "status",
        "actor": data.actor,
        "message": f"Status changed {inc['status']} → {data.status}" + (f" — {data.note}" if data.note else "")
    }

    set_dict = {
        "status": data.status,
        "resolvedAt": resolved_at,
        "resolutionNotes": res_notes
    }
    if data.beforePhotos:
        set_dict["beforePhotos"] = data.beforePhotos
    if data.afterPhotos:
        set_dict["afterPhotos"] = data.afterPhotos

    await incidents_col.update_one(
        {"id": incident_id},
        {
            "$set": set_dict,
            "$push": {"timeline": timeline_entry}
        }
    )

    updated_inc = await incidents_col.find_one({"id": incident_id})
    clean_inc = sanitize_doc(updated_inc)

    await log_audit(data.actor, "UPDATE_STATUS", inc["ref"], f"Status {inc['status']} → {data.status}")
    await create_notification(inc["reporterId"], incident_id, f"Update on {inc['ref']}", f"Status changed to {data.status}", "Status update")

    await manager.broadcast({"type": "INCIDENT_UPDATED", "data": clean_inc})
    return clean_inc

@app.patch("/api/incidents/{incident_id}/priority")
async def update_priority(incident_id: str, data: PriorityInput):
    inc = await incidents_col.find_one({"id": incident_id})
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")

    sla_rule = await sla_col.find_one({"priority": data.priority})
    ack_hrs = sla_rule.get("ackHours", 8) if sla_rule else 8
    res_hrs = sla_rule.get("resolveHours", 72) if sla_rule else 72

    reported_dt = datetime.fromisoformat(inc["reportedAt"].replace("Z", "+00:00"))
    ack_deadline = (reported_dt + timedelta(hours=ack_hrs)).isoformat()
    sla_deadline = (reported_dt + timedelta(hours=res_hrs)).isoformat()
    now_str = now_iso()

    timeline_entry = {
        "id": generate_uid("t"),
        "at": now_str,
        "type": "priority",
        "actor": data.actor,
        "message": f"Priority changed {inc['priority']} → {data.priority}"
    }

    await incidents_col.update_one(
        {"id": incident_id},
        {
            "$set": {
                "priority": data.priority,
                "ackDeadline": ack_deadline,
                "slaDeadline": sla_deadline
            },
            "$push": {"timeline": timeline_entry}
        }
    )

    updated_inc = await incidents_col.find_one({"id": incident_id})
    clean_inc = sanitize_doc(updated_inc)

    await log_audit(data.actor, "UPDATE_PRIORITY", inc["ref"], f"Priority {inc['priority']} → {data.priority}")
    await manager.broadcast({"type": "INCIDENT_UPDATED", "data": clean_inc})
    return clean_inc

@app.post("/api/incidents/{incident_id}/timeline-note")
async def add_timeline_note(incident_id: str, data: TimelineNoteInput):
    inc = await incidents_col.find_one({"id": incident_id})
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")

    now_str = now_iso()
    timeline_entry = {
        "id": generate_uid("t"),
        "at": now_str,
        "type": "note",
        "actor": data.actor,
        "message": data.message
    }

    await incidents_col.update_one(
        {"id": incident_id},
        {"$push": {"timeline": timeline_entry}}
    )

    updated_inc = await incidents_col.find_one({"id": incident_id})
    clean_inc = sanitize_doc(updated_inc)

    await log_audit(data.actor, "ADD_NOTE", inc["ref"], data.message[:80])
    await manager.broadcast({"type": "INCIDENT_UPDATED", "data": clean_inc})
    return clean_inc

@app.post("/api/incidents/{incident_id}/escalate")
async def escalate_incident(incident_id: str, data: EscalateInput):
    inc = await incidents_col.find_one({"id": incident_id})
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found")

    now_str = now_iso()
    timeline_entry = {
        "id": generate_uid("t"),
        "at": now_str,
        "type": "escalate",
        "actor": data.actor,
        "message": f"Escalated: {data.reason}"
    }

    await incidents_col.update_one(
        {"id": incident_id},
        {
            "$set": {"status": "Escalated"},
            "$push": {"timeline": timeline_entry}
        }
    )

    updated_inc = await incidents_col.find_one({"id": incident_id})
    clean_inc = sanitize_doc(updated_inc)

    await log_audit(data.actor, "ESCALATE", inc["ref"], data.reason)
    await create_notification("u-admin", incident_id, f"Escalation: {inc['ref']}", data.reason, "Escalation")

    await manager.broadcast({"type": "INCIDENT_UPDATED", "data": clean_inc})
    return clean_inc

@app.post("/api/incidents/{incident_id}/ai-review")
async def review_ai_assessment(incident_id: str, data: ReviewAiInput):
    inc = await incidents_col.find_one({"id": incident_id})
    if not inc or not inc.get("ai"):
        raise HTTPException(status_code=404, detail="Incident or AI assessment not found")

    ai_obj = inc["ai"]
    ai_obj["review"] = data.review
    now_str = now_iso()

    set_dict = {"ai": ai_obj}
    timeline_entry = {
        "id": generate_uid("t"),
        "at": now_str,
        "type": "ai",
        "actor": data.actor,
        "message": f"AI recommendation {data.review}"
    }

    if data.review == "Accepted":
        set_dict["category"] = ai_obj["category"]
        set_dict["priority"] = ai_obj["priority"]
        if ai_obj.get("departmentId"):
            set_dict["departmentId"] = ai_obj["departmentId"]
            if inc["status"] in ["Submitted", "Under Review"]:
                set_dict["status"] = "Assigned"
    elif data.review == "Edited" and data.override:
        if "category" in data.override:
            set_dict["category"] = data.override["category"]
            ai_obj["category"] = data.override["category"]
        if "priority" in data.override:
            set_dict["priority"] = data.override["priority"]
            ai_obj["priority"] = data.override["priority"]
        if "departmentId" in data.override:
            set_dict["departmentId"] = data.override["departmentId"]
            ai_obj["departmentId"] = data.override["departmentId"]
            if inc["status"] in ["Submitted", "Under Review"]:
                set_dict["status"] = "Assigned"

    await incidents_col.update_one(
        {"id": incident_id},
        {
            "$set": set_dict,
            "$push": {"timeline": timeline_entry}
        }
    )

    updated_inc = await incidents_col.find_one({"id": incident_id})
    clean_inc = sanitize_doc(updated_inc)

    await log_audit(data.actor, "AI_REVIEW", inc["ref"], f"Recommendation {data.review}")
    await manager.broadcast({"type": "INCIDENT_UPDATED", "data": clean_inc})
    return clean_inc

# --- NOTIFICATIONS ENDPOINTS ---

@app.post("/api/notifications/{notif_id}/read")
async def mark_notification_read(notif_id: str):
    await notifications_col.update_one({"id": notif_id}, {"$set": {"read": True}})
    await manager.broadcast({"type": "NOTIFICATION_READ", "id": notif_id})
    return {"status": "success"}

@app.post("/api/notifications/read-all")
async def mark_all_notifications_read(user_id: Optional[str] = None):
    query = {"userId": user_id} if user_id else {}
    await notifications_col.update_many(query, {"$set": {"read": True}})
    await manager.broadcast({"type": "NOTIFICATIONS_ALL_READ", "userId": user_id})
    return {"status": "success"}

# --- SLA ENDPOINTS ---

@app.put("/api/sla")
async def update_sla_rules(rules: List[SlaRuleModel], actor: str = Query("Administrator")):
    for r in rules:
        await sla_col.update_one(
            {"priority": r.priority},
            {"$set": r.dict()},
            upsert=True
        )
    await log_audit(actor, "UPDATE_SLA", "sla_rules", "SLA policy updated")
    fresh_sla = await sla_col.find({}).to_list(50)
    clean_sla = [sanitize_doc(s) for s in fresh_sla]
    await manager.broadcast({"type": "SLA_UPDATED", "data": clean_sla})
    return clean_sla

# --- USER MANAGEMENT ---

@app.post("/api/users")
async def create_user(u: UserModel, actor: str = Query("Administrator")):
    existing = await users_col.find_one({"email": u.email})
    if existing:
        raise HTTPException(status_code=400, detail="User with this email already exists")
    user_dict = u.dict()
    if not user_dict.get("id"):
        user_dict["id"] = generate_uid("u")
    await users_col.insert_one(user_dict)
    clean_user = sanitize_doc(user_dict)
    await log_audit(actor, "CREATE_USER", u.name, f"Role: {u.role}")
    await manager.broadcast({"type": "USER_CREATED", "data": clean_user})
    return clean_user

@app.patch("/api/users/{user_id}/toggle-active")
async def toggle_user_active(user_id: str, actor: str = Query("Administrator")):
    user = await users_col.find_one({"id": user_id})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    new_active = not user.get("active", True)
    await users_col.update_one({"id": user_id}, {"$set": {"active": new_active}})
    user["active"] = new_active
    clean_user = sanitize_doc(user)
    await log_audit(actor, "TOGGLE_USER_STATUS", user["name"], f"Active status set to {new_active}")
    await manager.broadcast({"type": "USER_UPDATED", "data": clean_user})
    return clean_user
