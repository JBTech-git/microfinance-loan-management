from django.urls import path
from django.views.generic import RedirectView, TemplateView
from .views import (
    AgentDashboardView,
    AgentProfileView,
    AgentLoginAPI,
    AgentLoginPageView,
    AgentLogoutView,
    change_password,
    agent_info_api,
    agent_image_update_api,
    AgentDashboardStatsAPI,
)
from loan.views import ( LoanApplicationView, NewLoanApplication,
 LoanApplicationEdit, NewLoanApplicationAPI, AgentApplicationDetailView, DocumentReuploadAPI,
 LoanRejectApplication, LoanApproveApplication, LoanDocumentRequest, LoanApplicationAPI,
LoanDocumentRequestAPI, LoanRejectApplicationAPI, LoanApproveApplicationAPI, AgentApplicationDetailAPI, 
ApplicationTrackingAPI, LoanCategoryListAPI, LoanTenureListAPI, OverdueEmiCollectView, EmiCollectView, CollectedEMIView, EmiCollectionListAPIView,
EmiCollectedAPIView, GetEmiCollectionDetailAPI, EmiLateFeeAPIView, EmiRescheduleLateFeeAPIView, AssignedEMIView,
AgentEmiStatementAPIView, AgentLoanEmiCollectedAPIView, AgentLoanRemainingAPIView,
SaveDraftAPI, GetDraftAPI, DeleteDraftAPI, GetEmiCollectedDetailAPI, NextEmiForLoanAPIView,
)
from loan.viewsapi import AssignedEmiListAPIView, OverdueEmiList
app_name = 'agent'

# handler403 = permission_denied_view

urlpatterns = [
    # Show login page for GET, API login for POST
    path('', AgentLoginPageView.as_view(), name='home'),
    path('login/', AgentLoginPageView.as_view(), name='login'),
    path('logout/', AgentLogoutView.as_view(), name='agent_logout'),

    # Dashboard (requires authentication)
    path('dashboard/', AgentDashboardView.as_view(), name='dashboard'),
    path('profile/', AgentProfileView.as_view(), name='profile'),

    # REST API login endpoint
    path('api/login/', AgentLoginAPI.as_view(), name='api_login'),
    path('api/change-password', change_password, name='api_change_password'),
    path('api/agent-info/', agent_info_api, name='agent_info_api'),
    path('api/image-update/', agent_image_update_api, name='agent_image_update_api'),
    path('api/dashboard-stats/', AgentDashboardStatsAPI.as_view(), name='agent_dashboard_stats'),

    # customer loan #
    path('new-application/', NewLoanApplication.as_view(), name='new_application'),

    path('application/', LoanApplicationView.as_view(), name='loan_applications'),
    path('document-request/', LoanDocumentRequest.as_view(), name='loan_document_request'),
    path('reject-application/', LoanRejectApplication.as_view(), name='loan_reject_application'),
    path('approve-application/', LoanApproveApplication.as_view(), name='loan_approve_application'),
    path('application-detail/<str:customer_id>/', AgentApplicationDetailView.as_view(), name='application_detail'),

    # API views
    path('api/application/', NewLoanApplicationAPI.as_view(), name='api_loan_application'),
    path('api/loan-applications/', LoanApplicationAPI.as_view(), name='api_loan_applications'),
    path('api/document-requests/', LoanDocumentRequestAPI.as_view(), name='api_document_requests'),
    path('api/document-reupload/', DocumentReuploadAPI.as_view(), name='api_document_reupload'),
    path('api/rejected-applications/', LoanRejectApplicationAPI.as_view(), name='api_rejected_applications'),
    path('api/approved_application/', LoanApproveApplicationAPI.as_view(), name='api_approved_application'),
    path('api/application-detail/<str:customer_id>/', AgentApplicationDetailAPI.as_view(), name='api_application_detail'),
    path('api/application-tracking/<str:loan_ref_no>/', ApplicationTrackingAPI.as_view(), name='api_application_tracking'),
    path('api/loan-category', LoanCategoryListAPI.as_view(), name='loan_category_list_api'),
    path('api/loan-tenure', LoanTenureListAPI.as_view(), name='loan_tenure_list_api'),

    # In your main urls.py or loan/urls.py
    path('api/save-draft/', SaveDraftAPI.as_view(), name='save_draft'),
    path('api/get-draft/', GetDraftAPI.as_view(), name='get_draft'),
    path('api/delete-draft/', DeleteDraftAPI.as_view(), name='delete_draft'),
]

urlpatterns += [
    path('api/edit-customer/<str:customer_id>/', LoanApplicationEdit.as_view(), name='api_edit_customer'),
]

# for EMI collection #
urlpatterns += [
    path('overdue-emi', OverdueEmiCollectView.as_view(), name='overdue_emi'),
    path('emi-collect/', EmiCollectView.as_view(), name='emi_collect_view'),
    path('collected-emi/', CollectedEMIView.as_view(), name='collect_emi_view'),
    path('assigned-emi/', AssignedEMIView.as_view(), name='assigned_emi_view'),

    path('api/overdue-emis/', OverdueEmiList.as_view(), name='api_overdue_emis'),
    path('api/emi-collection-list/', EmiCollectionListAPIView.as_view(), name='api_emi_collection_List'),
    path('api/emi-collected/', EmiCollectedAPIView.as_view(), name='api_emi_collected'),
    path('api/emi-collected-detail/', GetEmiCollectionDetailAPI.as_view(), name='api_emi_collected_details'),
    path('api/collect-emi-detail/<str:collected_id>/', GetEmiCollectedDetailAPI.as_view(), name='api_collect_emi_detail'),
    path('api/assigned-emis/', AssignedEmiListAPIView.as_view(), name='api_assigned_emis'),
    # path('api/emi-collection-reject/', AgentEmiRejectAPIView.as_view(), name='api_emi_collection_reject'),
    path('api/emi-late-fee/<int:emi_id>/', EmiLateFeeAPIView.as_view(), name='api_emi_late_fee'),
    path('api/reschedule-emi-late-fee/<int:res_emi_id>/', EmiRescheduleLateFeeAPIView.as_view(), name='api_reschedule_emi_late_fee'),

    path('api/emi-statement/', AgentEmiStatementAPIView.as_view(), name='agent_api_emi_statement'),
    path('api/loan-emi-collected/<str:loan_ref_no>/', AgentLoanEmiCollectedAPIView.as_view(), name='agent_api_loan_emi_collected'),
    path('api/loan-emi-remaining/<str:loan_ref_no>/', AgentLoanRemainingAPIView.as_view(), name='agent_api_loan_emi_remaining'),
    path('api/next-emi/<str:loan_ref_no>/', NextEmiForLoanAPIView.as_view(), name='api_next_emi_for_loan'),
]