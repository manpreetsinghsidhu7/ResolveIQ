from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.db.models import Q
from django.core.paginator import Paginator, EmptyPage

from .models import KnowledgeArticle
from accounts.utils import login_required_api, admin_required_api, parse_json


def serialize_article(article, full=False):
    data = {
        'id': article.id,
        'title': article.title,
        'category': {'id': article.category.id, 'name': article.category.name},
        'author': article.author.get_full_name() or article.author.username,
        'is_published': article.is_published,
        'views_count': article.views_count,
        'created_at': article.created_at.isoformat(),
        'updated_at': article.updated_at.isoformat(),
    }
    if full:
        data['problem_description'] = article.problem_description
        data['root_cause'] = article.root_cause
        data['resolution_steps'] = article.resolution_steps
        data['preventive_recommendations'] = article.preventive_recommendations
    return data


@login_required_api
@require_http_methods(["GET", "POST"])
def article_list_create_view(request):
    is_admin = request.user.is_staff or request.user.is_superuser or (
        hasattr(request.user, 'profile') and request.user.profile.role == 'admin'
    )

    if request.method == "POST":
        if not is_admin:
            return JsonResponse({'error': 'Administrator access required.'}, status=403)

        data = parse_json(request)
        if not data:
            return JsonResponse({'error': 'Invalid payload.'}, status=400)

        title = data.get('title', '').strip()
        category_id = data.get('category_id') or data.get('category')
        problem_description = data.get('problem_description', '').strip()
        root_cause = data.get('root_cause', '').strip()
        resolution_steps = data.get('resolution_steps', '').strip()
        preventive_recommendations = data.get('preventive_recommendations', '').strip()

        errors = {}
        if not title:
            errors['title'] = 'Title is required.'
        if not problem_description:
            errors['problem_description'] = 'Problem description is required.'
        if not root_cause:
            errors['root_cause'] = 'Root cause is required.'
        if not resolution_steps:
            errors['resolution_steps'] = 'Resolution steps are required.'

        from complaints.models import Category
        try:
            category = Category.objects.get(id=category_id)
        except (Category.DoesNotExist, ValueError, TypeError):
            errors['category'] = 'Please select a valid category.'
            category = None

        if errors:
            return JsonResponse({'error': 'Validation failed.', 'errors': errors}, status=400)

        article = KnowledgeArticle.objects.create(
            title=title,
            category=category,
            problem_description=problem_description,
            root_cause=root_cause,
            resolution_steps=resolution_steps,
            preventive_recommendations=preventive_recommendations,
            author=request.user,
            is_published=data.get('is_published', True),
        )
        return JsonResponse({'message': 'Article created.', 'article': serialize_article(article, full=True)}, status=201)

    # GET
    qs = KnowledgeArticle.objects.select_related('category', 'author')
    if not is_admin:
        qs = qs.filter(is_published=True)

    search = request.GET.get('search', '').strip()
    if search:
        qs = qs.filter(
            Q(title__icontains=search) |
            Q(problem_description__icontains=search) |
            Q(root_cause__icontains=search) |
            Q(resolution_steps__icontains=search)
        )

    category_id = request.GET.get('category')
    if category_id:
        qs = qs.filter(category_id=category_id)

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
        'articles': [serialize_article(a) for a in page_obj],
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
def article_detail_view(request, article_id):
    is_admin = request.user.is_staff or request.user.is_superuser or (
        hasattr(request.user, 'profile') and request.user.profile.role == 'admin'
    )
    try:
        qs = KnowledgeArticle.objects.select_related('category', 'author')
        if not is_admin:
            qs = qs.filter(is_published=True)
        article = qs.get(id=article_id)
    except KnowledgeArticle.DoesNotExist:
        return JsonResponse({'error': 'Article not found.'}, status=404)

    # Increment view count
    KnowledgeArticle.objects.filter(id=article_id).update(views_count=article.views_count + 1)
    article.views_count += 1

    return JsonResponse({'article': serialize_article(article, full=True)})


@admin_required_api
@require_http_methods(["POST"])
def article_update_view(request, article_id):
    try:
        article = KnowledgeArticle.objects.get(id=article_id)
    except KnowledgeArticle.DoesNotExist:
        return JsonResponse({'error': 'Article not found.'}, status=404)

    data = parse_json(request)
    if not data:
        return JsonResponse({'error': 'Invalid payload.'}, status=400)

    with transaction.atomic():
        for field in ['title', 'problem_description', 'root_cause', 'resolution_steps', 'preventive_recommendations']:
            if field in data:
                setattr(article, field, data[field].strip())
        if 'is_published' in data:
            article.is_published = bool(data['is_published'])
        if 'category_id' in data or 'category' in data:
            from complaints.models import Category
            cat_id = data.get('category_id') or data.get('category')
            try:
                article.category = Category.objects.get(id=cat_id)
            except Category.DoesNotExist:
                return JsonResponse({'error': 'Invalid category.'}, status=400)
        article.save()

    return JsonResponse({'message': 'Article updated.', 'article': serialize_article(article, full=True)})


@admin_required_api
@require_http_methods(["POST"])
def article_delete_view(request, article_id):
    try:
        article = KnowledgeArticle.objects.get(id=article_id)
        article.delete()
    except KnowledgeArticle.DoesNotExist:
        return JsonResponse({'error': 'Article not found.'}, status=404)
    return JsonResponse({'message': 'Article deleted.'})


@login_required_api
@require_http_methods(["GET"])
def article_suggest_view(request):
    """Suggest published KB articles for a given category or keywords."""
    category_id = request.GET.get('category')
    keywords = request.GET.get('q', '').strip()

    qs = KnowledgeArticle.objects.filter(is_published=True).select_related('category', 'author')
    if category_id:
        qs = qs.filter(category_id=category_id)
    if keywords:
        qs = qs.filter(
            Q(title__icontains=keywords) |
            Q(problem_description__icontains=keywords) |
            Q(resolution_steps__icontains=keywords)
        )
    qs = qs.order_by('-views_count')[:5]

    return JsonResponse({'suggestions': [serialize_article(a, full=True) for a in qs]})
