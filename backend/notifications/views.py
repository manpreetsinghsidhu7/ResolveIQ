from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.db.models import Q, Count
from django.utils import timezone

from accounts.utils import login_required_api, admin_required_api, parse_json
from complaints.models import Complaint, Feedback
from complaints.services import log_complaint_activity, serialize_complaint
from .models import Notification


def serialize_notification(n):
    return {
        'id': n.id,
        'notification_type': n.notification_type,
        'title': n.title,
        'message': n.message,
        'is_read': n.is_read,
        'created_at': n.created_at.isoformat(),
        'complaint_id': n.complaint_id,
        'complaint_ref': n.complaint.reference_number if n.complaint else None,
        'incident_id': n.incident_id,
    }


@login_required_api
@require_http_methods(["GET"])
def notification_list_view(request):
    qs = Notification.objects.filter(user=request.user).order_by('-created_at')
    unread_only = request.GET.get('unread') == 'true'
    if unread_only:
        qs = qs.filter(is_read=False)

    notifications = [serialize_notification(n) for n in qs[:50]]
    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()

    return JsonResponse({
        'notifications': notifications,
        'unread_count': unread_count,
    })


@login_required_api
@require_http_methods(["POST"])
def notification_mark_read_view(request, notification_id):
    try:
        n = Notification.objects.get(id=notification_id, user=request.user)
        n.is_read = True
        n.save()
    except Notification.DoesNotExist:
        return JsonResponse({'error': 'Notification not found.'}, status=404)
    return JsonResponse({'message': 'Marked as read.'})


@login_required_api
@require_http_methods(["POST"])
def notification_mark_all_read_view(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return JsonResponse({'message': 'All notifications marked as read.'})


# Resolution verification views
@login_required_api
@require_http_methods(["POST"])
def complaint_verify_resolution_view(request, identifier):
    """User confirms (or rejects) a resolved complaint's resolution."""
    from complaints.views import get_complaint_or_404
    complaint, err = get_complaint_or_404(identifier, request.user)
    if err:
        return err

    if complaint.user_id != request.user.id:
        return JsonResponse({'error': 'Only the complaint owner can verify its resolution.'}, status=403)

    if complaint.status != 'resolved':
        return JsonResponse({'error': 'Resolution can only be verified for complaints in "Resolved" status.'}, status=400)

    data = parse_json(request) or {}
    action = data.get('action', '').lower()   # 'confirm' or 'reject'

    if action not in ('confirm', 'reject'):
        return JsonResponse({'error': "action must be 'confirm' or 'reject'."}, status=400)

    with transaction.atomic():
        if action == 'confirm':
            complaint.status = 'closed'
            complaint.resolution_verified = True
            complaint.save()

            log_complaint_activity(
                complaint=complaint, actor=request.user,
                action='Resolution Confirmed',
                description=f"User confirmed that the issue is resolved. Complaint closed."
            )

            Notification.objects.create(
                user=complaint.user, complaint=complaint,
                notification_type='verification',
                title=f"Complaint Closed: {complaint.reference_number}",
                message=f"You confirmed resolution for '{complaint.title}'. Complaint is now closed."
            )

        elif action == 'reject':
            reason = data.get('reason', '').strip()
            if not reason:
                return JsonResponse({'error': 'Please provide a reason for rejecting the resolution.'}, status=400)

            complaint.status = 'reopened'
            complaint.resolution_rejected_reason = reason
            complaint.reopened_reason = reason
            complaint.resolution_verified = False
            complaint.resolved_at = None
            complaint.save()

            log_complaint_activity(
                complaint=complaint, actor=request.user,
                action='Resolution Rejected – Reopened',
                description=f"User rejected resolution and requested reopening. Reason: {reason}"
            )

            Notification.objects.create(
                user=complaint.user, complaint=complaint,
                notification_type='verification',
                title=f"Complaint Reopened: {complaint.reference_number}",
                message=f"You rejected the resolution for '{complaint.title}'. Complaint has been reopened."
            )

    return JsonResponse({
        'message': 'Verification submitted.',
        'complaint': serialize_complaint(complaint, include_details=True)
    })


@login_required_api
@require_http_methods(["POST"])
def complaint_feedback_view(request, identifier):
    """User submits 1–5 star feedback for a closed complaint."""
    from complaints.views import get_complaint_or_404
    complaint, err = get_complaint_or_404(identifier, request.user)
    if err:
        return err

    if complaint.user_id != request.user.id:
        return JsonResponse({'error': 'Only the complaint owner can submit feedback.'}, status=403)

    if complaint.status not in ['closed', 'resolved']:
        return JsonResponse({'error': 'Feedback can only be submitted for resolved or closed complaints.'}, status=400)

    if hasattr(complaint, 'feedback'):
        return JsonResponse({'error': 'Feedback has already been submitted for this complaint.'}, status=400)

    data = parse_json(request) or {}
    try:
        rating = int(data.get('rating', 0))
    except (ValueError, TypeError):
        rating = 0

    if rating < 1 or rating > 5:
        return JsonResponse({'error': 'Rating must be an integer between 1 and 5.'}, status=400)

    with transaction.atomic():
        fb = Feedback.objects.create(
            complaint=complaint,
            user=request.user,
            rating=rating,
            comments=data.get('comments', '').strip()
        )
        log_complaint_activity(
            complaint=complaint, actor=request.user,
            action='Feedback Submitted',
            description=f"User rated resolution {rating}/5. Comments: {fb.comments or 'None.'}"
        )

    return JsonResponse({'message': 'Feedback submitted. Thank you!', 'rating': rating})


# Analytics endpoints
@admin_required_api
@require_http_methods(["GET"])
def analytics_overview_view(request):
    """Return summary statistics for the admin dashboard."""
    from complaints.models import Complaint
    now = timezone.now()

    total = Complaint.objects.count()
    pending = Complaint.objects.filter(status__in=['submitted', 'under_review']).count()
    in_progress = Complaint.objects.filter(status='in_progress').count()
    resolved = Complaint.objects.filter(status__in=['resolved', 'closed']).count()
    cancelled = Complaint.objects.filter(status='cancelled').count()
    reopened = Complaint.objects.filter(status='reopened').count()
    overdue = Complaint.objects.filter(
        sla_deadline__lt=now
    ).exclude(status__in=['resolved', 'closed', 'cancelled', 'rejected']).count()
    critical = Complaint.objects.filter(priority='critical').exclude(
        status__in=['resolved', 'closed', 'cancelled', 'rejected']
    ).count()

    # By category
    by_category = list(
        Complaint.objects.values('category__name').annotate(count=Count('id')).order_by('-count')[:8]
    )

    # By status
    by_status = list(
        Complaint.objects.values('status').annotate(count=Count('id')).order_by('-count')
    )

    # Monthly trend (last 6 months)
    from django.db.models.functions import TruncMonth
    monthly = list(
        Complaint.objects.annotate(month=TruncMonth('created_at'))
        .values('month').annotate(count=Count('id')).order_by('month')
        .filter(created_at__gte=now - timezone.timedelta(days=180))
    )
    monthly_data = [
        {'month': m['month'].strftime('%Y-%m'), 'count': m['count']} for m in monthly
    ]

    # By priority
    by_priority = list(
        Complaint.objects.values('priority').annotate(count=Count('id')).order_by('-count')
    )

    # Recurring problems: top categories, locations
    top_categories = by_category[:5]
    top_locations = list(
        Complaint.objects.exclude(location='').values('location').annotate(count=Count('id')).order_by('-count')[:5]
    )

    # Resolution time stats
    resolved_qs = Complaint.objects.filter(resolved_at__isnull=False)
    if resolved_qs.exists():
        import statistics
        times = []
        for c in resolved_qs:
            delta = (c.resolved_at - c.created_at).total_seconds() / 3600
            times.append(round(delta, 2))
        avg_resolution_hrs = round(statistics.mean(times), 1) if times else 0
    else:
        avg_resolution_hrs = 0

    # Avg feedback rating
    all_feedback = Feedback.objects.all()
    avg_rating = round(sum(f.rating for f in all_feedback) / max(len(all_feedback), 1), 1) if all_feedback else 0

    from incidents.models import Incident
    incidents_count = Incident.objects.count()
    active_incidents = Incident.objects.exclude(status='resolved').count()

    return JsonResponse({
        'summary': {
            'total': total,
            'pending': pending,
            'in_progress': in_progress,
            'resolved': resolved,
            'cancelled': cancelled,
            'reopened': reopened,
            'overdue': overdue,
            'critical': critical,
            'incidents': incidents_count,
            'active_incidents': active_incidents,
            'avg_resolution_hours': avg_resolution_hrs,
            'avg_feedback_rating': avg_rating,
        },
        'by_category': [{'name': x['category__name'], 'count': x['count']} for x in by_category],
        'by_status': by_status,
        'by_priority': by_priority,
        'monthly_trend': monthly_data,
        'recurring_problems': {
            'top_categories': top_categories,
            'top_locations': top_locations,
        }
    })


@login_required_api
@require_http_methods(["GET"])
def user_dashboard_view(request):
    """Return personalized stats for a regular user's dashboard."""
    user = request.user
    qs = Complaint.objects.filter(user=user)

    total = qs.count()
    pending = qs.filter(status__in=['submitted', 'under_review']).count()
    in_progress = qs.filter(status__in=['assigned', 'in_progress', 'reopened']).count()
    resolved = qs.filter(status__in=['resolved', 'closed']).count()
    overdue = qs.filter(
        sla_deadline__lt=timezone.now()
    ).exclude(status__in=['resolved', 'closed', 'cancelled', 'rejected']).count()

    recent = qs.select_related('category', 'assigned_to').order_by('-updated_at')[:5]
    unread_notifications = Notification.objects.filter(user=user, is_read=False).count()

    # Recent activity from all user's complaints
    from complaints.models import ComplaintActivity
    recent_activity = ComplaintActivity.objects.filter(
        complaint__user=user
    ).select_related('actor', 'complaint').order_by('-timestamp')[:8]

    activities = [{
        'id': a.id,
        'complaint_ref': a.complaint.reference_number,
        'complaint_title': a.complaint.title,
        'action': a.action,
        'description': a.description,
        'actor_name': a.actor.get_full_name() or a.actor.username if a.actor else 'System',
        'timestamp': a.timestamp.isoformat(),
    } for a in recent_activity]

    from complaints.services import serialize_complaint
    return JsonResponse({
        'summary': {
            'total': total,
            'pending': pending,
            'in_progress': in_progress,
            'resolved': resolved,
            'overdue': overdue,
        },
        'recent_complaints': [serialize_complaint(c) for c in recent],
        'recent_activity': activities,
        'unread_notifications': unread_notifications,
    })
