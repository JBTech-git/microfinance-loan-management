from rest_framework import serializers
from .models import CustomerDetail, DocumentRequest, CustomerLoanDetail, CustomerAddress, CustomerDocument, Agent


class CustomerDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerDetail
        fields = '__all__'
        
class CustomerLoanDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomerLoanDetail
        fields = '__all__'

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
    customer = CustomerDetailSerializer(read_only=True)
    class Meta:
        model = DocumentRequest
        fields = '__all__'


class LoanApplicationDetailSerializer(serializers.ModelSerializer):
    document_requests = DocumentRequestSerializer(many=True, read_only=True)
    loans = CustomerLoanDetailSerializer(many=True, read_only=True)
    address = CustomerAddressSerializer(read_only=True)
    documents = CustomerDocumentSerializer(read_only=True)
    agent = AgentSerializer(read_only=True)
    class Meta:
        model = CustomerDetail
        fields = '__all__' 


class LoanApplicationSerializer(serializers.ModelSerializer):
    loans = CustomerLoanDetailSerializer(many=True, read_only=True)
    class Meta:
        model = CustomerDetail
        fields = '__all__' 