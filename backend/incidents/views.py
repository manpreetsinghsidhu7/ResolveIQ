from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.db.models import Q
from django.core.paginator import Paginator, EmptyPage
from django.utils import timezone

from .models import Incident
from .services import serialize_incident
from complaints.models import Complaint
from complaints.services import log_complaint_activity
from accounts.utils import login_required_api, admin_required_api, parse_json
from notifications.models import Notification


def _is_admin(user):
    return user.is_staff or user.is_superuser or (hasattr(user, 'profile') and user.profile.role == 'admin')


@login_required_api
@require_http_methods(["GET", "POST"])
def incident_list_create_view(request):
    if request.method == "POST":
        if not _is_admin(request.user):
            return JsonResponse({'error': 'Administrator access required.'}, status=403)

        data = parse_json(request)
        if not data:
            return JsonResponse({'error': 'Invalid JSON payload.'}, status=400)

        title = data.get('title', '').strip()
        description = data.get('description', '').strip()
        location = data.get('location', '').strip()
        category_id = data.get('category_id') or data.get('category')
        severity = data.get('severity', 'high')

        errors = {}
        if not title:
            errors['title'] = 'Title is required.'
        if not description:
            errors['description'] = 'Description is required.'
        if not location:
            errors['location'] = 'Location is required.'

        from complaints.models import Category
        try:
            category = Category.objects.get(id=category_id)
        except (Category.DoesNotExist, ValueError, TypeError):
            errors['category'] = 'Please select a valid category.'
            category = None

        if errors:
            return JsonResponse({'error': 'Validation failed.', 'errors': errors}, status=400)

        with transaction.atomic():
            incident = Incident.objects.create(
                title=title,
                description=description,
                location=location,
                category=category,
                severity=severity,
                created_by=request.user,
            )

            # Optionally link provided complaint IDs immediately
            complaint_ids = data.get('complaint_ids', [])
            if complaint_ids:
                Complaint.objects.filter(id__in=complaint_ids).update(incident=incident)

        return JsonResponse({
            'message': 'Incident created.',
            'incident': serialize_incident(incident, include_complaints=True)
        }, status=201)

    # GET — list incidents
    qs = Incident.objects.select_related('category', 'created_by')

    search = request.GET.get('search', '').strip()
    if search:
        qs = qs.filter(
            Q(incident_number__icontains=search) |
            Q(title__icontains=search) |
            Q(description__icontains=search) |
            Q(location__icontains=search)
        )

    status_filter = request.GET.get('status')
    if status_filter:
        qs = qs.filter(status=status_filter)

    severity_filter = request.GET.get('severity')
    if severity_filter:
        qs = qs.filter(severity=severity_filter)

    try:
        page = int(request.GET.get('page', 1))
        page_size = min(int(request.GET.get('page_size', 10)), 50)
    except ValueError:
        page, page_size = 1, 10

    paginator = Paginator(qs, page_size)
    try:
        page_obj = paginator.page(page)
    except EmptyPage:
        page_obj = paginator.page(max(paginator.num_pages, 1))

    return JsonResponse({
        'incidents': [serialize_incident(i) for i in page_obj],
        'pagination': {
            'total_count': paginator.count,
            'num_pages': paginator.num_pages,
            'current_page': page_obj.number,
            'has_next': page_obj.has_next(),
            'has_previous': page_obj.has_previous(),
        }
    })


@login_required_api
@require_http_methods(["GET"])
def incident_detail_view(request, identifier):
    try:
        if str(identifier).isdigit():
            incident = Incident.objects.select_related('category', 'created_by').get(id=int(identifier))
        else:
            incident = Incident.objects.select_related('category', 'created_by').get(incident_number__iexact=identifier)
    except Incident.DoesNotExist:
        return JsonResponse({'error': 'Incident not found.'}, status=404)

    return JsonResponse({'incident': serialize_incident(incident, include_complaints=True)})


@admin_required_api
@require_http_methods(["POST"])
def incident_update_view(request, incident_id):
    try:
        incident = Incident.objects.get(id=incident_id)
    except Incident.DoesNotExist:
        return JsonResponse({'error': 'Incident not found.'}, status=404)

    data = parse_json(request)
    if not data:
        return JsonResponse({'error': 'Invalid payload.'}, status=400)

    with transaction.atomic():
        if 'title' in data:
            incident.title = data['title'].strip()
        if 'description' in data:
            incident.description = data['description'].strip()
        if 'location' in data:
            incident.location = data['location'].strip()
        if 'status' in data:
            incident.status = data['status']
            if data['status'] == 'resolved' and not incident.resolved_at:
                incident.resolved_at = timezone.now()
        if 'severity' in data:
            incident.severity = data['severity']
        if 'root_cause' in data:
            incident.root_cause = data['root_cause'].strip()
        if 'preventive_action' in data:
            incident.preventive_action = data['preventive_action'].strip()

        incident.save()

    return JsonResponse({
        'message': 'Incident updated.',
        'incident': serialize_incident(incident, include_complaints=True)
    })


@admin_required_api
@require_http_methods(["POST"])
def incident_link_complaint_view(request, incident_id):
    try:
        incident = Incident.objects.get(id=incident_id)
    except Incident.DoesNotExist:
        return JsonResponse({'error': 'Incident not found.'}, status=404)

    data = parse_json(request)
    if not data or 'complaint_id' not in data:
        return JsonResponse({'error': 'complaint_id is required.'}, status=400)

    complaint_id = data['complaint_id']
    action = data.get('action', 'link')   # 'link' or 'unlink'

    try:
        complaint = Complaint.objects.get(id=complaint_id)
    except Complaint.DoesNotExist:
        return JsonResponse({'error': 'Complaint not found.'}, status=404)

    with transaction.atomic():
        if action == 'unlink':
            complaint.incident = None
            complaint.save()
            log_complaint_activity(
                complaint=complaint, actor=request.user,
                action='Unlinked from Incident',
                description=f"Removed from incident {incident.incident_number}."
            )
            msg = f"Complaint {complaint.reference_number} unlinked from incident."
        else:
            complaint.incident = incident
            complaint.save()
            log_complaint_activity(
                complaint=complaint, actor=request.user,
                action='Linked to Incident',
                description=f"Linked to incident {incident.incident_number}: {incident.title}"
            )
            msg = f"Complaint {complaint.reference_number} linked to incident."

    return JsonResponse({
        'message': msg,
        'incident': serialize_incident(incident, include_complaints=True)
    })


@login_required_api
@require_http_methods(["GET"])
def incident_suggest_view(request, incident_id):
    """Suggest unlinked complaints that may be related to this incident."""
    try:
        incident = Incident.objects.select_related('category').get(id=incident_id)
    except Incident.DoesNotExist:
        return JsonResponse({'error': 'Incident not found.'}, status=404)

    # Build candidate query: same category or location overlap or status is not resolved/closed
    loc_parts = [p.strip() for p in incident.location.replace(',', ' ').split() if len(p.strip()) > 2]
    loc_q = Q()
    for part in loc_parts:
        loc_q |= Q(location__icontains=part)

    candidates = Complaint.objects.filter(
        Q(category=incident.category) | loc_q
    ).exclude(
        incident=incident
    ).exclude(
        status__in=['cancelled', 'closed', 'rejected']
    ).select_related('category', 'user')[:15]

    suggestions = []
    for cand in candidates:
        reasons = []
        if cand.category_id == incident.category_id:
            reasons.append("Same Category")
        if any(p.lower() in cand.location.lower() for p in loc_parts if p):
            reasons.append("Similar Location")
        if reasons:
            suggestions.append({
                'id': cand.id,
                'reference_number': cand.reference_number,
                'title': cand.title,
                'location': cand.location,
                'status': cand.status,
                'priority': cand.priority,
                'created_at': cand.created_at.isoformat(),
                'match_reasons': reasons,
                'already_linked': cand.incident_id is not None,
            })

    return JsonResponse({'suggestions': suggestions})
