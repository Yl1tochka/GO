from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.core.exceptions import ValidationError
from .models import CustomUser, AdminApplication


class UserRegistrationForm(UserCreationForm):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email'
        })
    )
    first_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Имя'
        })
    )
    last_name = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Фамилия'
        })
    )
    patronymic = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Отчество'
        })
    )
    nickname = forms.CharField(
        max_length=50,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Никнейм (будет виден другим)'
        })
    )
    age = forms.IntegerField(
        min_value=1,
        max_value=120,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Возраст'
        })
    )
    password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Пароль'
        })
    )
    password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Подтвердите пароль'
        })
    )

    class Meta:
        model = CustomUser
        fields = ['email', 'first_name', 'last_name', 'patronymic',
                  'nickname', 'age', 'password1', 'password2']

    def clean_nickname(self):
        nickname = self.cleaned_data.get('nickname')
        if CustomUser.objects.filter(nickname=nickname).exists():
            raise ValidationError('Этот никнейм уже занят')
        return nickname

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if CustomUser.objects.filter(email=email).exists():
            raise ValidationError('Пользователь с таким email уже существует')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['email']
        user.role = CustomUser.UserRole.USER
        if commit:
            user.save()
        return user


class CustomLoginForm(AuthenticationForm):
    username = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'Email',
            'autofocus': True
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Пароль'
        })
    )


class AdminApplicationForm(forms.ModelForm):
    password1 = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Пароль'
        })
    )
    password2 = forms.CharField(
        label='Подтвердите пароль',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Подтвердите пароль'
        })
    )

    class Meta:
        model = AdminApplication
        fields = ['email', 'first_name', 'last_name', 'patronymic',
                  'nickname', 'age', 'motivation', 'experience']
        widgets = {
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'patronymic': forms.TextInput(attrs={'class': 'form-control'}),
            'nickname': forms.TextInput(attrs={'class': 'form-control'}),
            'age': forms.NumberInput(attrs={'class': 'form-control'}),
            'motivation': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'experience': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }

    def clean_nickname(self):
        nickname = self.cleaned_data.get('nickname')
        if CustomUser.objects.filter(nickname=nickname).exists():
            raise ValidationError('Этот никнейм уже занят')
        if AdminApplication.objects.filter(nickname=nickname, status='pending').exists():
            raise ValidationError('Заявка с таким никнеймом уже существует')
        return nickname

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if CustomUser.objects.filter(email=email).exists():
            raise ValidationError('Пользователь с таким email уже существует')
        if AdminApplication.objects.filter(email=email, status='pending').exists():
            raise ValidationError('Заявка с таким email уже существует')
        return email

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')

        if password1 and password2 and password1 != password2:
            raise ValidationError('Пароли не совпадают')

        return cleaned_data

    def save(self, commit=True):
        application = super().save(commit=False)
        from django.contrib.auth.hashers import make_password
        application.password = make_password(self.cleaned_data['password1'])
        if commit:
            application.save()
        return application


class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'patronymic', 'nickname',
                  'age', 'avatar', 'bio']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'patronymic': forms.TextInput(attrs={'class': 'form-control'}),
            'nickname': forms.TextInput(attrs={'class': 'form-control'}),
            'age': forms.NumberInput(attrs={'class': 'form-control'}),
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        }

    def clean_nickname(self):
        nickname = self.cleaned_data.get('nickname')
        user = self.instance
        if CustomUser.objects.filter(nickname=nickname).exclude(pk=user.pk).exists():
            raise ValidationError('Этот никнейм уже занят')
        return nickname


class SuperuserCreationForm(UserCreationForm):
    """Форма для создания суперпользователей (только для существующих суперпользователей)"""

    role = forms.ChoiceField(
        choices=CustomUser.UserRole.choices,
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    class Meta:
        model = CustomUser
        fields = ['email', 'first_name', 'last_name', 'patronymic',
                  'nickname', 'age', 'role', 'password1', 'password2']
        widgets = {
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'patronymic': forms.TextInput(attrs={'class': 'form-control'}),
            'nickname': forms.TextInput(attrs={'class': 'form-control'}),
            'age': forms.NumberInput(attrs={'class': 'form-control'}),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = self.cleaned_data['email']
        user.role = self.cleaned_data['role']
        if self.cleaned_data['role'] == CustomUser.UserRole.SUPERUSER:
            user.is_superuser = True
            user.is_staff = True
        elif self.cleaned_data['role'] == CustomUser.UserRole.ADMIN:
            user.is_staff = True
        if commit:
            user.save()
        return user


class ThemeForm(forms.Form):
    theme = forms.ChoiceField(
        choices=[('dark', 'Темная'), ('light', 'Светлая')],
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'})
    )