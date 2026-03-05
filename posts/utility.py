import django_filters
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import BasePermission, SAFE_METHODS
from rest_framework.response import Response

from .models import Post


class PostFilter(django_filters.FilterSet):
    # ?author=ali_karimov
    author = django_filters.CharFilter(
        field_name='author__username',
        lookup_expr='iexact',
        label='Muallif username',
    )
    # ?created_after=2024-01-01
    created_after = django_filters.DateFilter(
        field_name='created_at',
        lookup_expr='date__gte',
        label='Shu sanadan keyin',
    )
    # ?created_before=2024-12-31
    created_before = django_filters.DateFilter(
        field_name='created_at',
        lookup_expr='date__lte',
        label='Shu sanagacha',
    )

    class Meta:
        model = Post
        fields = ['author', 'created_after', 'created_before']



class CustomPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'  # ?page_size=5 bilan o'zgartiriladi
    max_page_size = 100

    def get_paginated_response(self, data):
        return Response({
            'success': True,
            'count': self.page.paginator.count,
            'total_pages': self.page.paginator.num_pages,
            'current_page': self.page.number,
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
            'results': data,
        })


class IsOwnerOrReadOnly(BasePermission):
    """
    Xavfsiz metodlar (GET, HEAD, OPTIONS) hammaga ruxsat.
    O'zgartirish/o'chirish faqat ob'ekt egasiga ruxsat.
    Ob'ektda 'author' yoki 'user' attributi bo'lishi kerak.
    """

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        owner = getattr(obj, 'author', None) or getattr(obj, 'user', None)
        return owner == request.user