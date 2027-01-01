"""
Forms for reader interaction.
"""
from django import forms

from .models import Comment


class CommentForm(forms.ModelForm):
    """ModelForm for submitting a comment (moderated before publishing)."""

    class Meta:
        model = Comment
        fields = ['name', 'email', 'body']
        labels = {
            'name': 'Your name',
            'email': 'Email address',
            'body': 'Your thoughts',
        }
        widgets = {
            'name': forms.TextInput(
                attrs={
                    'class': 'form-input',
                    'placeholder': 'Jane Doe',
                    'autocomplete': 'name',
                    'maxlength': 80,
                }
            ),
            'email': forms.EmailInput(
                attrs={
                    'class': 'form-input',
                    'placeholder': 'jane@example.com',
                    'autocomplete': 'email',
                }
            ),
            'body': forms.Textarea(
                attrs={
                    'class': 'form-input form-textarea',
                    'placeholder': 'Share what resonated with you...',
                    'rows': 5,
                    'maxlength': 2000,
                }
            ),
        }
        help_texts = {
            'email': 'Required for verification. Never published or shared.',
        }

    def clean_body(self):
        body = self.cleaned_data.get('body', '').strip()
        if len(body) < 3:
            raise forms.ValidationError('Please write a comment of at least 3 characters.')
        return body

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        if not name:
            raise forms.ValidationError('Please enter your name.')
        return name
