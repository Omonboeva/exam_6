from django.contrib import admin

from .models import Post, Comment, Favorite, Like


# ──────────────────────────────────────────────────────────────
# Post
# ──────────────────────────────────────────────────────────────
class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0
    fields = ['author', 'content', 'is_deleted', 'created_at']
    readonly_fields = ['created_at']


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'view_count', 'is_deleted', 'created_at']
    list_filter = ['is_deleted', 'created_at']
    search_fields = ['title', 'content', 'author__username']
    readonly_fields = ['view_count', 'created_at', 'updated_at', 'deleted_at']
    inlines = [CommentInline]
    actions = ['restore_posts']

    def get_queryset(self, request):
        # O'chirilgan postlarni ham ko'rish uchun
        return Post.objects.all()

    @admin.action(description='Tanlangan postlarni tiklash (soft delete bekor qilish)')
    def restore_posts(self, request, queryset):
        queryset.update(is_deleted=False, deleted_at=None)
        self.message_user(request, 'Postlar tiklandi.')


# ──────────────────────────────────────────────────────────────
# Comment
# ──────────────────────────────────────────────────────────────
@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['author', 'post', 'content', 'is_deleted', 'created_at']
    list_filter = ['is_deleted', 'created_at']
    search_fields = ['author__username', 'content', 'post__title']
    readonly_fields = ['created_at', 'updated_at']


# ──────────────────────────────────────────────────────────────
# Favorite
# ──────────────────────────────────────────────────────────────
@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ['user', 'post', 'created_at']
    search_fields = ['user__username', 'post__title']
    readonly_fields = ['created_at']


# ──────────────────────────────────────────────────────────────
# Like
# ──────────────────────────────────────────────────────────────
@admin.register(Like)
class LikeAdmin(admin.ModelAdmin):
    list_display = ['user', 'post', 'vote', 'created_at']
    list_filter = ['vote']
    search_fields = ['user__username', 'post__title']
    readonly_fields = ['created_at']