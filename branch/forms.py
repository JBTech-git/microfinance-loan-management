from django import forms
from .models import BranchRole, BranchPermission

class BranchRoleForm(forms.ModelForm):
    class Meta:
        model = BranchRole
        fields = ['name', 'description', 'is_active', 'branch', 'permissions']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 dark:bg-gray-800 dark:border-gray-700 dark:text-white'}),
            'description': forms.Textarea(attrs={'rows': 2, 'class': 'mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 dark:bg-gray-800 dark:border-gray-700 dark:text-white'}),
            'permissions': forms.CheckboxSelectMultiple(attrs={'class': 'mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 dark:bg-gray-800 dark:border-gray-700 dark:text-white'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make branch field not required since it can be null for global roles
        self.fields['branch'].required = False
        # Order permissions by name
        self.fields['permissions'].queryset = BranchPermission.objects.all().order_by('name')
        
        # Add CSS classes to form fields
        # for field_name, field in self.fields.items():
        #     if field_name != 'permissions':
        #         field.widget.attrs.update({'class': 'form-input w-full'})
        #     if field_name == 'is_active':
        #         field.widget.attrs.update({'class': 'form-checkbox'})

