from django.shortcuts import redirect

class AgentSessionRequiredMixin:
    def dispatch(self, request, *args, **kwargs):
        if not request.session.get('agent_id'):
            return redirect('/agent/login/')
        return super().dispatch(request, *args, **kwargs) 