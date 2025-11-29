from django.urls import path
from django.views.generic import RedirectView, TemplateView
from .views import (
    DisburLoadPDF,
    BranchDashboardView,
    branch_home,
    BranchProfileView,
    profile_image_update,
    change_password,
    BranchManagerLoginAPIView,
    branch_login_page,
    branch_logout,
    NewLaonApplication,
    PendingApplicationView,
    DocumentRequestHq,
    branchApplicationRejectView,
    branchApplicationApproveView,
    PendingApplicationsAPI,
    ApplicationDetailView,
    DocumentRequestAPIView,
    DocumentReviewAPIView,
    ApproveApplicationAPIView,
    RejectApplicationAPIView,
    BranchApplicationDetailAPI,
    DocumentRequestHqAPI,
    DocumentReuploadBranchAPI,
    BranchApplicationApprovedViewByHQAPI,
    BranchApplicationRejectedViewByHQAPI,
    branch_manager_info_api,
    #### for after applied application edit ####
    LoanApplicationEdit,
    #### for disbursement ###
    DisbursedByHQView,
    DisbursedDetailByHQView,
    DisbursedFundRelease,
    DisbursedByHQAPI,
    DisbursedDetailByHQAPI,
    DisbursementSubmitAPIView,
    DisbursedFundReleaseAPI,
    GenerateLoanPDFAPI,
    ### for wallet ###
    WalletView,
    MoneyTransferToHQAPI,
    MoneyTransfer,
    AddAccount,
    # UpdateAccountBalance,
    ### for repayment ###
    RepaymentView,
    EmiStatementAPIView,
    LoanRescheduleAPIView,
    LoanRescheduleEmiListAPIView,
    EmiScheduleView,
    upcomingEMIView,
    upcomingEMIAPIView,
    AssignAgentToEMI,
    AssignAgentToRescheduleEMI,
    UnassignAgentFromEMI,
    DueEmiView,
    DueEmiAPIView,
    OverDueEmiView,
    OverDueEmiAPIView,
    ### for EMI ###
    receiveEmiDetailAPI,
    receiveRescheduleEmiDetailAPI,
    RescheduleEmiCollectedAPIView,
    GetEmiScedulePaidDataAPI,
    LoanRemainingAPI,
    loanPaidEmiCollectedAPI,
    BranchDashboardStatsAPI,
    LoanCloseRequestAPI,
    ### completed close loan ###
    CompletedLoansView, CompletedLoansAPI, AgentTodayCollectionsView,
    AgentDepositReceiveAPIView, AgentDepositPreviousAPIView,
)
from loan.views import (
    NewLoanApplicationAPI, EmiCollectedAPIView, EmiCollectionRejectAPI, 
    GetEmiCollectionDetailAPI, EmiReCollectAPI, GetEmiCollectionDetailByEmiAPI, 
    NewLaonApplicationPdf, EmiCollectedOnlyDataAPI, EmiLateFeeAPIView,
    # Draft APIs reused for branch portal
    SaveDraftAPI, GetDraftAPI, DeleteDraftAPI,
)
from .agentview import AgentCreateAPIView, AgentListAPIView, AgentUpdateAPIView, AgentListView, AgentOverviewView, AgentCreateView, AgentEditView

from .rbacview import role_list, role_create, role_edit
from .empview import employee_list, employee_create, employee_edit, employee_detail
app_name = 'branch'

# handler403 = permission_denied_view

urlpatterns = [
    # Home route - redirects based on authentication status
    path('', branch_home, name='home'),

    # Login page (frontend)
    path('login/', branch_login_page, name='branch_login_page'),

    # Branch manager logout
    path('logout/', branch_logout, name='branch_logout'),

    # Branch manager login API
    path('api/branch_manager/login/', BranchManagerLoginAPIView.as_view(), name='api_branch_manager_login'),
     path('api/manager-info/', branch_manager_info_api, name='branch_manager_info_api'),
    

    #Role & Permission Management
    path('roles/', role_list, name='role_list'),
    path('roles/create/', role_create, name='role_create'),
    path('role/<str:role_id>/edit', role_edit, name='role_edit'),
    # path('role/<str:role_id>/detail', role_create, name='role_detail'),

    #Employee Management
    path('employees/', employee_list, name='employee_list'),
    path('employees/create/', employee_create, name='employee_create'),
    path('employee/<str:employee_id>/edit', employee_edit, name='employee_edit'),
    path('employee/<str:employee_id>/detail', employee_detail, name='employee_detail'),

    # path('api/role-management/', RoleManagementAPIView.as_view(), name='api_role_management'),


    
    # Dashboard (requires authentication)
    path('dashboard/', BranchDashboardView.as_view(), name='dashboard'),
    path('api/dashboard-stats/', BranchDashboardStatsAPI.as_view(), name='api_dashboard_stats'),
    # Profile (requires authentication)
    path('profile/', BranchProfileView.as_view(), name='profile'),
    path('profile/image-update/', profile_image_update, name='profile_image_update'),
    path('api/change-password/', change_password, name='change_password'),
    
    # Agent pages (protected)
    path('agent/', AgentListView.as_view(), name='agent'),
    path('agent/create/', AgentCreateView.as_view(), name='agent_create'),
    path('agent/edit/<str:agent_id>/', AgentEditView.as_view(), name='agent_edit'),
    path('agent/overview/<str:agent_id>/', AgentOverviewView.as_view(), name='agent_overview'),
    
    ## Agent API URLs for data submit or fetch ##
    path('api/agent/create/', AgentCreateAPIView.as_view(), name='api_agent_create'),
    path('api/agent/list/', AgentListAPIView.as_view(), name='api_agent_list'),
    path('api/agent/update/<str:agent_id>/', AgentUpdateAPIView.as_view(), name='api_agent_update'),
    path('api/agent/<str:agent_id>/today-collections/', AgentTodayCollectionsView.as_view(), name='agent_today_collections'),
    path('api/agent/<str:agent_id>/deposit/receive/', AgentDepositReceiveAPIView.as_view(), name='api_agent_deposit_receive'),
    path('api/agent/<str:agent_id>/deposit/previous/', AgentDepositPreviousAPIView.as_view(), name='api_agent_deposit_previous'),

    # loan application #
    path('new-application/', NewLaonApplication.as_view(), name='new_loan_application'),
    path('loan-pending/', PendingApplicationView.as_view(), name='loan_pending_application'),
    path('document-request/', DocumentRequestHq.as_view(), name='document_request_Hq'),
    path('application-detail/<str:customer_id>/', ApplicationDetailView.as_view(), name='application_detail'),
    path('reject-application/', branchApplicationRejectView.as_view(), name='branch_application_reject_view'),
    path('approve-application/', branchApplicationApproveView.as_view(), name='branch_application_approve_view'),
    
    path('api/application/', NewLoanApplicationAPI.as_view(), name='api_loan_application'),
    path('api/pending-applications/', PendingApplicationsAPI.as_view(), name='api_pending_applications'),
    path('api/document-request/', DocumentRequestAPIView.as_view(), name='api_document_request'),
    path('api/document-review/', DocumentReviewAPIView.as_view(), name='api_document_review'),
    path('api/approve-application/', ApproveApplicationAPIView.as_view(), name='api_approve_application'),
    path('api/reject-application/', RejectApplicationAPIView.as_view(), name='api_reject_application'),
    path('api/application-detail/<str:customer_id>/', BranchApplicationDetailAPI.as_view(), name='api_application_detail'),
    path('api/document-requests-hq/', DocumentRequestHqAPI.as_view(), name='api_document_requests_hq'),
    path('api/document-reupload/', DocumentReuploadBranchAPI.as_view(), name='api_document_reupload'),

    path('api/hq_approved_applications/', BranchApplicationApprovedViewByHQAPI.as_view(),
    name='api_hq_approved_applications'),
    path('api/hq-rejected-applications/', BranchApplicationRejectedViewByHQAPI.as_view(), name='api_hq_rejected_applications'),
    path('loan/new-loan-application-pdf/', NewLaonApplicationPdf.as_view(), name='new_loan_application_pdf'),
    path('loan/loan-disbursed-pdf/', DisburLoadPDF.as_view(), name='loan_disbursed_pdf'),

]

# after applied form details edit #

urlpatterns +=[
    path('api/edit-customer/<str:customer_id>/', LoanApplicationEdit.as_view(), name='api_edit_customer'),
]

# disbursement url & api #

urlpatterns +=[
    path('disbursement/', DisbursedByHQView.as_view(), name='disbursement_list'),
    path('disbursement-details/<str:loan_ref_no>/', DisbursedDetailByHQView.as_view(), name='disbursement_detail'),
    path('disbursed-fund-release/', DisbursedFundRelease.as_view(), name='disbursed_fund_relese'),

    # API #
    path('api/disbursedbyhq/', DisbursedByHQAPI.as_view(), name='api_disbursed_by_hq'),
    path('api/disbursement-details/<str:loan_ref_no>/', DisbursedDetailByHQAPI.as_view(), name='api_disbursement_detail'),
    path('api/disbursement-submit/', DisbursementSubmitAPIView.as_view(), name='api_disbursement_submit'),
    path('api/disbursed-fund-release/', DisbursedFundReleaseAPI.as_view(), name='api_disbursed_fund_release'),
    path('api/generate-pdf/', GenerateLoanPDFAPI.as_view(), name='api_generate_pdf')
]

# wallet #

urlpatterns +=[
    path('wallet/', WalletView.as_view(), name='branch_wallet'),
    path('api/money-transfer-to-hq/', MoneyTransferToHQAPI.as_view(), name='api_money_Transfer_to_branch'),
    path('api/money-transfer/', MoneyTransfer.as_view(), name='api_money_tranfer'),
    # add account api #
    path('api/add-account/', AddAccount.as_view(), name='api_add_account'),
    # path('api/update-account-balance/<str:account_id>/', UpdateAccountBalance.as_view(), name='api_update_account_balance'),
]

# repayment #
urlpatterns +=[
    path('repayment/', RepaymentView.as_view(), name='emi_payment'),
    path('emi-schedule/', EmiScheduleView.as_view(), name='emi_schedule'),
    path('api/paid-emi-scedule/', GetEmiScedulePaidDataAPI.as_view(), name='api_paid_emi_scedule'),
    path('api/emi-statement/', EmiStatementAPIView.as_view(), name='api_emi_statement'),
    path('api/loan-reschedule/<str:loan_ref_no>/', LoanRescheduleAPIView.as_view(), name='api_loan_reschedule'),
    path('api/loan-reschedule-emis/<str:loan_ref_no>/', LoanRescheduleEmiListAPIView.as_view(), name='api_loan_reschedule_emis'),
    path('upcoming-emi/', upcomingEMIView.as_view(), name='upcoming_emi_payment'),
    path('api/upcoming-emi/', upcomingEMIAPIView.as_view(), name='api_upcoming_emi'),
    path('api/assign-agent-to-emi/', AssignAgentToEMI.as_view(), name='assign_agent_to_emi'),
    path('api/assign-agent-to-reschedule-emi/', AssignAgentToRescheduleEMI.as_view(), name='assign_agent_to_reschedule_emi'),
    path('api/unassign-agent-from-emi/<int:emi_id>/', UnassignAgentFromEMI.as_view(), name='unassign_agent_from_emi'),
    path('due-emi/', DueEmiView.as_view(), name='due_emi_view'),
    path('api/due-emi/', DueEmiAPIView.as_view(), name='api_due_emi_view'),
    path('over-due-emi/', OverDueEmiView.as_view(), name='over_due_emi_view'),
    path('api/over-due-emi/', OverDueEmiAPIView.as_view(), name='api_over_due_emi'),
    path('api/emi-late-fee/<int:emi_id>/', EmiLateFeeAPIView.as_view(), name='api_emi_late_fee'),
    path('api/loan-close-request/<str:loan_ref_no>/', LoanCloseRequestAPI.as_view(), name='api_loan_close_request'),
]

# emi collect detail #
urlpatterns +=[
    path('api/emi-collect/', EmiCollectedAPIView.as_view(), name='api_emi_collect'),
    path('api/reschedule-emi-collect/', RescheduleEmiCollectedAPIView.as_view(), name='api_reschedule_emi_collect'),
    path('api/emi-collection-reject/<int:emi_id>/', EmiCollectionRejectAPI.as_view(), name='api_collection_reject'),
    path('api/emi-re-collected/<int:emi_id>/', EmiReCollectAPI.as_view(), name='api_emi_re_collect'),
    path('api/emi-receive/<int:emi_id>/', receiveEmiDetailAPI.as_view(), name='api_emi_receive_detail'),
    path('api/reschedule-emi-receive/<int:reschedule_emi_id>/', receiveRescheduleEmiDetailAPI.as_view(), name='api_reschedule_emi_receive_detail'),
    path('api/emi-collected-detail/', GetEmiCollectionDetailAPI.as_view(), name='api_emi_collected_details'),
    path('api/emi-collection-detail/<int:emi_id>/', GetEmiCollectionDetailByEmiAPI.as_view(), name='api_emi_collection_detail_by_emi'),
    path('api/loan-emi-collected/<str:loan_ref_no>/', loanPaidEmiCollectedAPI.as_view(), name='api_paid_emi_collected'),
    path('api/loan-emi-remaining/<str:loan_ref_no>/', LoanRemainingAPI.as_view(), name='loan-remaining'),
    path('api/emi-collect-only-data/<str:loan_ref_no>/', EmiCollectedOnlyDataAPI.as_view(), name='api_emi_collect_only_data'),
]

# draft save/load/delete for branch portal (same URLs as agent side but under /branch/)
urlpatterns += [
    path('api/save-draft/', SaveDraftAPI.as_view(), name='branch_save_draft'),
    path('api/get-draft/', GetDraftAPI.as_view(), name='branch_get_draft'),
    path('api/delete-draft/', DeleteDraftAPI.as_view(), name='branch_delete_draft'),
]

# completed close loans ##
urlpatterns += [
    path('completed-closed/', CompletedLoansView.as_view(), name='completed_closed_loans'),
    path('api/completed-closed-loans/', CompletedLoansAPI.as_view(), name='api_completed_closed_loans'),
]
