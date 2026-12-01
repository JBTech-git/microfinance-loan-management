import json
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.hashers import make_password

from headquater.models import HeadquarterEmployee, Branch
from branch.models import BranchEmployee, BranchRole, BranchPermission
from agent.models import Agent
from loan.models import LoanApplication, CustomerDetail, LoanApplicationDraft


class SecurityRegressionTests(TestCase):
    def setUp(self):
        self.client = Client()

        # HQ users: one admin, one non-admin analyst without loan perms
        self.hq_admin = HeadquarterEmployee.objects.create_user(
            username='hqadmin',
            email='hqadmin@jaynovix.test',
            password='StrongPassword123!',
            is_headquater_admin=True,
        )
        self.hq_analyst = HeadquarterEmployee.objects.create_user(
            username='hqanalyst',
            email='hqanalyst@jaynovix.test',
            password='StrongPassword123!',
            is_headquater_admin=False,
        )

        # Two branches
        self.branch_a = Branch.objects.create(
            branch_name='Branch Alpha',
            email='alpha@jaynovix.test',
            contact_number='9000000001',
        )
        self.branch_b = Branch.objects.create(
            branch_name='Branch Beta',
            email='beta@jaynovix.test',
            contact_number='9000000002',
        )

        # Branch A manager & regular employee without approve_loan perm
        self.branch_a_mgr = BranchEmployee.objects.create(
            branch=self.branch_a,
            is_manager=True,
            email='mgrab@jaynovix.test',
            first_name='Mgr',
            last_name='Alpha',
            phone_number='9111111111',
            password=make_password('Pass1234!'),
            gov_id_number='GOV-MGR-A',
            is_active=True,
        )
        self.branch_a_clerk = BranchEmployee.objects.create(
            branch=self.branch_a,
            is_manager=False,
            email='clerk@jaynovix.test',
            first_name='Clerk',
            last_name='Alpha',
            phone_number='9222222222',
            password=make_password('Pass1234!'),
            gov_id_number='GOV-CLK-A',
            is_active=True,
        )
        self.branch_b_mgr = BranchEmployee.objects.create(
            branch=self.branch_b,
            is_manager=True,
            email='mgrb@jaynovix.test',
            first_name='Mgr',
            last_name='Beta',
            phone_number='9333333333',
            password=make_password('Pass1234!'),
            gov_id_number='GOV-MGR-B',
            is_active=True,
        )

        # Agent in Branch A
        self.agent_a = Agent.objects.create(
            full_name='Agent Alpha',
            email='agenta@jaynovix.test',
            phone='9444444444',
            password_hash=make_password('Pass1234!'),
            branch=self.branch_a,
            area='Zone A',
            status='active',
        )

        # Customer & Loan in Branch A
        self.customer_a = CustomerDetail.objects.create(
            full_name='Customer One',
            date_of_birth='1990-01-01',
            gender='male',
            contact='9555555555',
            adhar_number='123412341234',
            pan_number='ABCDE1234F',
            agent=self.agent_a,
            branch=self.branch_a,
        )
        self.loan_a = LoanApplication.objects.create(
            customer=self.customer_a,
            branch=self.branch_a,
            agent=self.agent_a,
            status='pending',
        )
        self.customer_a.loan_application = self.loan_a
        self.customer_a.save(update_fields=['loan_application'])

    def test_hq_document_request_requires_auth_and_permission(self):
        url = reverse('hq:hq_document_request_api')
        payload = json.dumps({
            'loan_ref_no': self.loan_a.loan_ref_no,
            'document_type': 'id_proof',
            'reason': 'blurred',
        })
        # Unauthenticated blocked
        resp = self.client.post(url, data=payload, content_type='application/json')
        self.assertIn(resp.status_code, (302, 403))

        # Non-admin HQ analyst without permission blocked
        self.client.force_login(self.hq_analyst)
        resp = self.client.post(url, data=payload, content_type='application/json')
        self.assertEqual(resp.status_code, 403)

    def test_hq_loan_review_requires_permission(self):
        url = reverse('hq:hq_loan_review', kwargs={'loan_ref_no': self.loan_a.loan_ref_no})
        self.client.force_login(self.hq_analyst)
        resp = self.client.post(url, {'action': 'approve'})
        self.assertEqual(resp.status_code, 403)

    def test_draft_apis_block_unauthenticated_and_idor(self):
        save_url = reverse('agent:save_draft')
        get_url = reverse('agent:get_draft')
        del_url = reverse('agent:delete_draft')

        # Unauthenticated blocked
        resp = self.client.post(save_url, data=json.dumps({
            'user_id': self.agent_a.agent_id,
            'user_type': 'agent',
            'draft_data': {'full_name': 'Leak'},
        }), content_type='application/json')
        self.assertEqual(resp.status_code, 403)

        # Authenticated as Branch B manager cannot read/overwrite Agent A's draft
        session = self.client.session
        session['logged_user_id'] = self.branch_b_mgr.id
        session.save()

        LoanApplicationDraft.objects.create(
            user_id=self.agent_a.agent_id,
            user_type='agent',
            draft_data={'secret': 'aadhaar-1234'},
        )
        resp = self.client.get(get_url, {'user_id': self.agent_a.agent_id, 'user_type': 'agent'})
        self.assertEqual(resp.status_code, 403)

        resp = self.client.delete(del_url, data=json.dumps({
            'user_id': self.agent_a.agent_id,
            'user_type': 'agent',
        }), content_type='application/json')
        self.assertEqual(resp.status_code, 403)

    def test_new_loan_application_requires_auth(self):
        url = reverse('agent:api_loan_application')
        resp = self.client.post(url, {'full_name': 'Unauth'})
        self.assertEqual(resp.status_code, 403)

    def test_branch_approve_blocks_cross_branch_idor_and_unprivileged_clerk(self):
        url = reverse('branch:api_approve_application')

        # Unprivileged clerk in Branch A blocked
        session = self.client.session
        session['logged_user_id'] = self.branch_a_clerk.id
        session.save()
        resp = self.client.post(url, data=json.dumps({'customer_id': self.customer_a.customer_id}), content_type='application/json')
        self.assertEqual(resp.status_code, 403)

        # Manager in Branch B cannot approve Branch A customer
        session = self.client.session
        session['logged_user_id'] = self.branch_b_mgr.id
        session.save()
        resp = self.client.post(url, data=json.dumps({'customer_id': self.customer_a.customer_id}), content_type='application/json')
        self.assertEqual(resp.status_code, 404)
