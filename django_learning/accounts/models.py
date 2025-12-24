from django.contrib.auth.models import AbstractUser
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator


class CustomUser(AbstractUser):
    class UserRole(models.TextChoices):
        SUPERUSER = 'superuser', 'Супер пользователь'
        ADMIN = 'admin', 'Администратор'
        USER = 'user', 'Пользователь'
        GUEST = 'guest', 'Гость'

    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.USER,
        verbose_name='Роль'
    )

    first_name = models.CharField(max_length=100, verbose_name='Имя')
    last_name = models.CharField(max_length=100, verbose_name='Фамилия')
    patronymic = models.CharField(max_length=100, verbose_name='Отчество', blank=True)
    nickname = models.CharField(max_length=50, unique=True, verbose_name='Никнейм')
    email = models.EmailField(unique=True, verbose_name='Email')
    age = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(120)],
        verbose_name='Возраст',
        null=True, blank=True
    )
    avatar = models.ImageField(
        upload_to='avatars/',
        default='avatars/default.png',
        verbose_name='Аватар'
    )
    bio = models.TextField(max_length=500, blank=True, verbose_name='О себе')
    theme = models.CharField(
        max_length=10,
        choices=[('dark', 'Темная'), ('light', 'Светлая')],
        default='dark',
        verbose_name='Тема'
    )
    is_approved = models.BooleanField(default=True, verbose_name='Одобрен')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Для рекомендаций
    viewed_tags = models.JSONField(default=list, blank=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username', 'nickname', 'first_name', 'last_name']

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return self.nickname

    def get_full_name(self):
        return f"{self.last_name} {self.first_name} {self.patronymic}".strip()

    def is_superuser_role(self):
        return self.role == self.UserRole.SUPERUSER

    def is_admin_role(self):
        return self.role in [self.UserRole.ADMIN, self.UserRole.SUPERUSER]

    def is_regular_user(self):
        return self.role == self.UserRole.USER

    def can_create_content(self):
        return self.role in [self.UserRole.SUPERUSER, self.UserRole.ADMIN, self.UserRole.USER]


class AdminApplication(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'На рассмотрении'
        APPROVED = 'approved', 'Одобрено'
        REJECTED = 'rejected', 'Отклонено'

    # Данные заявителя
    email = models.EmailField(verbose_name='Email')
    first_name = models.CharField(max_length=100, verbose_name='Имя')
    last_name = models.CharField(max_length=100, verbose_name='Фамилия')
    patronymic = models.CharField(max_length=100, verbose_name='Отчество', blank=True)
    nickname = models.CharField(max_length=50, verbose_name='Желаемый никнейм')
    age = models.PositiveIntegerField(verbose_name='Возраст')
    password = models.CharField(max_length=128, verbose_name='Пароль')

    # Заявка
    motivation = models.TextField(verbose_name='Мотивационное письмо')
    experience = models.TextField(verbose_name='Опыт работы с Django')
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='Статус'
    )

    reviewed_by = models.ForeignKey(
        CustomUser,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='reviewed_applications',
        verbose_name='Рассмотрено'
    )
    review_comment = models.TextField(blank=True, verbose_name='Комментарий')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Заявка на администратора'
        verbose_name_plural = 'Заявки на администраторов'
        ordering = ['-created_at']

    def __str__(self):
        return f"Заявка от {self.email} - {self.get_status_display()}"


class UserActivity(models.Model):
    user = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='activities'
    )
    action = models.CharField(max_length=100)
    details = models.JSONField(default=dict)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Активность пользователя'
        verbose_name_plural = 'Активность пользователей'
        ordering = ['-created_at']