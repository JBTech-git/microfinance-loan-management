from rest_framework import serializers
from agent.models import Agent
import os
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.templatetags.static import static
from django.db.models import Sum
from loan.models import EmiCollectionDetail

class AgentSerializer(serializers.ModelSerializer):
    photo = serializers.SerializerMethodField()
    id_proof = serializers.SerializerMethodField()
    password = serializers.CharField(write_only=True, required=False)
    branch = serializers.PrimaryKeyRelatedField(queryset=Agent._meta.get_field('branch').related_model.objects.all(), required=False)
    unverified_collected_amount = serializers.SerializerMethodField()

    class Meta:
        model = Agent
        fields = ['agent_id', 'full_name', 'email', 'phone', 'area', 'id_proof', 'photo', 'status', 'password', 'branch', 'unverified_collected_amount']
        read_only_fields = ['agent_id']

    def get_photo(self, obj):
        if obj.photo:
            path = obj.photo.name
            if path.startswith('media/'):
                path = path[6:]
            return f'/media/{path}'
        return None

    def get_id_proof(self, obj):
        if obj.id_proof:
            path = obj.id_proof.name
            if path.startswith('media/'):
                path = path[6:]
            return f'/media/{path}'
        return None

    def get_unverified_collected_amount(self, obj):
        agg = EmiCollectionDetail.objects.filter(
            collected_by_agent=obj,
            status__in=['pending', 'collected']
        ).aggregate(total=Sum('amount_received') + Sum('penalty_received'))
        return agg['total'] or 0

    def create(self, validated_data):
        password = validated_data.pop('password', None)
        if password:
            validated_data['password_hash'] = make_password(password)
        id_proof = self.initial_data.get('id_proof')
        photo = self.initial_data.get('photo')
        agent = Agent(**validated_data)
        if id_proof:
            agent.id_proof = id_proof
        if photo:
            agent.photo = photo
        agent.save()
        return agent

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        if password:
            validated_data['password_hash'] = make_password(password)
        id_proof = self.initial_data.get('id_proof')
        photo = self.initial_data.get('photo')
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if id_proof:
            instance.id_proof = id_proof
        if photo:
            instance.photo = photo
        instance.save()
        return instance 