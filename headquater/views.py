from django.shortcuts import render, redirect
from django.views.generic import TemplateView, CreateView, FormView
from django.contrib.auth.views import LoginView, PasswordResetView, PasswordResetConfirmView, PasswordChangeView
from django.contrib.auth import login, authenticate
from django.urls import reverse_lazy
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.forms import PasswordResetForm
from django.contrib.auth import get_user_model
from django.contrib import messages
from .models import Headquarters
from .forms import HeadquartersRegistrationForm, HQPasswordChangeForm

@method_decorator(login_required(login_url='hq:login'), name='dispatch')
class HQDashboardView(TemplateView):
    template_name = 'hq/dashboard.html'

class HQHomeView(TemplateView):
    def get(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect('hq:dashboard')
        return redirect('hq:login')

class ProfileView(TemplateView):
    template_name = 'hq/profile.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user'] = self.request.user
        return context

class HQLogin(LoginView):
    template_name = 'hq/login.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        next_url = self.request.GET.get('next')
        if next_url:
            return next_url
        return reverse_lazy('hq:dashboard')

    def form_valid(self, form):
        """Security check complete. Log the user in."""
        user = form.get_user()
        if user is not None:
            login(self.request, user)
            messages.success(self.request, 'Successfully logged in!')
            return redirect(self.get_success_url())
        return self.form_invalid(form)

    def form_invalid(self, form):
        """If the form is invalid, render the invalid form."""
        messages.error(self.request, 'Invalid username or password. Please try again.')
        return super().form_invalid(form)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request
        return kwargs


class ProfileView(TemplateView):
    template_name = 'profile.html'