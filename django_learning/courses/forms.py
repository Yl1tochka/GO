from django import forms
from django.forms import inlineformset_factory
from .models import Course, Lesson
from ckeditor.widgets import CKEditorWidget


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ['title', 'short_description', 'description', 'image',
                  'difficulty', 'completion_message']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'short_description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
            'description': CKEditorWidget(),
            'difficulty': forms.Select(attrs={'class': 'form-control'}),
            'completion_message': CKEditorWidget(),
        }


class LessonForm(forms.ModelForm):
    class Meta:
        model = Lesson
        fields = ['title', 'content', 'order', 'video_url']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'content': CKEditorWidget(),
            'order': forms.NumberInput(attrs={'class': 'form-control'}),
            'video_url': forms.URLInput(attrs={'class': 'form-control'}),
        }


LessonFormSet = inlineformset_factory(
    Course,
    Lesson,
    form=LessonForm,
    extra=1,
    can_delete=True
)


class CourseRatingForm(forms.Form):
    value = forms.ChoiceField(
        choices=[(i, str(i)) for i in range(1, 6)],
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )
    review = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Ваш отзыв о курсе...'
        })
    )