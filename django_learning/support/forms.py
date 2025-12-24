from django import forms
from .models import SupportTicket, TicketResponse


class SupportTicketForm(forms.ModelForm):
    class Meta:
        model = SupportTicket
        fields = ['email', 'subject', 'description', 'priority']
        widgets = {
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'subject': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 5
            }),
            'priority': forms.Select(attrs={'class': 'form-control'}),
        }


class TicketResponseForm(forms.ModelForm):
    class Meta:
        model = TicketResponse
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Ваш ответ...'
            })
        }