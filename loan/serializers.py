from rest_framework import serializers
from .models import LoanApplication, CustomerDetail, DocumentRequest, CustomerLoanDetail, CustomerAddress, CustomerDocument, Agent, LoanTenure


class LoanApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoanApplication
        fields = '__all__'

class CustomerDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerDetail
        fields = '__all__'
        
class CustomerLoanDetailSerializer(serializers.ModelSerializer):
    tenure = serializers.SerializerMethodField()
    tenure_display = serializers.SerializerMethodField()
    interest_rate = serializers.SerializerMethodField()

    class Meta:
        model = CustomerLoanDetail
        fields = '__all__'

    def get_tenure(self, obj):
        return obj.tenure.value if obj.tenure else None

    def get_tenure_display(self, obj):
        if obj.tenure:
            return f"{obj.tenure.value} {obj.tenure.unit}"
        return None

    def get_interest_rate(self, obj):
        return float(obj.interest_rate.rate_of_interest) if obj.interest_rate else None

class CustomerAddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerAddress
        fields = '__all__'

class CustomerDocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerDocument
        fields = '__all__'

class AgentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Agent
        fields = '__all__'

class DocumentRequestSerializer(serializers.ModelSerializer):
    customer = serializers.SerializerMethodField()

    class Meta:
        model = DocumentRequest
        fields = '__all__'

    def get_customer(self, obj):
        if obj.loan_application and obj.loan_application.customer:
            return CustomerDetailSerializer(obj.loan_application.customer).data
        return None


class LoanRejectedSerializer(serializers.ModelSerializer):
    customer = CustomerDetailSerializer(read_only=True)
    class Meta:
        model = LoanApplication
        fields = '__all__'

class LoanApprovedSerializer(serializers.ModelSerializer):
    customer = CustomerDetailSerializer(read_only= True)

    class Meta:
        model = LoanApplication
        fields = '__all__'
    
class LoanTenureSerializer(serializers.ModelSerializer):
    class Meta: 
        model = LoanTenure
        fields = '__all__'
class LoanApplicationDetailSerializer(serializers.ModelSerializer):
    document_requests = DocumentRequestSerializer(many=True, read_only=True)
    loans = CustomerLoanDetailSerializer(many=True, read_only=True)
    address = CustomerAddressSerializer(read_only=True)
    documents = CustomerDocumentSerializer(read_only=True)
    agent = AgentSerializer(read_only=True)
    tenure = LoanTenureSerializer(read_only=True)
    class Meta:
        model = CustomerDetail
        fields = '__all__' 


class LoanApplicationSerializer(serializers.ModelSerializer):
    loans = CustomerLoanDetailSerializer(many=True, read_only=True)
    class Meta:
        model = CustomerDetail
        fields = '__all__' 

class LoanApplicationListSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source='customer.full_name', read_only=True)
    customer_id = serializers.CharField(source='customer.customer_id', read_only=True)
    loans = serializers.SerializerMethodField()
    agent = serializers.SerializerMethodField()

    class Meta:
        model = LoanApplication
        fields = [
            'loan_ref_no', 'customer_id', 'full_name', 'status', 'submitted_at', 'loans', 'agent'
        ]

    def get_loans(self, obj):
        from .models import CustomerLoanDetail
        loans = CustomerLoanDetail.objects.filter(loan_application=obj)
        return CustomerLoanDetailSerializer(loans, many=True).data

    def get_agent(self, obj):
        if obj.agent:
            from .serializers import AgentSerializer
            return AgentSerializer(obj.agent).data
        return None 