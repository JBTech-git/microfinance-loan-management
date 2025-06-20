from django import forms
from django.contrib.auth.forms import UserCreationForm, PasswordChangeForm, AuthenticationForm
from django.contrib.auth import authenticate
from .models import HeadquarterEmployee, Role, Branch

class HQEmployeeRegistrationForm(UserCreationForm):
    class Meta:
        model = HeadquarterEmployee
        fields = ('email', 'username', 'password1', 'password2', 'phone_number', 'address')
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].widget.attrs.update({'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent'})
        self.fields['username'].widget.attrs.update({'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent'})
        self.fields['password1'].widget.attrs.update({'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent'})
        self.fields['password2'].widget.attrs.update({'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent'})
        self.fields['phone_number'].widget.attrs.update({'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent'})
        self.fields['address'].widget.attrs.update({'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent'})

class HQPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['old_password'].widget.attrs.update({'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent'})
        self.fields['new_password1'].widget.attrs.update({'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent'})
        self.fields['new_password2'].widget.attrs.update({'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent'})

class HQAuthenticationForm(AuthenticationForm):
    def clean(self):
        username = self.cleaned_data.get('username')
        password = self.cleaned_data.get('password')

        if username is not None and password:
            self.user_cache = authenticate(
                self.request,
                username=username,
                password=password,
            )
            if self.user_cache is None:
                raise self.get_invalid_login_error()
            else:
                self.confirm_login_allowed(self.user_cache)

        return self.cleaned_data

    def confirm_login_allowed(self, user):
        if not user.is_active:
            raise forms.ValidationError(
                self.error_messages['inactive'],
                code='inactive',
            )
        if not (user.is_superuser or isinstance(user, HeadquarterEmployee)):
            raise forms.ValidationError(
                "You must be a superuser or a HeadquarterEmployee admin to access this page.",
                code='permission_denied',
            )

class RoleUserRegistrationForm(UserCreationForm):
    role = forms.ModelChoiceField(
        queryset=Role.objects.all(),
        required=True,
        empty_label="Select a role"
    )
    email = forms.EmailField(required=True)
    phone_number = forms.CharField(max_length=15, required=False)
    address = forms.CharField(widget=forms.Textarea, required=False)
    is_headquater_admin = forms.BooleanField(required=False, initial=False)

    class Meta:
        model = HeadquarterEmployee
        fields = ('username', 'email', 'password1', 'password2', 'role', 'phone_number', 'address', 'is_headquater_admin')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make password fields required
        self.fields['password1'].required = True
        self.fields['password2'].required = True

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_headquater_admin = self.cleaned_data.get('is_headquater_admin', False)
        if commit:
            user.save()
        return user

class UserEditForm(RoleUserRegistrationForm):
    """Form for editing users with optional password fields"""
    is_active = forms.BooleanField(required=False, initial=True)
    
    class Meta:
        model = HeadquarterEmployee
        fields = ('username', 'email', 'password1', 'password2', 'role', 'phone_number', 'address', 'is_active', 'is_headquater_admin')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make password fields optional for editing
        self.fields['password1'].required = False
        self.fields['password2'].required = False
        
        # Update password field labels
        self.fields['password1'].label = 'Password (leave blank to keep current)'
        self.fields['password2'].label = 'Confirm Password (leave blank to keep current)'
        
        # Update help text
        self.fields['password1'].help_text = 'Leave blank to keep the current password'
        self.fields['password2'].help_text = 'Leave blank to keep the current password'

    def clean_username(self):
        username = self.cleaned_data.get('username')
        if username:
            # Check if username exists, excluding current user
            if self.instance and self.instance.pk:
                if HeadquarterEmployee.objects.filter(username=username).exclude(pk=self.instance.pk).exists():
                    raise forms.ValidationError("A user with that username already exists.")
            else:
                if HeadquarterEmployee.objects.filter(username=username).exists():
                    raise forms.ValidationError("A user with that username already exists.")
        return username

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if email:
            # Check if email exists, excluding current user
            if self.instance and self.instance.pk:
                if HeadquarterEmployee.objects.filter(email=email).exclude(pk=self.instance.pk).exists():
                    raise forms.ValidationError("A user with that email already exists.")
            else:
                if HeadquarterEmployee.objects.filter(email=email).exists():
                    raise forms.ValidationError("A user with that email already exists.")
        return email

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('password1')
        password2 = cleaned_data.get('password2')
        
        # If one password field is filled, both must be filled
        if password1 or password2:
            if not password1:
                raise forms.ValidationError("Please enter a password.")
            if not password2:
                raise forms.ValidationError("Please confirm your password.")
            if password1 != password2:
                raise forms.ValidationError("Passwords don't match.")
        
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        
        # Only set password if provided
        if self.cleaned_data.get('password1'):
            user.set_password(self.cleaned_data['password1'])
        
        if commit:
            user.save()
        return user

class RoleForm(forms.ModelForm):
    class Meta:
        model = Role
        fields = ('name', 'description', 'role_type')
        widgets = {
            'name': forms.TextInput(attrs={'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent'}),
            'description': forms.Textarea(attrs={'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent', 'rows': 3}),
            'role_type': forms.Select(attrs={'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['role_type'].choices = Role.ROLE_TYPES

        # # Group permissions by their content type
        # from django.contrib.auth.models import Permission
        # from django.contrib.contenttypes.models import ContentType
        
        # permissions = Permission.objects.all()
        # grouped_permissions = {}
        
        # for perm in permissions:
        #     content_type = ContentType.objects.get(id=perm.content_type_id)
        #     group_name = content_type.model_class().__name__ if content_type.model_class() else content_type.name
        #     if group_name not in grouped_permissions:
        #         grouped_permissions[group_name] = []
        #     grouped_permissions[group_name].append(perm)
        
        # self.fields['permissions'].choices = [
        #     (group, [(p.id, p.name) for p in perms])
        #     for group, perms in grouped_permissions.items()
        # ]

class BranchForm(forms.ModelForm):
    class Meta:
        model = Branch
        fields = ['branch_name', 'address_line_1', 'address_line_2', 'contact_number', 'email', 'manager_id', 'status']
        widgets = {
            'branch_name': forms.TextInput(attrs={
                'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent',
            }),
            'address_line_1': forms.TextInput(attrs={
                'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent',
            }),
            'address_line_2': forms.TextInput(attrs={
                'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent',
            }),
            'contact_number': forms.TextInput(attrs={
                'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent',
            }),
            'email': forms.EmailInput(attrs={
                'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent',
            }),
            'manager_id': forms.TextInput(attrs={
                'class': 'mt-1 w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent',
            }),
            'status': forms.CheckboxInput(attrs={
                'class': 'form-checkbox h-5 w-5 text-primary rounded border-gray-300 focus:ring-primary dark:border-form-strokedark dark:bg-form-input',
            })
        }

    def save(self, commit=True, created_by=None):
        instance = super().save(commit=False)
        if created_by:
            instance.created_by = created_by
        if commit:
            instance.save()
        return instance

    def clean(self):
        cleaned_data = super().clean()
        branch_name = cleaned_data.get('branch_name')
        email = cleaned_data.get('email')

        if not branch_name:
            self.add_error('branch_name', 'Branch name is required')

        if not email:
            self.add_error('email', 'Email is required')

        return cleaned_data
