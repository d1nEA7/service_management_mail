from django.conf import settings
from django.core.mail import send_mail
from django.urls import reverse_lazy
from django.views.generic import CreateView

from .forms import UserRegisterForm


class RegisterView(CreateView):
    form_class = UserRegisterForm
    template_name = "users/register.html"
    success_url = reverse_lazy(
        "users:login"
    )  # После регистрации отправляем на страницу входа

    def form_valid(self, form):
        response = super().form_valid(form)
        user = self.object

        # Отправка письма с подтверждением (пока просто уведомление)
        send_mail(
            subject="Регистрация на сервисе рассылок",
            message=f"Здравствуйте! Вы успешно зарегистрировались с email: {user.email}.",
            from_email=(
                settings.DEFAULT_FROM_EMAIL
                if hasattr(settings, "DEFAULT_FROM_EMAIL")
                else "noreply@example.com"
            ),
            recipient_list=[user.email],
            fail_silently=True,
        )
        return response
