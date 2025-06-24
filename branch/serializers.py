from rest_framework import serializers
from agent.models import Agent
import os
from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.templatetags.static import static

class AgentSerializer(serializers.ModelSerializer):
    photo = serializers.SerializerMethodField()
    id_proof = serializers.SerializerMethodField()
    password = serializers.CharField(write_only=True, required=True)
    branch = serializers.PrimaryKeyRelatedField(queryset=Agent._meta.get_field('branch').related_model.objects.all(), required=False)

    class Meta:
        model = Agent
        fields = ['agent_id', 'full_name', 'email', 'phone', 'area', 'id_proof', 'photo', 'status', 'password', 'branch']
        read_only_fields = ['agent_id']

    def get_photo(self, obj):
        if obj.photo:
            path = obj.photo.name
            if path.startswith('static/'):
                path = path[7:]
            return f'/{path}'
        return None

    def get_id_proof(self, obj):
        if obj.id_proof:
            path = obj.id_proof.name
            if path.startswith('static/'):
                path = path[7:]
            return f'/{path}'
        return None

    def create(self, validated_data):
        password = validated_data.pop('password')
        validated_data['password_hash'] = make_password(password)
        id_proof = validated_data.pop('id_proof', None)
        photo = validated_data.pop('photo', None)
        agent = Agent.objects.create(**validated_data)

        # Save id_proof to static/agent/agent_idProof
        if id_proof:
            ext = os.path.splitext(id_proof.name)[1]
            filename = f"agent_{agent.agent_id}{ext}"
            static_path = os.path.join('static', 'agent', 'agent_idProof', filename)
            full_path = os.path.join(settings.BASE_DIR, static_path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, 'wb+') as destination:
                for chunk in id_proof.chunks():
                    destination.write(chunk)
            agent.id_proof.name = static_path

        # Save photo to static/agent/agent_photo
        if photo:
            ext = os.path.splitext(photo.name)[1]
            filename = f"agent_{agent.agent_id}{ext}"
            static_path = os.path.join('static', 'agent', 'agent_photo', filename)
            full_path = os.path.join(settings.BASE_DIR, static_path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, 'wb+') as destination:
                for chunk in photo.chunks():
                    destination.write(chunk)
            agent.photo.name = static_path

        agent.save()
        return agent

    def update(self, instance, validated_data):
        if 'password' in validated_data and validated_data['password']:
            password = validated_data.pop('password')
            validated_data['password_hash'] = make_password(password)
        elif 'password' in validated_data:
            validated_data.pop('password')
        id_proof = validated_data.pop('id_proof', None)
        photo = validated_data.pop('photo', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        # Update id_proof if provided
        if id_proof:
            if instance.id_proof and os.path.exists(os.path.join(settings.BASE_DIR, instance.id_proof.name)):
                os.remove(os.path.join(settings.BASE_DIR, instance.id_proof.name))
            ext = os.path.splitext(id_proof.name)[1]
            filename = f"agent_{instance.agent_id}{ext}"
            static_path = os.path.join('static', 'agent', 'agent_idProof', filename)
            full_path = os.path.join(settings.BASE_DIR, static_path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, 'wb+') as destination:
                for chunk in id_proof.chunks():
                    destination.write(chunk)
            instance.id_proof.name = static_path
        # Update photo if provided
        if photo:
            if instance.photo and os.path.exists(os.path.join(settings.BASE_DIR, instance.photo.name)):
                os.remove(os.path.join(settings.BASE_DIR, instance.photo.name))
            ext = os.path.splitext(photo.name)[1]
            filename = f"agent_{instance.agent_id}{ext}"
            static_path = os.path.join('static', 'agent', 'agent_photo', filename)
            full_path = os.path.join(settings.BASE_DIR, static_path)
            os.makedirs(os.path.dirname(full_path), exist_ok=True)
            with open(full_path, 'wb+') as destination:
                for chunk in photo.chunks():
                    destination.write(chunk)
            instance.photo.name = static_path
        instance.save()
        return instance 