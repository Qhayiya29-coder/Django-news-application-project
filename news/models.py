from django.db import models
from django.contrib.auth.models import AbstractUser, Group
from django.core.exceptions import ValidationError


class User(AbstractUser):
    class Role(models.TextChoices):
        READER = 'READER', 'Reader'
        EDITOR = 'EDITOR', 'Editor'
        JOURNALIST = 'JOURNALIST', 'Journalist'
    
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.READER)
    
    publisher_subscriptions = models.ManyToManyField(
        'Publisher',
        related_name='subscribers',
        blank=True
    )
    
    journalist_subscriptions = models.ManyToManyField(
        'User',
        related_name='subscribers',
        blank=True,
        symmetrical=False,
        limit_choices_to={'role': Role.JOURNALIST}
    )
    
    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'
        ordering = ['username']
    
    def clean(self):
        super().clean()
        
        if self.role == self.Role.JOURNALIST or self.role == self.Role.EDITOR:
            if self.pk:
                if self.publisher_subscriptions.exists() or self.journalist_subscriptions.exists():
                    raise ValidationError(
                        f"{self.role}s cannot have publisher or journalist subscriptions."
                    )
    
    def save(self, *args, **kwargs):
        is_new = self.pk is None
        old_role = None
        if not is_new:
            try:
                old_user = User.objects.get(pk=self.pk)
                old_role = old_user.role
            except User.DoesNotExist:
                pass
        super().save(*args, **kwargs)
        if is_new or (old_role and old_role != self.role):
            self.groups.clear()
            group_name = f"{self.role}s"
            try:
                group = Group.objects.get(name=group_name)
                self.groups.add(group)
            except Group.DoesNotExist:
                pass
    
    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
    
    @property
    def is_reader(self):
        return self.role == self.Role.READER
    
    @property
    def is_editor(self):
        return self.role == self.Role.EDITOR
    
    @property
    def is_journalist(self):
        return self.role == self.Role.JOURNALIST


class Publisher(models.Model):
    name = models.CharField(max_length=200, unique=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    editors = models.ManyToManyField(
        User,
        related_name='publishers_editing',
        blank=True,
        limit_choices_to={'role': User.Role.EDITOR}
    )
    
    journalists = models.ManyToManyField(
        User,
        related_name='publishers_writing',
        blank=True,
        limit_choices_to={'role': User.Role.JOURNALIST}
    )
    
    class Meta:
        verbose_name = 'Publisher'
        verbose_name_plural = 'Publishers'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Article(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='authored_articles',
        limit_choices_to={'role': User.Role.JOURNALIST}
    )
    
    publisher = models.ForeignKey(
        'Publisher',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='articles'
    )
    
    is_approved = models.BooleanField(default=False)
    
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_articles',
        limit_choices_to={'role': User.Role.EDITOR}
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Article'
        verbose_name_plural = 'Articles'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['is_approved']),
            models.Index(fields=['author']),
        ]
    
    def __str__(self):
        return self.title
    
    @property
    def is_independent(self):
        return self.publisher is None


class Newsletter(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='authored_newsletters',
        limit_choices_to={'role': User.Role.JOURNALIST}
    )
    
    publisher = models.ForeignKey(
        'Publisher',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='newsletters'
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Newsletter'
        verbose_name_plural = 'Newsletters'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.title
    
    @property
    def is_independent(self):
        return self.publisher is None
