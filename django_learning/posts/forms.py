from django import forms
from .models import Post, Tag, Comment


class PostForm(forms.ModelForm):
    """Форма создания/редактирования поста"""

    tags_input = forms.CharField(
        max_length=200,
        required=False,
        label='Теги',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Теги через запятую (например: django, python, web)'
        })
    )

    class Meta:
        model = Post
        fields = ['title', 'excerpt', 'content', 'difficulty', 'image']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Заголовок поста'
            }),
            'excerpt': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Краткое описание поста'
            }),
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 15,
                'placeholder': 'Содержание поста'
            }),
            'difficulty': forms.Select(attrs={
                'class': 'form-control'
            }),
            'image': forms.FileInput(attrs={
                'class': 'form-control'
            }),
        }

    def save(self, commit=True):
        post = super().save(commit=False)

        # Генерация slug если его нет
        if not post.slug:
            from django.utils.text import slugify
            import random
            import string

            base_slug = slugify(post.title)
            if not base_slug:
                base_slug = ''.join(random.choices(string.ascii_lowercase, k=10))

            slug = base_slug
            counter = 1
            while Post.objects.filter(slug=slug).exclude(pk=post.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1

            post.slug = slug

        if commit:
            post.save()
            self.save_m2m()

        return post


class CommentForm(forms.ModelForm):
    """Форма комментария"""

    class Meta:
        model = Comment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Ваш комментарий...'
            })
        }
        labels = {
            'content': ''
        }


class PostFilterForm(forms.Form):
    """Форма фильтрации постов"""

    SORT_CHOICES = [
        ('-created_at', 'Сначала новые'),
        ('created_at', 'Сначала старые'),
        ('-rating', 'По рейтингу ↓'),
        ('rating', 'По рейтингу ↑'),
        ('-views_count', 'По просмотрам'),
    ]

    DIFFICULTY_CHOICES = [
        ('', 'Все уровни'),
        ('beginner', 'Начинающий'),
        ('intermediate', 'Средний'),
        ('advanced', 'Продвинутый'),
    ]

    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Поиск...'
        })
    )

    difficulty = forms.ChoiceField(
        required=False,
        choices=DIFFICULTY_CHOICES,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    tag = forms.ChoiceField(
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    sort = forms.ChoiceField(
        required=False,
        choices=SORT_CHOICES,
        initial='-created_at',
        widget=forms.Select(attrs={
            'class': 'form-control'
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Динамически загружаем теги
        tag_choices = [('', 'Все теги')]
        try:
            tags = Tag.objects.all().order_by('name')
            tag_choices += [(str(tag.id), tag.name) for tag in tags]
        except Exception:
            pass

        self.fields['tag'].choices = tag_choices