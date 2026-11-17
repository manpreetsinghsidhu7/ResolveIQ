from django.utils import timezone
from .models import Complaint, ComplaintActivity, Category, Feedback
from accounts.utils import serialize_user


def serialize_category(category):
    return {
        'id': category.id,
        'name': category.name,
        'slug': category.slug,
        'description': category.description,
        'default_priority': category.default_priority,
        'icon': category.icon,
        'is_active': category.is_active,
    }


def serialize_activity(activity):
    return {
        'id': activity.id,
        'action': activity.action,
        'description': activity.description,
        'actor_name': activity.actor.get_full_name() or activity.actor.username if activity.actor else 'System',
        'actor_role': getattr(activity.actor.profile, 'role', 'user') if activity.actor and hasattr(activity.actor, 'profile') else 'system',
        'timestamp': activity.timestamp.isoformat(),
    }


def serialize_complaint(complaint, include_details=False):
    data = {
        'id': complaint.id,
        'reference_number': complaint.reference_number,
        'title': complaint.title,
        'description': complaint.description,
        'category': serialize_category(complaint.category),
        'location': complaint.location,
        'severity': complaint.severity,
        'priority': complaint.priority,
        'priority_override_reason': complaint.priority_override_reason,
        'status': complaint.status,
        'user': {
            'id': complaint.user.id,
            'username': complaint.user.username,
            'full_name': complaint.user.get_full_name() or complaint.user.username,
            'email': complaint.user.email,
            'department': getattr(complaint.user.profile, 'department', '') if hasattr(complaint.user, 'profile') else '',
        },
        'assigned_to': serialize_user(complaint.assigned_to) if complaint.assigned_to else None,
        'is_overdue': complaint.is_overdue,
        'sla_deadline': complaint.sla_deadline.isoformat() if complaint.sla_deadline else None,
        'time_remaining_seconds': complaint.time_remaining_seconds,
        'created_at': complaint.created_at.isoformat(),
        'updated_at': complaint.updated_at.isoformat(),
        'resolved_at': complaint.resolved_at.isoformat() if complaint.resolved_at else None,
        'resolution_verified': complaint.resolution_verified,
        'has_image': bool(complaint.supporting_image),
        'image_url': complaint.supporting_image.url if complaint.supporting_image else None,
        'has_attachment': bool(complaint.supporting_attachment),
        'attachment_url': complaint.supporting_attachment.url if complaint.supporting_attachment else None,
        'incident_id': complaint.incident.id if complaint.incident else None,
        'incident_number': complaint.incident.incident_number if complaint.incident else None,
        'incident_title': complaint.incident.title if complaint.incident else None,
    }

    if include_details:
        data['root_cause'] = complaint.root_cause
        data['resolution_notes'] = complaint.resolution_notes
        data['resolution_rejected_reason'] = complaint.resolution_rejected_reason
        data['reopened_reason'] = complaint.reopened_reason
        data['cancellation_reason'] = complaint.cancellation_reason
        data['rejection_reason'] = complaint.rejection_reason
        data['activities'] = [serialize_activity(a) for a in complaint.activities.all()]
        data['feedback'] = {
            'rating': complaint.feedback.rating,
            'comments': complaint.feedback.comments,
            'created_at': complaint.feedback.created_at.isoformat(),
        } if hasattr(complaint, 'feedback') else None

    return data


def log_complaint_activity(complaint, actor, action, description):
    """Safely log an activity event to the complaint's history."""
    return ComplaintActivity.objects.create(
        complaint=complaint,
        actor=actor,
        action=action,
        description=description,
    )
