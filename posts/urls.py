from django.urls import path

from .views import (
    PostListCreateView,
    PostDetailView,
    CommentListCreateView,
    CommentDetailView,
    FavoriteListView,
    FavoriteToggleView,
    LikeDislikeView,
    RecentPostsView,
)

urlpatterns = [
    # ── Postlar ───────────────────────────────────────────────
    path('', PostListCreateView.as_view(), name='post-list-create'),
    path('<int:pk>/', PostDetailView.as_view(), name='post-detail'),
    path('<int:pk>/like/', LikeDislikeView.as_view(), name='post-like'),

    # ── Kommentlar ────────────────────────────────────────────
    path('<int:post_pk>/comments/', CommentListCreateView.as_view(), name='comment-list-create'),
    path('comments/<int:pk>/', CommentDetailView.as_view(), name='comment-detail'),

    # ── Sevimlilar ────────────────────────────────────────────
    path('favorites/', FavoriteListView.as_view(), name='favorite-list'),
    path('<int:pk>/favorites/toggle/', FavoriteToggleView.as_view(), name='favorite-toggle'),

    # ── Oxirgi ko'rilganlar ───────────────────────────────────
    path('recent/', RecentPostsView.as_view(), name='recent-posts'),
]