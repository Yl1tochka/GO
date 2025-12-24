from django.db import models
from django.urls import reverse
from accounts.models import CustomUser
from ckeditor.fields import RichTextField


class Course(models.Model):
    class Difficulty(models.TextChoices):
        BEGINNER = 'beginner', 'Начинающий'
        INTERMEDIATE = 'intermediate', 'Средний'
        ADVANCED = 'advanced', 'Продвинутый'

    title = models.CharField(max_length=200, verbose_name='Название')
    slug = models.SlugField(max_length=200, unique=True)
    description = RichTextField(verbose_name='Описание')
    short_description = models.TextField(max_length=300, verbose_name='Краткое описание')

    author = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='courses',
        verbose_name='Автор'
    )

    image = models.ImageField(
        upload_to='courses/',
        blank=True,
        null=True,
        verbose_name='Обложка'
    )

    difficulty = models.CharField(
        max_length=20,
        choices=Difficulty.choices,
        default=Difficulty.BEGINNER,
        verbose_name='Сложность'
    )

    completion_message = RichTextField(
        verbose_name='Сообщение при завершении курса',
        default='Поздравляем с завершением курса!'
    )

    is_published = models.BooleanField(default=True, verbose_name='Опубликован')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Курс'
        verbose_name_plural = 'Курсы'
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('courses:detail', kwargs={'slug': self.slug})

    def get_lessons_count(self):
        return self.lessons.count()

    def get_enrollments_count(self):
        return self.enrollments.count()


class Lesson(models.Model):
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='lessons',
        verbose_name='Курс'
    )
    title = models.CharField(max_length=200, verbose_name='Название урока')
    content = RichTextField(verbose_name='Содержание')
    order = models.PositiveIntegerField(default=0, verbose_name='Порядок')

    video_url = models.URLField(blank=True, verbose_name='Ссылка на видео')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Урок'
        verbose_name_plural = 'Уроки'
        ordering = ['order']

    def __str__(self):
        return f'{self.course.title} - {self.title}'

    def get_next_lesson(self):
        return Lesson.objects.filter(
            course=self.course,
            order__gt=self.order
        ).first()

    def get_prev_lesson(self):
        return Lesson.objects.filter(
            course=self.course,
            order__lt=self.order
        ).order_by('-order').first()


class CourseEnrollment(models.Model):
    user = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )
    current_lesson = models.ForeignKey(
        Lesson,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='current_enrollments'
    )
    completed_lessons = models.ManyToManyField(
        Lesson,
        blank=True,
        related_name='completed_by'
    )
    is_completed = models.BooleanField(default=False)
    enrolled_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('user', 'course')
        verbose_name = 'Запись на курс'
        verbose_name_plural = 'Записи на курсы'

    def __str__(self):
        return f'{self.user.nickname} - {self.course.title}'

    def get_progress(self):
        total = self.course.get_lessons_count()
        if total == 0:
            return 0
        completed = self.completed_lessons.count()
        return int((completed / total) * 100)


class CourseRating(models.Model):
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='ratings'
    )
    user = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='course_ratings'
    )
    value = models.PositiveSmallIntegerField(
        choices=[(i, str(i)) for i in range(1, 6)]
    )
    review = models.TextField(blank=True, verbose_name='Отзыв')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('course', 'user')
        verbose_name = 'Оценка курса'
        verbose_name_plural = 'Оценки курсов'