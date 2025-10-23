from django import forms
from .models import TesterFeedback


class TesterFeedbackForm(forms.ModelForm):
    """Form for collecting feedback from Google Play Store testers"""
    
    class Meta:
        model = TesterFeedback
        fields = [
            'tester_name', 'tester_email', 'device_info', 'app_version',
            'feedback_type', 'rating', 'subject', 'description', 'steps_to_reproduce'
        ]
        widgets = {
            'tester_name': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Your display name (optional)'
            }),
            'tester_email': forms.EmailInput(attrs={
                'class': 'form-input',
                'placeholder': 'your.email@example.com (optional)'
            }),
            'device_info': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'e.g., Samsung Galaxy S21, Android 12'
            }),
            'app_version': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'e.g., 1.2.3'
            }),
            'feedback_type': forms.Select(attrs={
                'class': 'form-select'
            }),
            'rating': forms.Select(attrs={
                'class': 'form-select'
            }),
            'subject': forms.TextInput(attrs={
                'class': 'form-input',
                'placeholder': 'Brief summary of your feedback (optional)',
                'maxlength': 200
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-textarea',
                'placeholder': 'Please provide detailed feedback... (optional)',
                'rows': 6
            }),
            'steps_to_reproduce': forms.Textarea(attrs={
                'class': 'form-textarea',
                'placeholder': '1. Open the app\n2. Navigate to...\n3. Tap on...',
                'rows': 4
            })
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Add help text and customize field labels
        self.fields['tester_name'].label = 'Your Name (Optional)'
        self.fields['tester_email'].label = 'Email Address (Optional)'
        self.fields['device_info'].label = 'Device Information (Optional)'
        self.fields['device_info'].help_text = 'Help us understand your device setup'
        self.fields['app_version'].label = 'App Version (Optional)'
        self.fields['app_version'].help_text = 'Which version of the app are you testing?'
        self.fields['feedback_type'].label = 'Feedback Type (Optional)'
        self.fields['rating'].label = 'Overall Rating (Optional)'
        self.fields['rating'].help_text = 'Rate your overall experience'
        self.fields['subject'].label = 'Subject (Optional)'
        self.fields['description'].label = 'Description (Optional)'
        self.fields['steps_to_reproduce'].label = 'Steps to Reproduce (Optional)'
        self.fields['steps_to_reproduce'].help_text = 'Only needed for bug reports'
        
        # Make all fields optional
        for field_name in self.fields:
            self.fields[field_name].required = False
    
    def clean_tester_email(self):
        email = self.cleaned_data.get('tester_email')
        if email:
            email = email.lower().strip()
        return email
    
    def clean_tester_name(self):
        name = self.cleaned_data.get('tester_name')
        if name:
            name = name.strip()
        return name
    
    def clean_subject(self):
        subject = self.cleaned_data.get('subject')
        if subject:
            subject = subject.strip()
        return subject
