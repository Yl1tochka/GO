from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db.models import Avg, Count
from django.utils import timezone
from .models import Course, Lesson, CourseEnrollment, CourseRating
from .forms import CourseForm, LessonFormSet, CourseRatingForm
from accounts.decorators import authenticated_required


def course_list(request):
    courses = Course.objects.filter(is_published=True).annotate(
        rating=Avg('ratings__value'),
        students_count=Count('enrollments')
    ).order_by('-created_at')

    # Фильтрация
    difficulty = request.GET.get('difficulty')
    if difficulty:
        courses = courses.filter(difficulty=difficulty)

    search = request.GET.get('search')
    if search:
        courses = courses.filter(title__icontains=search)

    # Сортировка
    sort = request.GET.get('sort', '-created_at')
    if sort == 'popular':
        courses = courses.order_by('-students_count')
    elif sort == 'rating':
        courses = courses.order_by('-rating')

    paginator = Paginator(courses, 12)
    page = request.GET.get('page')
    courses = paginator.get_page(page)

    return render(request, 'courses/course_list.html', {'courses': courses})


def course_detail(request, slug):
    course = get_object_or_404(Course, slug=slug, is_published=True)
    lessons = course.lessons.all()

    enrollment = None
    user_progress = 0
    if request.user.is_authenticated:
        enrollment = CourseEnrollment.objects.filter(
            course=course,
            user=request.user
        ).first()
        if enrollment:
            user_progress = enrollment.get_progress()

    # Рейтинг курса
    avg_rating = course.ratings.aggregate(Avg('value'))['value__avg'] or 0
    reviews = course.ratings.select_related('user').order_by('-created_at')[:10]

    context = {
        'course': course,
        'lessons': lessons,
        'enrollment': enrollment,
        'user_progress': user_progress,
        'avg_rating': round(avg_rating, 1),
        'reviews': reviews,
        'students_count': course.get_enrollments_count(),
    }
    return render(request, 'courses/course_detail.html', context)


@authenticated_required
def course_create(request):
    if request.method == 'POST':
        form = CourseForm(request.POST, request.FILES)
        formset = LessonFormSet(request.POST)

        if form.is_valid():
            course = form.save(commit=False)
            course.author = request.user

            # Генерация slug
            from django.utils.text import slugify
            from unidecode import unidecode
            import random
            import string

            base_slug = slugify(unidecode(course.title))
            if not base_slug:
                base_slug = ''.join(random.choices(string.ascii_lowercase, k=10))

            slug = base_slug
            counter = 1
            while Course.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1

            course.slug = slug
            course.save()

            formset = LessonFormSet(request.POST, instance=course)
            if formset.is_valid():
                formset.save()

            messages.success(request, 'Курс успешно создан!')
            return redirect('courses:detail', slug=course.slug)
    else:
        form = CourseForm()
        formset = LessonFormSet()

    return render(request, 'courses/course_create.html', {
        'form': form,
        'formset': formset
    })


@login_required
def course_edit(request, slug):
    course = get_object_or_404(Course, slug=slug)

    if course.author != request.user and not request.user.is_admin_role():
        messages.error(request, 'У вас нет прав на редактирование')
        return redirect('courses:detail', slug=slug)

    if request.method == 'POST':
        form = CourseForm(request.POST, request.FILES, instance=course)
        formset = LessonFormSet(request.POST, instance=course)

        if form.is_valid() and formset.is_valid():
            form.save()
            formset.save()
            messages.success(request, 'Курс обновлен!')
            return redirect('courses:detail', slug=course.slug)
    else:
        form = CourseForm(instance=course)
        formset = LessonFormSet(instance=course)

    return render(request, 'courses/course_edit.html', {
        'form': form,
        'formset': formset,
        'course': course
    })


@login_required
def course_delete(request, slug):
    course = get_object_or_404(Course, slug=slug)

    if course.author != request.user and not request.user.is_admin_role():
        messages.error(request, 'У вас нет прав на удаление')
        return redirect('courses:detail', slug=slug)

    if request.method == 'POST':
        course.delete()
        messages.success(request, 'Курс удален')
        return redirect('courses:list')

    return render(request, 'courses/course_delete_confirm.html', {'course': course})


@login_required
def course_enroll(request, slug):
    course = get_object_or_404(Course, slug=slug)

    enrollment, created = CourseEnrollment.objects.get_or_create(
        user=request.user,
        course=course
    )

    if created:
        # Устанавливаем первый урок как текущий
        first_lesson = course.lessons.first()
        if first_lesson:
            enrollment.current_lesson = first_lesson
            enrollment.save()
        messages.success(request, 'Вы записаны на курс!')
    else:
        messages.info(request, 'Вы уже записаны на этот курс')

    return redirect('courses:detail', slug=slug)


@login_required
def lesson_detail(request, slug, lesson_order):
    course = get_object_or_404(Course, slug=slug)
    lesson = get_object_or_404(Lesson, course=course, order=lesson_order)

    # Проверяем, записан ли пользователь
    enrollment = CourseEnrollment.objects.filter(
        course=course,
        user=request.user
    ).first()

    if not enrollment:
        messages.error(request, 'Сначала запишитесь на курс')
        return redirect('courses:detail', slug=slug)

    # Обновляем текущий урок
    enrollment.current_lesson = lesson
    enrollment.save()

    # Проверяем, завершен ли урок
    is_completed = lesson in enrollment.completed_lessons.all()

    context = {
        'course': course,
        'lesson': lesson,
        'enrollment': enrollment,
        'is_completed': is_completed,
        'next_lesson': lesson.get_next_lesson(),
        'prev_lesson': lesson.get_prev_lesson(),
        'progress': enrollment.get_progress(),
    }
    return render(request, 'courses/lesson_detail.html', context)


@login_required
def complete_lesson(request, slug, lesson_id):
    if request.method == 'POST':
        course = get_object_or_404(Course, slug=slug)
        lesson = get_object_or_404(Lesson, pk=lesson_id, course=course)

        enrollment = get_object_or_404(
            CourseEnrollment,
            course=course,
            user=request.user
        )

        # Добавляем урок в завершенные
        enrollment.completed_lessons.add(lesson)

        # Проверяем, все ли уроки завершены
        total_lessons = course.lessons.count()
        completed_lessons = enrollment.completed_lessons.count()

        if completed_lessons >= total_lessons:
            enrollment.is_completed = True
            enrollment.completed_at = timezone.now()
            enrollment.save()
            return redirect('courses:complete', slug=slug)

        # Переходим к следующему уроку
        next_lesson = lesson.get_next_lesson()
        if next_lesson:
            enrollment.current_lesson = next_lesson
            enrollment.save()
            return redirect('courses:lesson', slug=slug, lesson_order=next_lesson.order)

        return redirect('courses:detail', slug=slug)

    return redirect('courses:detail', slug=slug)


@login_required
def course_complete(request, slug):
    course = get_object_or_404(Course, slug=slug)
    enrollment = get_object_or_404(
        CourseEnrollment,
        course=course,
        user=request.user,
        is_completed=True
    )

    # Форма для оценки курса
    existing_rating = CourseRating.objects.filter(
        course=course,
        user=request.user
    ).first()

    if request.method == 'POST' and not existing_rating:
        form = CourseRatingForm(request.POST)
        if form.is_valid():
            CourseRating.objects.create(
                course=course,
                user=request.user,
                value=form.cleaned_data['value'],
                review=form.cleaned_data['review']
            )
            messages.success(request, 'Спасибо за оценку!')
            return redirect('courses:complete', slug=slug)
    else:
        form = CourseRatingForm()

    context = {
        'course': course,
        'enrollment': enrollment,
        'existing_rating': existing_rating,
        'form': form,
    }
    return render(request, 'courses/course_complete.html', context)


@login_required
def course_rate(request, slug):
    if request.method == 'POST':
        course = get_object_or_404(Course, slug=slug)
        value = int(request.POST.get('value', 0))
        review = request.POST.get('review', '')

        if 1 <= value <= 5:
            rating, created = CourseRating.objects.update_or_create(
                course=course,
                user=request.user,
                defaults={'value': value, 'review': review}
            )

            avg_rating = course.ratings.aggregate(Avg('value'))['value__avg'] or 0

            return JsonResponse({
                'status': 'success',
                'rating': round(avg_rating, 1),
                'count': course.ratings.count()
            })

    return JsonResponse({'status': 'error'}, status=400)


@login_required
def course_edit(request, slug):
    """Редактирование курса"""
    course = get_object_or_404(Course, slug=slug)

    # Проверка прав
    if course.author != request.user and not request.user.is_admin_role():
        messages.error(request, 'У вас нет прав на редактирование этого курса')
        return redirect('courses:detail', slug=slug)

    lessons = course.lessons.all().order_by('order')

    # Статистика
    from django.db.models import Avg
    avg_rating = course.ratings.aggregate(Avg('value'))['value__avg']
    completed_count = CourseEnrollment.objects.filter(course=course, is_completed=True).count()

    if request.method == 'POST':
        # Обновление основной информации
        course.title = request.POST.get('title', course.title)
        course.short_description = request.POST.get('short_description', course.short_description)
        course.description = request.POST.get('description', course.description)
        course.difficulty = request.POST.get('difficulty', course.difficulty)
        course.completion_message = request.POST.get('completion_message', course.completion_message)

        # Обработка изображения
        if request.POST.get('remove_image'):
            course.image = None
        elif request.FILES.get('image'):
            course.image = request.FILES.get('image')

        # Публикация/снятие
        if 'publish' in request.POST:
            course.is_published = True
        elif 'unpublish' in request.POST:
            course.is_published = False

        course.save()

        # Обновление существующих уроков
        for lesson in lessons:
            title = request.POST.get(f'lesson_title_{lesson.pk}')
            content = request.POST.get(f'lesson_content_{lesson.pk}')
            video_url = request.POST.get(f'lesson_video_{lesson.pk}')

            if title is not None:
                lesson.title = title
                lesson.content = content or ''
                lesson.video_url = video_url or ''
                lesson.save()

            # Удаление урока
            if request.POST.get(f'delete_lesson_{lesson.pk}'):
                lesson.delete()

        # Добавление новых уроков
        new_lesson_index = 0
        while True:
            title = request.POST.get(f'new_lesson_title_{new_lesson_index}')
            if title is None:
                break

            if title.strip():
                content = request.POST.get(f'new_lesson_content_{new_lesson_index}', '')
                video_url = request.POST.get(f'new_lesson_video_{new_lesson_index}', '')

                max_order = course.lessons.aggregate(models.Max('order'))['order__max'] or 0

                Lesson.objects.create(
                    course=course,
                    title=title,
                    content=content,
                    video_url=video_url,
                    order=max_order + 1
                )

            new_lesson_index += 1

        messages.success(request, 'Курс успешно обновлён!')
        return redirect('courses:detail', slug=course.slug)

    context = {
        'course': course,
        'lessons': lessons,
        'avg_rating': avg_rating,
        'completed_count': completed_count,
    }
    return render(request, 'courses/course_edit.html', context)