from rest_framework import generics, status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Post, Comment, Favorite, Like
from .utility import PostFilter, CustomPagination, IsOwnerOrReadOnly
from .serializers import (
    PostListSerializer,
    PostDetailSerializer,
    PostCreateUpdateSerializer,
    CommentSerializer,
    CommentCreateSerializer,
    LikeSerializer,
)




class PostListCreateView(generics.ListCreateAPIView):
    """
    GET  — Postlar ro'yxati
           ?search=   — title yoki content bo'yicha qidiruv
           ?author=   — muallif username bo'yicha filter
           ?ordering= — created_at yoki view_count bo'yicha saralash
           ?page=     — sahifa raqami
           ?page_size=— sahifa hajmi
    POST — Yangi post yaratish (faqat login bo'lganlar)
    """
    filterset_class = PostFilter
    search_fields = ['title', 'content']
    ordering_fields = ['created_at', 'view_count']
    ordering = ['-created_at']

    def get_queryset(self):
        return Post.objects.filter(is_deleted=False).select_related('author')

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return PostCreateUpdateSerializer
        return PostListSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAuthenticated()]
        return [AllowAny()]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        post = serializer.save()
        return Response(
            {
                'success': True,
                'message': 'Post muvaffaqiyatli yaratildi.',
                'data': PostDetailSerializer(post, context={'request': request}).data,
            },
            status=status.HTTP_201_CREATED,
        )


class PostDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    — Bitta postni ko'rish (view_count oshadi, recent_posts yangilanadi)
    PUT    — Postni to'liq yangilash (faqat egasi)
    PATCH  — Postni qisman yangilash (faqat egasi)
    DELETE — Soft delete (faqat egasi)
    """
    permission_classes = [IsOwnerOrReadOnly]
    pagination_class = None

    def get_queryset(self):
        return Post.objects.filter(is_deleted=False).select_related('author')

    def get_serializer_class(self):
        if self.request.method in ['PUT', 'PATCH']:
            return PostCreateUpdateSerializer
        return PostDetailSerializer

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()

        # View count oshirish (race condition xavfsiz)
        Post.objects.filter(pk=instance.pk).update(view_count=instance.view_count + 1)
        instance.refresh_from_db()

        # Login foydalanuvchi uchun recent posts saqlash
        if request.user.is_authenticated:
            request.user.add_recent_post(instance)

        serializer = self.get_serializer(instance, context={'request': request})
        return Response({'success': True, 'data': serializer.data})

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        post = serializer.save()
        return Response(
            {
                'success': True,
                'message': 'Post yangilandi.',
                'data': PostDetailSerializer(post, context={'request': request}).data,
            }
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.soft_delete()
        return Response(
            {'success': True, 'message': 'Post o\'chirildi.'},
            status=status.HTTP_200_OK,
        )




class CommentListCreateView(generics.ListCreateAPIView):
    """
    GET  — Postning barcha kommentlari
    POST — Komment yozish (login bo'lganlar)
    """
    permission_classes = [IsAuthenticatedOrReadOnly]

    def _get_post(self):
        try:
            return Post.objects.get(pk=self.kwargs['post_pk'], is_deleted=False)
        except Post.DoesNotExist:
            raise NotFound('Post topilmadi.')

    def get_queryset(self):
        return Comment.objects.filter(
            post_id=self.kwargs['post_pk'],
            is_deleted=False,
        ).select_related('author')

    def get_serializer_class(self):
        return CommentCreateSerializer if self.request.method == 'POST' else CommentSerializer

    def get_serializer_context(self):
        ctx = super().get_serializer_context()
        ctx['post_id'] = self.kwargs['post_pk']
        return ctx

    def list(self, request, *args, **kwargs):
        self._get_post()
        qs = self.get_queryset()
        serializer = CommentSerializer(qs, many=True)
        return Response({'success': True, 'count': qs.count(), 'results': serializer.data})

    def create(self, request, *args, **kwargs):
        self._get_post()
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment = serializer.save()
        return Response(
            {
                'success': True,
                'message': 'Komment qo\'shildi.',
                'data': CommentSerializer(comment).data,
            },
            status=status.HTTP_201_CREATED,
        )


class CommentDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET    — Bitta kommentni ko'rish
    PUT    — Tahrirlash (faqat egasi)
    PATCH  — Qisman tahrirlash (faqat egasi)
    DELETE — Soft delete (faqat egasi)
    """
    serializer_class = CommentSerializer
    permission_classes = [IsOwnerOrReadOnly]

    def get_queryset(self):
        return Comment.objects.filter(is_deleted=False).select_related('author')

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        comment = serializer.save()
        return Response(
            {'success': True, 'message': 'Komment yangilandi.', 'data': CommentSerializer(comment).data}
        )

    def destroy(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.is_deleted = True
        instance.save()
        return Response(
            {'success': True, 'message': 'Komment o\'chirildi.'},
            status=status.HTTP_200_OK,
        )



class FavoriteListView(generics.ListAPIView):
    """Login foydalanuvchining sevimli postlari ro'yxati."""
    serializer_class = PostListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        return Post.objects.filter(
            favorited_by__user=self.request.user,
            is_deleted=False,
        ).select_related('author')

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        serializer = self.get_serializer(qs, many=True)
        return Response({'success': True, 'count': qs.count(), 'results': serializer.data})


class FavoriteToggleView(APIView):
    """
    POST — Postni sevimlilarga qo'shish yoki olib tashlash (toggle).
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            post = Post.objects.get(pk=pk, is_deleted=False)
        except Post.DoesNotExist:
            return Response(
                {'success': False, 'message': 'Post topilmadi.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        favorite, created = Favorite.objects.get_or_create(user=request.user, post=post)
        if not created:
            favorite.delete()
            return Response(
                {'success': True, 'message': 'Sevimlidan olib tashlandi.', 'is_favorite': False},
                status=status.HTTP_200_OK,
            )
        return Response(
            {'success': True, 'message': 'Sevimlilarga qo\'shildi.', 'is_favorite': True},
            status=status.HTTP_201_CREATED,
        )


class LikeDislikeView(APIView):
    """
    POST — Like yoki Dislike berish.
           Xuddi shu vote qayta yuborilsa — olib tashlanadi (toggle).
           Boshqa vote yuborilsa — o'zgartiriladi.
    Body: { "vote": "like" } yoki { "vote": "dislike" }
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        try:
            post = Post.objects.get(pk=pk, is_deleted=False)
        except Post.DoesNotExist:
            return Response(
                {'success': False, 'message': 'Post topilmadi.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = LikeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        vote = serializer.validated_data['vote']

        like, created = Like.objects.get_or_create(
            user=request.user,
            post=post,
            defaults={'vote': vote},
        )

        if not created:
            if like.vote == vote:
                like.delete()
                return Response(
                    {'success': True, 'message': f'{vote} olib tashlandi.'},
                    status=status.HTTP_200_OK,
                )
            like.vote = vote
            like.save()
            return Response(
                {'success': True, 'message': f'{vote} ga o\'zgartirildi.'},
                status=status.HTTP_200_OK,
            )

        return Response(
            {'success': True, 'message': f'{vote} qo\'yildi.'},
            status=status.HTTP_201_CREATED,
        )




class RecentPostsView(generics.ListAPIView):
    """Login foydalanuvchining oxirgi ko'rgan postlari (max 10 ta)."""
    serializer_class = PostListSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        # M2M through table orqali tartib saqlash uchun id bo'yicha tartiblaymiz
        through = self.request.user.recent_posts.through
        ordered_ids = list(
            through.objects
            .filter(customuser_id=self.request.user.pk)
            .order_by('-id')
            .values_list('post_id', flat=True)
        )
        # Queryset-ni shu tartibda qaytarish
        posts = Post.objects.filter(id__in=ordered_ids, is_deleted=False).select_related('author')
        post_map = {p.id: p for p in posts}
        return [post_map[pid] for pid in ordered_ids if pid in post_map]

    def list(self, request, *args, **kwargs):
        qs = self.get_queryset()
        serializer = self.get_serializer(qs, many=True)
        return Response({'success': True, 'count': len(qs), 'results': serializer.data})