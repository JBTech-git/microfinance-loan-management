from django.core.management.base import BaseCommand
from branch.models import BranchPermission, BranchRole
from headquater.models import Branch
from collections import OrderedDict

class Command(BaseCommand):
    help = 'Sets up initial branch permissions and roles'

    def handle(self, *args, **options):
        self.stdout.write('Setting up branch permissions...')
        
        # Define common permissions for branch operations with groups
        PERMISSION_GROUPS = [
            ('Branch Operations', {
                'group': 'branch',
                'permissions': [
                    ('view_branch_settings', 'Can view settings'),
                    ('change_branch_settings', 'Can change settings'),
                    ('view_branch_wallet', 'Can view wallet'),
                    ('change_branch_wallet', 'Can change wallet'),
                ]
            }),
            ('Role Management', {
                'group': 'role',
                'permissions': [
                    ('add_branch_role', 'Can add role'),
                    ('view_branch_role', 'Can view role'),
                    ('change_branch_role', 'Can change role'),
                    ('delete_branch_role', 'Can delete role'),
                ]
            }),
            ('Staff Management', {
                'group': 'staff',
                'permissions': [
                    ('add_branch_employee', 'Can add employee'),
                    ('view_branch_employee', 'Can view employee'),
                    ('change_branch_employee', 'Can change employee'),
                    ('delete_branch_employee', 'Can delete employee'),
                ]
            }),
            ('Agent Management', {
                'group': 'agent',
                'permissions': [
                    ('add_agent', 'Can add agent'),
                    ('view_agent', 'Can view agent'),
                    ('change_agent', 'Can change agent'),
                    ('delete_agent', 'Can delete agent'),
                ]
            }),
            ('Loan Management', {
                'group': 'loan',
                'permissions': [
                    ('view_loans', 'Can view loan applications'),
                    ('add_loan', 'Can add new loan applications'),
                    ('approve_loan', 'Can approve loan applications'),
                    ('reject_loan', 'Can reject loan applications'),
                    ('disburse_loan', 'Can disburse approved loans'),
                    ('collect_emi', 'Can collect emi'),
                    ('close_loan', 'Can close loan'),
                ]
            }),
            ('Customer Management', {
                'group': 'customer',
                'permissions': [
                    ('view_customers', 'Can view customer information'),
                    ('add_customer', 'Can add new customers'),
                    ('edit_customer', 'Can edit customer information'),
                ]
            }),
            ('Payment Processing', {
                'group': 'payment',
                'permissions': [
                    ('record_payment', 'Can record loan payments'),
                    ('verify_payment', 'Can verify payments'),
                    ('process_refund', 'Can process refunds'),
                ]
            }),
            ('Reports', {
                'group': 'report',
                'permissions': [
                    ('view_reports', 'Can view reports'),
                    ('export_reports', 'Can export reports'),
                ]
            }),
        ]

        # Create permissions
        created_permissions = {}
        for group_name, group_data in PERMISSION_GROUPS:
            group_code = group_data['group']
            self.stdout.write(self.style.MIGRATE_HEADING(f"\n{group_name}:"))
            
            for codename, name in group_data['permissions']:
                perm, created = BranchPermission.objects.update_or_create(
                    codename=codename,
                    defaults={
                        'name': name,
                        'group': group_code
                    }
                )
                created_permissions[codename] = perm
                status = self.style.SUCCESS('CREATED') if created else self.style.NOTICE('UPDATED')
                self.stdout.write(f"  {name}: {status}")

        # Define roles and their permissions
        ROLES = {
            'Branch Manager': [
                # Branch
                'view_branch_settings', 'change_branch_settings',
                'view_branch_wallet', 'change_branch_wallet',
                # Role
                'view_branch_role',
                # Staff
                'add_branch_employee', 'view_branch_employee', 'change_branch_employee',
                # Agent
                'add_agent', 'view_agent', 'change_agent',
                # Loan
                'view_loans', 'add_loan', 'approve_loan', 'reject_loan', 'disburse_loan',
                # Customer
                'view_customers', 'add_customer', 'edit_customer',
                # Payment
                'record_payment', 'verify_payment', 'process_refund',
                # Reports
                'view_reports', 'export_reports',
            ],
            'Loan Officer': [
                'view_loans', 'add_loan',
                'view_customers', 'add_customer', 'edit_customer',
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
        self.stdout.write(self.style.MIGRATE_HEADING("\nSetting up roles:"))
        for role_name, permission_codenames in ROLES.items():
            role, created = BranchRole.objects.get_or_create(
                name=role_name,
                defaults={'description': f'{role_name} role with appropriate permissions'}
            )
            
            # Get permission objects that exist
            permissions_to_add = []
            for codename in permission_codenames:
                if codename in created_permissions:
                    permissions_to_add.append(created_permissions[codename])
                else:
                    self.stdout.write(
                        self.style.WARNING(f"  Warning: Permission '{codename}' not found for role '{role_name}'")
                    )
            
            # Clear and set new permissions
            role.permissions.clear()
            if permissions_to_add:
                role.permissions.add(*permissions_to_add)
            
            status = self.style.SUCCESS('CREATED') if created else self.style.NOTICE('UPDATED')
            self.stdout.write(f"\n{role_name} - {status}")
            self.stdout.write(f"  Assigned {len(permissions_to_add)} permissions")
            if not created:
                self.stdout.write(self.style.SUCCESS("  ✓ Permissions updated"))

        self.stdout.write(self.style.SUCCESS('\nSuccessfully set up branch permissions and roles!'))