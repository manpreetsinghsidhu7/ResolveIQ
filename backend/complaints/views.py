from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.db.models import Q, Count
from django.core.paginator import Paginator, EmptyPage
from django.utils import timezone
from datetime import datetime, timedelta
import os

from .models import Category, Complaint, ComplaintActivity, Feedback
from .services import serialize_category, serialize_complaint, serialize_activity, log_complaint_activity
from accounts.utils import login_required_api, admin_required_api, parse_json, serialize_user
from notifications.models import Notification
from django.contrib.auth.models import User


ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp', '.gif'}
ALLOWED_ATTACHMENT_EXTENSIONS = {'.pdf', '.docx', '.txt', '.zip', '.png', '.jpg', '.jpeg', '.csv', '.xlsx'}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5 MB


def validate_uploaded_file(file, allowed_extensions, max_size=MAX_FILE_SIZE):
    if not file:
        return None
    ext = os.path.splitext(file.name)[1].lower()
    if ext not in allowed_extensions:
        return f"File format '{ext}' is not supported. Allowed: {', '.join(sorted(allowed_extensions))}."
    if file.size > max_size:
        return f"File size ({file.size / (1024*1024):.1f}MB) exceeds maximum allowed size (5MB)."
    return None


@require_http_methods(["GET", "POST"])
def categories_view(request):
    if request.method == "GET":
        cats = Category.objects.all().order_by('name')
        if not (request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser)):
            cats = cats.filter(is_active=True)
        return JsonResponse({'categories': [serialize_category(c) for c in cats]})

    # POST is admin only
    if not (request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser)):
        return JsonResponse({'error': 'Admin access required.'}, status=403)

    data = parse_json(request)
    if not data or not data.get('name'):
        return JsonResponse({'error': 'Category name is required.'}, status=400)

    name = data['name'].strip()
    if Category.objects.filter(name__iexact=name).exists():
        return JsonResponse({'error': 'A category with this name already exists.'}, status=400)

    cat = Category.objects.create(
        name=name,
        description=data.get('description', '').strip(),
        default_priority=data.get('default_priority', 'medium'),
        icon=data.get('icon', 'tag'),
        is_active=data.get('is_active', True)
    )
    return JsonResponse({'message': 'Category created.', 'category': serialize_category(cat)}, status=201)


@login_required_api
@require_http_methods(["GET", "POST"])
def complaint_list_create_view(request):
    user = request.user
    is_admin = user.is_staff or user.is_superuser or (hasattr(user, 'profile') and user.profile.role == 'admin')

    if request.method == "POST":
        # Handle form submission (may be multipart or application/json)
        is_multipart = request.content_type.startswith('multipart/form-data')
        if is_multipart:
            data = request.POST
        else:
            data = parse_json(request) or {}

        title = data.get('title', '').strip()
        description = data.get('description', '').strip()
        category_id = data.get('category') or data.get('category_id')
        location = data.get('location', '').strip()
        severity = data.get('severity', 'medium').lower()

        errors = {}
        if not title:
            errors['title'] = 'Title is required.'
        elif len(title) < 5:
            errors['title'] = 'Title must be at least 5 characters.'

        if not description:
            errors['description'] = 'Description is required.'
        elif len(description) < 10:
            errors['description'] = 'Description must be at least 10 characters.'

        if not location:
            errors['location'] = 'Location is required.'

        try:
            category = Category.objects.get(id=category_id, is_active=True)
        except (Category.DoesNotExist, ValueError, TypeError):
            errors['category'] = 'Please select a valid active category.'
            category = None

        if severity not in ['low', 'medium', 'high', 'critical']:
            severity = 'medium'

        # File validation
        supporting_image = request.FILES.get('supporting_image')
        supporting_attachment = request.FILES.get('supporting_attachment')

        if supporting_image:
            err = validate_uploaded_file(supporting_image, ALLOWED_IMAGE_EXTENSIONS)
            if err:
                errors['supporting_image'] = err

        if supporting_attachment:
            err = validate_uploaded_file(supporting_attachment, ALLOWED_ATTACHMENT_EXTENSIONS)
            if err:
                errors['supporting_attachment'] = err

        if errors:
            return JsonResponse({'error': 'Validation failed.', 'errors': errors}, status=400)

        with transaction.atomic():
            complaint = Complaint(
                user=user,
                title=title,
                description=description,
                category=category,
                location=location,
                severity=severity,
                supporting_image=supporting_image,
                supporting_attachment=supporting_attachment,
            )
            complaint.save()

            log_complaint_activity(
                complaint=complaint,
                actor=user,
                action='Submitted',
                description=f"Complaint submitted by {user.get_full_name() or user.username} with severity '{severity.capitalize()}' and priority '{complaint.priority.capitalize()}'."
            )

            # Create notification for admins
            Notification.objects.create(
                user=user,
                complaint=complaint,
                notification_type='general',
                title=f"Request Submitted: {complaint.reference_number}",
                message=f"Your complaint '{complaint.title}' has been registered with reference ID {complaint.reference_number}."
            )

        return JsonResponse({
            'message': 'Complaint submitted successfully.',
            'complaint': serialize_complaint(complaint, include_details=True)
        }, status=201)

    # GET: List complaints
    qs = Complaint.objects.select_related('user', 'user__profile', 'category', 'assigned_to', 'assigned_to__profile', 'incident')

    # Object-level authorization
    scope = request.GET.get('scope', '').strip()
    if not is_admin or scope == 'my':
        qs = qs.filter(user=user)

    # Search
    search = request.GET.get('search', '').strip()
    if search:
        qs = qs.filter(
            Q(reference_number__icontains=search) |
            Q(title__icontains=search) |
            Q(description__icontains=search) |
            Q(location__icontains=search)
        )

    # Filters
    category_id = request.GET.get('category')
    if category_id:
        qs = qs.filter(category_id=category_id)

    status_filter = request.GET.get('status')
    if status_filter:
        qs = qs.filter(status=status_filter)

    priority_filter = request.GET.get('priority')
    if priority_filter:
        qs = qs.filter(priority=priority_filter)

    severity_filter = request.GET.get('severity')
    if severity_filter:
        qs = qs.filter(severity=severity_filter)

    overdue_filter = request.GET.get('overdue')
    if overdue_filter == 'true':
        now = timezone.now()
        qs = qs.filter(
            sla_deadline__lt=now
        ).exclude(status__in=['resolved', 'closed', 'cancelled', 'rejected'])

    # Sorting
    sort_by = request.GET.get('sort_by', '-created_at')
    allowed_sorts = ['created_at', '-created_at', 'priority', '-priority', 'status', 'reference_number', 'sla_deadline']
    if sort_by in allowed_sorts:
        qs = qs.order_by(sort_by)
    else:
        qs = qs.order_by('-created_at')

    # Pagination
    try:
        page = int(request.GET.get('page', 1))
        page_size = min(int(request.GET.get('page_size', 10)), 50)
    except ValueError:
        page = 1
        page_size = 10

    paginator = Paginator(qs, page_size)
    try:
        page_obj = paginator.page(page)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages if paginator.num_pages > 0 else 1)

    return JsonResponse({
        'complaints': [serialize_complaint(c) for c in page_obj],
        'pagination': {
            'total_count': paginator.count,
            'num_pages': paginator.num_pages,
            'current_page': page_obj.number,
            'has_next': page_obj.has_next(),
            'has_previous': page_obj.has_previous(),
            'page_size': page_size,
        }
    })


def get_complaint_or_404(identifier, user, require_admin=False):
    """Retrieve complaint by ID or reference_number and check authorization."""
    qs = Complaint.objects.select_related('user', 'user__profile', 'category', 'assigned_to', 'assigned_to__profile', 'incident')
    try:
        if str(identifier).isdigit():
            complaint = qs.get(id=int(identifier))
        else:
            complaint = qs.get(reference_number__iexact=identifier)
    except Complaint.DoesNotExist:
        return None, JsonResponse({'error': 'Complaint not found.'}, status=404)

    is_admin = user.is_staff or user.is_superuser or (hasattr(user, 'profile') and user.profile.role == 'admin')

    if require_admin and not is_admin:
        return None, JsonResponse({'error': 'Administrator access required.'}, status=403)

    if not is_admin and complaint.user_id != user.id:
        return None, JsonResponse({'error': 'You do not have permission to access this complaint.'}, status=403)

    return complaint, None


@login_required_api
@require_http_methods(["GET"])
def complaint_detail_view(request, identifier):
    complaint, err_resp = get_complaint_or_404(identifier, request.user)
    if err_resp:
        return err_resp

    return JsonResponse({'complaint': serialize_complaint(complaint, include_details=True)})


@login_required_api
@require_http_methods(["POST"])
def complaint_update_status_view(request, identifier):
    """Admin / Staff status update endpoint."""
    user = request.user
    complaint, err_resp = get_complaint_or_404(identifier, user, require_admin=True)
    if err_resp:
        return err_resp

    data = parse_json(request)
    if not data or 'status' not in data:
        return JsonResponse({'error': 'Status is required.'}, status=400)

    new_status = data['status'].strip().lower()
    valid_statuses = dict(Complaint.STATUS_CHOICES)
    if new_status not in valid_statuses:
        return JsonResponse({'error': f"Invalid status '{new_status}'."}, status=400)

    old_status = complaint.status
    if old_status == new_status:
        return JsonResponse({'error': f"Complaint is already in '{old_status}' status."}, status=400)

    # Status transition rules
    notes = data.get('notes', '').strip()
    root_cause = data.get('root_cause', '').strip()
    resolution_notes = data.get('resolution_notes', '').strip()
    rejection_reason = data.get('rejection_reason', '').strip()

    with transaction.atomic():
        complaint.status = new_status

        if new_status == 'resolved':
            complaint.resolved_at = timezone.now()
            if root_cause:
                complaint.root_cause = root_cause
            if resolution_notes:
                complaint.resolution_notes = resolution_notes
            desc = f"Complaint marked as Resolved by {user.get_full_name() or user.username}."
            if resolution_notes:
                desc += f" Resolution: {resolution_notes}"
            if root_cause:
                desc += f" Root Cause: {root_cause}"
        elif new_status == 'rejected':
            if rejection_reason:
                complaint.rejection_reason = rejection_reason
            desc = f"Complaint rejected by {user.get_full_name() or user.username}. Reason: {rejection_reason or notes or 'No reason provided.'}"
        elif new_status == 'closed':
            desc = f"Complaint closed by {user.get_full_name() or user.username}."
            if notes:
                desc += f" Note: {notes}"
        else:
            desc = f"Status changed from {old_status.replace('_', ' ').capitalize()} to {new_status.replace('_', ' ').capitalize()} by {user.get_full_name() or user.username}."
            if notes:
                desc += f" Note: {notes}"

        complaint.save()

        log_complaint_activity(
            complaint=complaint,
            actor=user,
            action=f"Status: {new_status.replace('_', ' ').capitalize()}",
            description=desc
        )

        # Notify the complaint owner
        Notification.objects.create(
            user=complaint.user,
            complaint=complaint,
            notification_type='status_change',
            title=f"Status Updated: {complaint.reference_number}",
            message=f"Your complaint '{complaint.title}' status was updated to '{new_status.replace('_', ' ').capitalize()}'."
        )

    return JsonResponse({
        'message': f"Status updated to '{new_status}'.",
        'complaint': serialize_complaint(complaint, include_details=True)
    })


@admin_required_api
@require_http_methods(["POST"])
def complaint_assign_view(request, identifier):
    """Admin assigns complaint to a staff member."""
    complaint, err_resp = get_complaint_or_404(identifier, request.user, require_admin=True)
    if err_resp:
        return err_resp

    data = parse_json(request)
    staff_id = data.get('staff_id') if data else None

    with transaction.atomic():
        if staff_id:
            try:
                assigned_user = User.objects.get(id=staff_id)
            except User.DoesNotExist:
                return JsonResponse({'error': 'Assigned staff user not found.'}, status=404)

            complaint.assigned_to = assigned_user
            if complaint.status in ['submitted', 'under_review']:
                complaint.status = 'assigned'
            complaint.save()

            log_complaint_activity(
                complaint=complaint,
                actor=request.user,
                action='Assigned Staff',
                description=f"Assigned to {assigned_user.get_full_name() or assigned_user.username} by {request.user.get_full_name() or request.user.username}."
            )

            # Notify assignee
            Notification.objects.create(
                user=assigned_user,
                complaint=complaint,
                notification_type='assignment',
                title=f"New Assignment: {complaint.reference_number}",
                message=f"You have been assigned to handle '{complaint.title}' ({complaint.reference_number})."
            )
        else:
            prev = complaint.assigned_to
            complaint.assigned_to = None
            complaint.save()

            log_complaint_activity(
                complaint=complaint,
                actor=request.user,
                action='Unassigned',
                description=f"Assignment removed from {prev.username if prev else 'None'}."
            )

    return JsonResponse({
        'message': 'Assignment updated successfully.',
        'complaint': serialize_complaint(complaint, include_details=True)
    })


@admin_required_api
@require_http_methods(["POST"])
def complaint_override_priority_view(request, identifier):
    """Admin manually overrides complaint priority with justification."""
    complaint, err_resp = get_complaint_or_404(identifier, request.user, require_admin=True)
    if err_resp:
        return err_resp

    data = parse_json(request)
    if not data or 'priority' not in data:
        return JsonResponse({'error': 'New priority is required.'}, status=400)

    new_priority = data['priority'].lower()
    reason = data.get('reason', '').strip()

    if new_priority not in ['low', 'medium', 'high', 'critical']:
        return JsonResponse({'error': 'Invalid priority level.'}, status=400)

    if not reason:
        return JsonResponse({'error': 'A justification reason is required for administrative priority override.'}, status=400)

    old_priority = complaint.priority

    with transaction.atomic():
        complaint.priority = new_priority
        complaint.priority_override_reason = reason
        # Recalculate SLA based on new priority
        hours = complaint.calculate_sla_hours(new_priority)
        complaint.sla_deadline = complaint.created_at + timedelta(hours=hours)
        complaint.save()

        log_complaint_activity(
            complaint=complaint,
            actor=request.user,
            action='Priority Overridden',
            description=f"Priority changed from {old_priority.capitalize()} to {new_priority.capitalize()} by Administrator. Reason: {reason}"
        )

    return JsonResponse({
        'message': f"Priority overridden to {new_priority.capitalize()}.",
        'complaint': serialize_complaint(complaint, include_details=True)
    })


@login_required_api
@require_http_methods(["POST"])
def complaint_cancel_view(request, identifier):
    """User cancels an eligible submitted complaint."""
    complaint, err_resp = get_complaint_or_404(identifier, request.user)
    if err_resp:
        return err_resp

    if complaint.user_id != request.user.id and not request.user.is_staff:
        return JsonResponse({'error': 'Only the owner can cancel this complaint.'}, status=403)

    if complaint.status not in ['submitted', 'under_review']:
        return JsonResponse({
            'error': f"Cannot cancel complaint in '{complaint.get_status_display()}' status. Only submitted or under-review complaints can be cancelled."
        }, status=400)

    data = parse_json(request) or {}
    reason = data.get('reason', '').strip()

    with transaction.atomic():
        complaint.status = 'cancelled'
        complaint.cancellation_reason = reason
        complaint.save()

        log_complaint_activity(
            complaint=complaint,
            actor=request.user,
            action='Cancelled',
            description=f"Complaint cancelled by user. Reason: {reason or 'No reason provided.'}"
        )

    return JsonResponse({
        'message': 'Complaint cancelled.',
        'complaint': serialize_complaint(complaint, include_details=True)
    })


@login_required_api
@require_http_methods(["GET"])
def complaint_related_view(request, identifier):
    """Suggest related complaints based on category, location, and keywords."""
    complaint, err_resp = get_complaint_or_404(identifier, request.user)
    if err_resp:
        return err_resp

    # Build query for related complaints: same category OR matching location
    related_qs = Complaint.objects.exclude(id=complaint.id).select_related('category', 'user')

    # Location matching (token-based or exact substring)
    location_parts = [p.strip() for p in complaint.location.replace(',', ' ').split() if len(p.strip()) > 2]
    loc_q = Q()
    for part in location_parts:
        loc_q |= Q(location__icontains=part)

    # Category matching
    cat_q = Q(category=complaint.category)

    # Find candidates
    candidates = related_qs.filter(cat_q | loc_q)[:10]

    results = []
    for cand in candidates:
        match_reasons = []
        if cand.category_id == complaint.category_id:
            match_reasons.append("Same Category")
        if any(part.lower() in cand.location.lower() for part in location_parts):
            match_reasons.append("Similar Location")

        results.append({
            'id': cand.id,
            'reference_number': cand.reference_number,
            'title': cand.title,
            'location': cand.location,
            'status': cand.status,
            'priority': cand.priority,
            'created_at': cand.created_at.isoformat(),
            'match_reasons': match_reasons,
            'incident_id': cand.incident_id,
        })

    return JsonResponse({'related_complaints': results})
