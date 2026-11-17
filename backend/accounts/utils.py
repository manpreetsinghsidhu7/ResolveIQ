import json
from functools import wraps
from django.http import JsonResponse


def parse_json(request):
    """Safely parse JSON from request.body."""
    if not request.body:
        return {}
    try:
        return json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return None


def login_required_api(view_func):
    """Decorator ensuring the user is logged in for API endpoints."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({'error': 'Authentication required.', 'code': 'UNAUTHENTICATED'}, status=401)
        return view_func(request, *args, **kwargs)
    return _wrapped


def admin_required_api(view_func):
    """Decorator ensuring the user is an administrator."""
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({'error': 'Authentication required.', 'code': 'UNAUTHENTICATED'}, status=401)
        is_admin = request.user.is_superuser or request.user.is_staff or (
            hasattr(request.user, 'profile') and request.user.profile.role == 'admin'
        )
        if not is_admin:
            return JsonResponse({'error': 'Administrator access required.', 'code': 'FORBIDDEN'}, status=403)
        return view_func(request, *args, **kwargs)
    return _wrapped


def serialize_user(user):
    """Serialize user and profile to a standard dictionary."""
    role = 'user'
    department = ''
    phone = ''
    if hasattr(user, 'profile'):
        role = user.profile.role
        department = user.profile.department
        phone = user.profile.phone
    elif user.is_superuser or user.is_staff:
        role = 'admin'

    full_name = f"{user.first_name} {user.last_name}".strip()
    if not full_name:
        full_name = user.username

    return {
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'first_name': user.first_name,
        'last_name': user.last_name,
        'full_name': full_name,
        'role': role,
        'is_admin': role == 'admin' or user.is_superuser or user.is_staff,
        'is_staff': user.is_staff,
        'department': department,
        'phone': phone,
    }
