from django import forms

class AdminGateForm(forms.Form):
    password = forms.CharField(
        label='Admin Panel Password',
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Enter admin password',
            'autocomplete': 'current-password'
        })
    )
