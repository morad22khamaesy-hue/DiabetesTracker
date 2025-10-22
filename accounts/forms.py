from django import forms
from django.core.validators import RegexValidator
from django.contrib.auth import authenticate

from .models import User

# ===== Validators =====
letters_only = RegexValidator(
    regex=r'^[A-Za-z]+$',
    message='Letters only (A–Z).',
    code='letters_only'
)

id_9_digits = RegexValidator(
    regex=r'^\d{9}$',
    message='ID must be exactly 9 digits.',
    code='id_9_digits'
)

username_letters_only = RegexValidator(
    regex=r'^[A-Za-z]+$',
    message='Username must contain letters only (A–Z).',
    code='username_letters_only'
)


# ===== Register Form =====
class RegisterForm(forms.ModelForm):
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Enter password',
            'autocomplete': 'new-password'
        })
    )
    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Confirm password',
            'autocomplete': 'new-password'
        })
    )

    class Meta:
        model = User
        fields = [
            'username', 'first_name', 'last_name', 'email',
            'national_id', 'date_of_birth',
            'role', 'health_fund', 'treating_doctor'
        ]
        widgets = {
            'username': forms.TextInput(attrs={
                'placeholder': 'Username (letters only)',
                'pattern': r'[A-Za-z]+',
                'title': 'Letters only (A–Z).'
            }),
            'first_name': forms.TextInput(attrs={
                'placeholder': 'First name (letters only)',
                'pattern': r'[A-Za-z]+',
                'title': 'Letters only (A–Z).'
            }),
            'last_name': forms.TextInput(attrs={
                'placeholder': 'Last name (letters only)',
                'pattern': r'[A-Za-z]+',
                'title': 'Letters only (A–Z).'
            }),
            'email': forms.EmailInput(attrs={'placeholder': 'Email (valid address)'}),
            'national_id': forms.TextInput(attrs={
                'placeholder': '9-digit ID',
                'pattern': r'\d{9}',
                'maxlength': '9',
                'title': 'Exactly 9 digits.'
            }),
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'role': forms.Select(),
            'health_fund': forms.Select(),
            'treating_doctor': forms.Select()
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Letters/digits validators
        self.fields['username'].validators.append(username_letters_only)
        self.fields['first_name'].validators.append(letters_only)
        self.fields['last_name'].validators.append(letters_only)
        self.fields['national_id'].validators.append(id_9_digits)

        # Doctors list depends on selected health fund (text field)
        self.fields['treating_doctor'].queryset = User.objects.none()
        fund_val = None
        if 'health_fund' in self.data:
            fund_val = self.data.get('health_fund')
        elif self.instance.pk:
            fund_val = getattr(self.instance, 'health_fund', None)

        if fund_val:
            self.fields['treating_doctor'].queryset = User.objects.filter(
                role='DOCTOR', health_fund=fund_val
            ).order_by('first_name', 'last_name')

    def clean_username(self):
        username = self.cleaned_data.get('username', '')
        username_letters_only(username)
        return username

    def clean_first_name(self):
        fn = self.cleaned_data.get('first_name', '')
        letters_only(fn)
        return fn

    def clean_last_name(self):
        ln = self.cleaned_data.get('last_name', '')
        letters_only(ln)
        return ln

    def clean_national_id(self):
        nid = self.cleaned_data.get('national_id', '')
        id_9_digits(nid)
        return nid

    def clean(self):
        cleaned = super().clean()
        role = cleaned.get('role')
        fund = cleaned.get('health_fund')
        doctor = cleaned.get('treating_doctor')

        # Passwords match
        p1 = cleaned.get('password1')
        p2 = cleaned.get('password2')
        if p1 and p2 and p1 != p2:
            self.add_error('password2', 'Passwords do not match.')

        # Role logic
        if role == 'PATIENT':
            if not fund:
                self.add_error('health_fund', 'Health fund is required for patients.')
            if doctor and fund and getattr(doctor, 'health_fund', None) != fund:
                self.add_error('treating_doctor', 'Doctor must belong to the selected health fund.')
        elif role == 'DOCTOR':
            cleaned['treating_doctor'] = None

        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
            self.save_m2m()
        return user


# ===== Login Form =====
class LoginForm(forms.Form):
    username = forms.CharField(
        label='Username',
        widget=forms.TextInput(attrs={
            'placeholder': 'Username (letters only)',
            'pattern': r'[A-Za-z]+',
            'title': 'Letters only (A–Z).'
        }),
        validators=[username_letters_only]
    )
    password = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Enter password',
            'autocomplete': 'current-password'
        })
    )

    def clean(self):
        cleaned = super().clean()
        username = cleaned.get('username')
        password = cleaned.get('password')
        if username and password:
            user = authenticate(username=username, password=password)
            if not user:
                raise forms.ValidationError('Invalid username or password.')
        return cleaned


# ===== Profile Form =====
class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = [
            'first_name', 'last_name', 'username', 'email',
            'national_id', 'date_of_birth',
            'role', 'health_fund', 'treating_doctor',
            'profile_image',
        ]
        widgets = {
            'first_name': forms.TextInput(attrs={
                'placeholder': 'First name (letters only)',
                'pattern': r'[A-Za-z]+',
                'title': 'Letters only (A–Z).'
            }),
            'last_name': forms.TextInput(attrs={
                'placeholder': 'Last name (letters only)',
                'pattern': r'[A-Za-z]+',
                'title': 'Letters only (A–Z).'
            }),
            'username': forms.TextInput(attrs={
                'placeholder': 'Username (letters only)',
                'pattern': r'[A-Za-z]+',
                'title': 'Letters only (A–Z).'
            }),
            'email': forms.EmailInput(attrs={'placeholder': 'Email (valid address)'}),
            'national_id': forms.TextInput(attrs={
                'placeholder': '9-digit ID',
                'pattern': r'\d{9}',
                'maxlength': '9',
                'title': 'Exactly 9 digits.'
            }),
            'date_of_birth': forms.DateInput(attrs={'type': 'date'}),
            'role': forms.Select(),
            'health_fund': forms.Select(),
            'treating_doctor': forms.Select(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Same validations as register
        self.fields['username'].validators.append(username_letters_only)
        self.fields['first_name'].validators.append(letters_only)
        self.fields['last_name'].validators.append(letters_only)
        self.fields['national_id'].validators.append(id_9_digits)

        # Doctors list filtered by text health_fund
        self.fields['treating_doctor'].queryset = User.objects.none()
        fund_val = None
        if 'health_fund' in self.data:
            fund_val = self.data.get('health_fund')
        elif self.instance:
            fund_val = getattr(self.instance, 'health_fund', None)

        if fund_val:
            self.fields['treating_doctor'].queryset = User.objects.filter(
                role='DOCTOR', health_fund=fund_val
            ).order_by('first_name', 'last_name')

    def clean_username(self):
        username = self.cleaned_data.get('username', '')
        username_letters_only(username)
        return username

    def clean_first_name(self):
        fn = self.cleaned_data.get('first_name', '')
        letters_only(fn)
        return fn

    def clean_last_name(self):
        ln = self.cleaned_data.get('last_name', '')
        letters_only(ln)
        return ln

    def clean_national_id(self):
        nid = self.cleaned_data.get('national_id', '')
        id_9_digits(nid)
        return nid

    def clean(self):
        cleaned = super().clean()
        role = cleaned.get('role')
        fund = cleaned.get('health_fund')
        doctor = cleaned.get('treating_doctor')

        if role == 'PATIENT':
            if not fund:
                self.add_error('health_fund', 'Health fund is required for patients.')
            if doctor and fund and getattr(doctor, 'health_fund', None) != fund:
                self.add_error('treating_doctor', 'Doctor must belong to the selected health fund.')
        elif role == 'DOCTOR':
            cleaned['treating_doctor'] = None

        return cleaned
