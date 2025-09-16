from django.core.management.base import BaseCommand
from branch.models import BranchPermission, BranchRole
from headquater.models import Branch

class Command(BaseCommand):
    help = 'Sets up initial branch permissions and roles'

    def handle(self, *args, **options):
        self.stdout.write('Setting up branch permissions...')
        
        # Define common permissions for branch operations
        PERMISSIONS = [
            # Branch operations
            ('view_branch_settings', 'Can view settings'),
            ('change_branch_settings', 'Can change settings'),
            ('view_branch_wallet', 'Can view wallet'),
            ('change_branch_wallet', 'Can chnage wallet'),

            # Staff operations
            ('add_branch_employee', 'Can add employee'),
            ('view_branch_employee', 'Can view employee'),
            ('change_branch_employee', 'Can change employee'),
            ('delete_branch_employee', 'Can delete employee'),

            # Agent operations
            ('add_agent', 'Can add agent'),
            ('view_agent', 'Can view agent'),
            ('change_agent', 'Can change agent'),
            ('delete_agent', 'Can delete agent'),

            # Loan related permissions
            ('view_loans', 'Can view loan applications'),
            ('add_loan', 'Can add new loan applications'),
            ('approve_loan', 'Can approve loan applications'),
            ('reject_loan', 'Can reject loan applications'),
            ('disburse_loan', 'Can disburse approved loans'),
            ('collect_emi', 'Can collect emi'),
            ('close_loan', 'Can close loan'),
            
            # Customer related permissions
            ('view_customers', 'Can view customer information'),
            ('add_customer', 'Can add new customers'),
            ('edit_customer', 'Can edit customer information'),
            
            # Payment related permissions
            ('record_payment', 'Can record loan payments'),
            ('verify_payment', 'Can verify payments'),
            ('process_refund', 'Can process refunds'),
            
            # Reports related permissions
            ('view_reports', 'Can view reports'),
            ('export_reports', 'Can export reports'),
            
        ]

        # Create permissions
        created_permissions = {}
        for codename, name in PERMISSIONS:
            perm, created = BranchPermission.objects.get_or_create(
                codename=codename,
                defaults={'name': name}
            )
            created_permissions[codename] = perm
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created permission: {name}'))

        # Define roles and their permissions
        ROLES = {
            'Branch Manager': [
                'view_loans', 'add_loan', 'approve_loan', 'reject_loan', 'disburse_loan',
                'view_customers', 'add_customer', 'edit_customer',
                'record_payment', 'verify_payment', 'process_refund',
                'view_reports', 'export_reports',
                'manage_branch_staff', 'manage_branch_settings'
            ],
            'Loan Officer': [
                'view_loans', 'add_loan', 'view_customers', 'add_customer', 'edit_customer',
                'record_payment', 'view_reports'
            ],
            'Collection Agent': [
                'view_loans', 'view_customers', 'record_payment', 'verify_payment'
            ],
            'Accountant': [
                'view_loans', 'view_customers', 'record_payment', 'verify_payment',
                'process_refund', 'view_reports', 'export_reports'
            ]
        }

        # Create roles and assign permissions
        for role_name, permission_codenames in ROLES.items():
            role, created = BranchRole.objects.get_or_create(
                name=role_name,
                defaults={'description': f'{role_name} role with appropriate permissions'}
            )
            
            # Clear existing permissions to ensure clean state
            role.permissions.clear()
            
            # Add new permissions
            for codename in permission_codenames:
                if codename in created_permissions:
                    role.permissions.add(created_permissions[codename])
            
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created role: {role_name}'))
                self.stdout.write(f'   - Assigned permissions: {len(permission_codenames)}')
            else:
                self.stdout.write(self.style.SUCCESS(f'Updated role: {role_name}'))
                self.stdout.write(f'   - Updated permissions: {len(permission_codenames)}')

        self.stdout.write(self.style.SUCCESS('Successfully set up branch permissions and roles!'))
