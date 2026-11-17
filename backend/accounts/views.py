from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.middleware.csrf import get_token
from django.views.decorators.csrf import ensure_csrf_cookie

from .models import UserProfile
from .utils import parse_json, login_required_api, admin_required_api, serialize_user


@ensure_csrf_cookie
@require_http_methods(["GET"])
def get_csrf_token(request):
    """Ensure CSRF cookie is set and return the token."""
    token = get_token(request)
    return JsonResponse({'csrfToken': token, 'authenticated': request.user.is_authenticated})


@require_http_methods(["POST"])
def register_view(request):
    data = parse_json(request)
    if data is None:
        return JsonResponse({'error': 'Invalid JSON payload.'}, status=400)

    username = data.get('username', '').strip()
    email = data.get('email', '').strip().lower()
    full_name = data.get('full_name', '').strip()
    password = data.get('password', '')
    confirm_password = data.get('confirm_password', '')
    department = data.get('department', '').strip()
    phone = data.get('phone', '').strip()

    errors = {}
    if not username:
        errors['username'] = 'Username is required.'
    elif len(username) < 3:
        errors['username'] = 'Username must be at least 3 characters.'
    elif User.objects.filter(username__iexact=username).exists():
        errors['username'] = 'A user with this username already exists.'

    if not email:
        errors['email'] = 'Email is required.'
    elif User.objects.filter(email__iexact=email).exists():
        errors['email'] = 'A user with this email already exists.'

    if not password:
        errors['password'] = 'Password is required.'
    elif password != confirm_password:
        errors['confirm_password'] = 'Passwords do not match.'
    else:
        try:
            validate_password(password)
        except ValidationError as e:
            errors['password'] = list(e.messages)

    if errors:
        return JsonResponse({'error': 'Validation failed.', 'errors': errors}, status=400)

    # Split full name into first and last name
    name_parts = full_name.split(' ', 1)
    first_name = name_parts[0] if len(name_parts) > 0 else ''
    last_name = name_parts[1] if len(name_parts) > 1 else ''

    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
        first_name=first_name,
        last_name=last_name
    )

    profile = user.profile
    profile.department = department
    profile.phone = phone
    profile.role = 'user'
    profile.save()

    # Automatically log the user in after registration
    login(request, user)

    return JsonResponse({
        'message': 'Registration successful.',
        'user': serialize_user(user)
    }, status=201)


@require_http_methods(["POST"])
def login_view(request):
    data = parse_json(request)
    if data is None:
        return JsonResponse({'error': 'Invalid JSON payload.'}, status=400)

    username = data.get('username', '').strip()
    password = data.get('password', '')

    if not username or not password:
        return JsonResponse({'error': 'Username and password are required.'}, status=400)

    # Allow login with email or username
    user_obj = User.objects.filter(email__iexact=username).first()
    if user_obj:
        user = authenticate(request, username=user_obj.username, password=password)
    else:
        user = authenticate(request, username=username, password=password)

    if user is None:
        return JsonResponse({'error': 'Invalid credentials. Please check your username and password.'}, status=401)

    if not user.is_active:
        return JsonResponse({'error': 'Account is inactive. Please contact an administrator.'}, status=403)

    login(request, user)
    return JsonResponse({
        'message': 'Login successful.',
        'user': serialize_user(user)
    })


@require_http_methods(["POST"])
def logout_view(request):
    if request.user.is_authenticated:
        logout(request)
    return JsonResponse({'message': 'Logged out successfully.'})


@require_http_methods(["GET"])
def me_view(request):
    if not request.user.is_authenticated:
        return JsonResponse({'authenticated': False, 'user': None}, status=200)

    return JsonResponse({
        'authenticated': True,
        'user': serialize_user(request.user)
    })


@login_required_api
@require_http_methods(["PUT", "POST"])
def update_profile_view(request):
    data = parse_json(request)
    if data is None:
        return JsonResponse({'error': 'Invalid JSON payload.'}, status=400)

    user = request.user
    full_name = data.get('full_name', '').strip()
    email = data.get('email', '').strip().lower()
    department = data.get('department', '').strip()
    phone = data.get('phone', '').strip()

    if email and email != user.email:
        if User.objects.filter(email__iexact=email).exclude(id=user.id).exists():
            return JsonResponse({'error': 'Email is already in use by another account.'}, status=400)
        user.email = email

    if full_name:
        parts = full_name.split(' ', 1)
        user.first_name = parts[0]
        user.last_name = parts[1] if len(parts) > 1 else ''

    user.save()

    profile = user.profile
    profile.department = department
    profile.phone = phone
    profile.save()

    return JsonResponse({
        'message': 'Profile updated successfully.',
        'user': serialize_user(user)
    })


@admin_required_api
@require_http_methods(["GET"])
def list_users_view(request):
    """List users for admin management and assignment dropdowns."""
    role_filter = request.GET.get('role', '')
    users = User.objects.all().select_related('profile').order_by('first_name', 'username')

    if role_filter:
        users = users.filter(profile__role=role_filter)

    data = [serialize_user(u) for u in users]
    return JsonResponse({'users': data})


@admin_required_api
@require_http_methods(["POST", "PUT"])
def update_user_role_view(request, user_id):
    """Admin endpoint to change a user's role or active status."""
    data = parse_json(request)
    if data is None:
        return JsonResponse({'error': 'Invalid JSON payload.'}, status=400)

    try:
        target_user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return JsonResponse({'error': 'User not found.'}, status=404)

    # Prevent admin from demoting themselves
    if target_user.id == request.user.id and data.get('role') != 'admin':
        return JsonResponse({'error': 'You cannot demote your own administrator account.'}, status=400)

    new_role = data.get('role')
    if new_role in ['user', 'staff', 'admin']:
        target_user.profile.role = new_role
        if new_role == 'admin':
            target_user.is_staff = True
        elif new_role == 'staff':
            target_user.is_staff = True
        else:
            target_user.is_staff = False
        target_user.profile.save()
        target_user.save()

    if 'is_active' in data:
        target_user.is_active = bool(data['is_active'])
        target_user.save()

    return JsonResponse({
        'message': f"Updated {target_user.username} successfully.",
        'user': serialize_user(target_user)
    })
