from models.audit_log import AuditLog
import json

def log_action(db_session, user: str, action: str, record_id: str, old_value: dict=None, new_value: dict=None):
    """
    Log an action to the audit trail.
    """
    log_entry = AuditLog(
        user=user,
        action=action,
        record_id=record_id,
        old_value=json.dumps(old_value) if old_value else None,
        new_value=json.dumps(new_value) if new_value else None
    )
    db_session.add(log_entry)
