from rest_framework import serializers

from .models import Post, Comment, Favorite, Like



class PostListSerializer(serializers.ModelSerializer):
    """Postlar ro'yxati uchun — engil, qisqa."""
    author_username = serializers.CharField(source='author.username', read_only=True)
    like_count = serializers.SerializerMethodField()
    dislike_count = serializers.SerializerMethodField()
    comment_count = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = [
            'id', 'title', 'author_username', 'image',
            'view_count', 'like_count', 'dislike_count', 'comment_count',
            'created_at',
        ]

    def get_like_count(self, obj):
        return obj.likes.filter(vote=Like.LIKE).count()

    def get_dislike_count(self, obj):
        return obj.likes.filter(vote=Like.DISLIKE).count()

    def get_comment_count(self, obj):
        return obj.comments.filter(is_deleted=False).count()


class PostDetailSerializer(serializers.ModelSerializer):
    """Bitta postni to'liq ko'rish."""
    author = serializers.SerializerMethodField()
    like_count = serializers.SerializerMethodField()
    dislike_count = serializers.SerializerMethodField()
    user_vote = serializers.SerializerMethodField()
    is_favorite = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = [
            'id', 'title', 'content', 'image', 'author',
            'view_count', 'like_count', 'dislike_count', 'user_vote',
            'is_favorite', 'created_at', 'updated_at',
        ]

    def get_author(self, obj):
        return {'id': obj.author.id, 'username': obj.author.username}

    def get_like_count(self, obj):
        return obj.likes.filter(vote=Like.LIKE).count()

    def get_dislike_count(self, obj):
        return obj.likes.filter(vote=Like.DISLIKE).count()

    def get_user_vote(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            like = obj.likes.filter(user=request.user).first()
            return like.vote if like else None
        return None

    def get_is_favorite(self, obj):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.favorited_by.filter(user=request.user).exists()
        return False


class PostCreateUpdateSerializer(serializers.ModelSerializer):
    """Post yaratish va tahrirlash."""
    class Meta:
        model = Post
        fields = ['id', 'title', 'content', 'image']

    def create(self, validated_data):
        validated_data['author'] = self.context['request'].user
        return super().create(validated_data)



class CommentSerializer(serializers.ModelSerializer):
    author_username = serializers.CharField(source='author.username', read_only=True)

    class Meta:
        model = Comment
        fields = ['id', 'author_username', 'content', 'created_at', 'updated_at']
        read_only_fields = ['id', 'author_username', 'created_at', 'updated_at']


class CommentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ['id', 'content']

    def create(self, validated_data):
        validated_data['author'] = self.context['request'].user
        validated_data['post_id'] = self.context['post_id']
        return super().create(validated_data)


class LikeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Like
        fields = ['vote']