from django.db.models import manager, Q
from django.http import response
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import render
from django.views import View
from rest_framework.views import APIView
from django.views.generic import ListView
from rest_framework.response import Response
from rest_framework import status
from headquater.models import Branch
from branch.models import BranchEmployee
from agent.models import Agent
from loan.models import ( CustomerDetail, CustomerAddress, CustomerLoanDetail, CustomerDocument, DocumentRequest, 
 LoanCategory, LoanInterest, DocumentReupload, LoanApplication, LoanPeriod, LoanTenure, EmiAgentAssign, EmiCollectionDetail, LoanEMISchedule,
 LoanCloseRequest, CustomerAccount, LoanApplicationDraft
)
from agent.decorators import AgentSessionRequiredMixin
from django.views.generic import TemplateView
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from rest_framework.parsers import MultiPartParser, FormParser
from .serializers import LoanApplicationSerializer, CustomerDetailSerializer, DocumentRequestSerializer, LoanApplicationDetailSerializer, LoanApplicationListSerializer
from .serializers import ( CustomerLoanDetailSerializer, CustomerAddressSerializer, CustomerDocumentSerializer,
AgentSerializer,LoanRejectedSerializer, LoanApprovedSerializer, EMICollectSerializer, CustomerAccountSerializer, LoanEMIScheduleSerializer,
)
import re
from django.db import transaction, IntegrityError
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import time
from django.core.mail import send_mail
from django.conf import settings
from django.utils import timezone
from zoneinfo import ZoneInfo

# for PDF generation
import asyncio
from playwright.async_api import async_playwright
import subprocess
import sys
from django.shortcuts import get_object_or_404
from django.template.loader import render_to_string

class OverdueEmiList(APIView):
    """
    API endpoint that returns a list of overdue EMIs for the logged-in agent.
    """
    def get(self, request, format=None):
        agent_id = request.session.get('agent_id')
        if not agent_id:
            return Response(
                {'error': 'Agent not authenticated'}, 
                status=status.HTTP_401_UNAUTHORIZED
            )

        today = timezone.now().date()
        
        # First get the agent's assignments with basic EMI info
        overdue_assignments = (
            EmiAgentAssign.objects
            .select_related(
                'emi',
                'emi__loan_application',
                'emi__loan_application__customer',
                'emi__loan_application__customer__branch',
            )
            .filter(
                agent_id=agent_id,
                emi__paid=False,
                emi__installment_date__lt=today,
                is_active=True
            )
            .order_by('emi__installment_date')
        )

        # Get all EMI IDs from assignments to fetch their corresponding schedules
        emi_ids = [assign.emi_id for assign in overdue_assignments]
        
        # Get only the schedules that match the EMI IDs from assignments
        schedules = LoanEMISchedule.objects.filter(
            id__in=emi_ids
        ).select_related('loan_application')
        
        # Create a mapping of schedule IDs to their corresponding schedule objects
        schedule_map = {schedule.id: schedule for schedule in schedules}
        
        # Prepare the response data
        data = []
        for assignment in overdue_assignments:
            emi = assignment.emi
            loan_app = emi.loan_application
            customer = loan_app.customer
            branch = emi.loan_application.customer.branch
                        
            # Get the specific schedule for this EMI assignment
            schedule = schedule_map.get(emi.id)
            
            data.append({
                'loan_id': loan_app.loan_ref_no,
                'branch': branch.branch_name,
                'customer_id': customer.customer_id,
                'customer_name': f"{customer.full_name}".strip() or "N/A",
                'assignment_id': assignment.assignment_id,
                'emi_id': schedule.id,  # EMI Schedule ID
                'due_date': assignment.installment_date,
                'installment_amount': assignment.installment_amount,
                'principal_amount': assignment.principal_amount,
                'interest_amount': assignment.interest_amount,
                'assigned_date': assignment.assigned_at.strftime('%d-%m-%Y : %H:%M'),
                'is_active': assignment.is_active,
                'days_overdue': (today - emi.installment_date).days,
            })

        return Response({
            'status': 'success',
            'count': len(data),
            'today': today,
            'results': data
        }, status=status.HTTP_200_OK)