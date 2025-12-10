from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
from .models import Article, Newsletter, Publisher

User = get_user_model()


class CustomUserCreationForm(UserCreationForm):
    role = forms.ChoiceField(choices=User.Role.choices, required=True)
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=False)
    last_name = forms.CharField(max_length=30, required=False)
    
    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'role', 'password1', 'password2')
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].help_text = 'Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only.'
        self.fields['password1'].help_text = 'Your password must contain at least 8 characters.'
    
    def clean(self):
        cleaned_data = super().clean()
        return cleaned_data
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = self.cleaned_data['role']
        if commit:
            user.save()
        return user


class ArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = ['title', 'content', 'publisher']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter article title'
            }),
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 15,
                'placeholder': 'Write your article content here...'
            }),
            'publisher': forms.Select(attrs={
                'class': 'form-control'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user and self.user.is_journalist:
            self.fields['publisher'].queryset = Publisher.objects.filter(
                journalists=self.user
            ) | Publisher.objects.none()
            self.fields['publisher'].required = False
            self.fields['publisher'].empty_label = "Independent (No Publisher)"
    
    def clean(self):
        cleaned_data = super().clean()
        if self.user and not self.user.is_journalist:
            raise forms.ValidationError("Only journalists can create articles.")
        return cleaned_data


class NewsletterForm(forms.ModelForm):
    class Meta:
        model = Newsletter
        fields = ['title', 'content', 'publisher']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter newsletter title'
            }),
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 15,
                'placeholder': 'Write your newsletter content here...'
            }),
            'publisher': forms.Select(attrs={
                'class': 'form-control'
            }),
        }
    
    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        
        if self.user and self.user.is_journalist:
            self.fields['publisher'].queryset = Publisher.objects.filter(
                journalists=self.user
            ) | Publisher.objects.none()
            self.fields['publisher'].required = False
            self.fields['publisher'].empty_label = "Independent (No Publisher)"


class SubscriptionForm(forms.Form):
    publisher_id = forms.IntegerField(required=False, widget=forms.HiddenInput())
    journalist_id = forms.IntegerField(required=False, widget=forms.HiddenInput())
    action = forms.ChoiceField(
        choices=[('subscribe', 'Subscribe'), ('unsubscribe', 'Unsubscribe')],
        widget=forms.HiddenInput()
    )
