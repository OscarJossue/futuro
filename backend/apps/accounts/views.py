from django.contrib.auth.views import LoginView, LogoutView


class SecureLoginView(LoginView):
    template_name = "registration/login.html"
    redirect_authenticated_user = True


class SecureLogoutView(LogoutView):
    pass
