from .models import Incident
from complaints.models import Complaint
from accounts.utils import serialize_user


def serialize_incident(incident, include_complaints=False):
    complaints_qs = incident.complaints.select_related('user', 'category')
    data = {
        'id': incident.id,
        'incident_number': incident.incident_number,
        'title': incident.title,
        'description': incident.description,
        'location': incident.location,
        'category': {
            'id': incident.category.id,
            'name': incident.category.name,
        },
        'status': incident.status,
        'severity': incident.severity,
        'root_cause': incident.root_cause,
        'preventive_action': incident.preventive_action,
        'created_by': serialize_user(incident.created_by),
        'created_at': incident.created_at.isoformat(),
        'updated_at': incident.updated_at.isoformat(),
        'resolved_at': incident.resolved_at.isoformat() if incident.resolved_at else None,
        'complaints_count': complaints_qs.count(),
    }

    if include_complaints:
        data['complaints'] = [{
            'id': c.id,
            'reference_number': c.reference_number,
            'title': c.title,
            'status': c.status,
            'priority': c.priority,
            'severity': c.severity,
            'location': c.location,
            'user_name': c.user.get_full_name() or c.user.username,
            'created_at': c.created_at.isoformat(),
        } for c in complaints_qs]

    return data
