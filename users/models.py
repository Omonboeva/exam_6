from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    """
    Kengaytirilgan foydalanuvchi modeli.
    email — unique, bio va avatar qo'shimcha maydonlar.
    recent_posts — oxirgi ko'rilgan postlar (posts.Post ga ManyToMany).
    """
    email = models.EmailField(unique=True)
    bio = models.TextField(blank=True, null=True, verbose_name="Haqida")
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        null=True,
        verbose_name="Rasm",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Oxirgi ko'rilgan postlar
    recent_posts = models.ManyToManyField(
        'posts.Post',
        blank=True,
        related_name='recently_viewed_by',
        verbose_name="Oxirgi ko'rilgan postlar",
    )

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['email']

    class Meta:
        verbose_name = 'Foydalanuvchi'
        verbose_name_plural = 'Foydalanuvchilar'
        ordering = ['-date_joined']

    def __str__(self):
        return self.username

    def add_recent_post(self, post):
        """
        Postni oxirgi ko'rilganlarga qo'shadi.
        Dublikatni olib tashlab qayta qo'shadi (eng yangi qilib).
        MAX_RECENT_POSTS dan oshsa, eng eskisini o'chiradi.
        """
        from django.conf import settings
        max_count = getattr(settings, 'MAX_RECENT_POSTS', 10)

        self.recent_posts.remove(post)
        self.recent_posts.add(post)

        ids = list(
            self.recent_posts.through.objects
            .filter(customuser_id=self.pk)
            .order_by('-id')
            .values_list('post_id', flat=True)
        )
        if len(ids) > max_count:
            old_ids = ids[max_count:]
            self.recent_posts.through.objects.filter(
                customuser_id=self.pk,
                post_id__in=old_ids,
            ).delete()