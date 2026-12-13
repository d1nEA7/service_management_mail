from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import (CreateView, DeleteView, ListView,
                                  TemplateView, UpdateView)

from .forms import MailingForm, MessageForm, RecipientForm
from .models import Mailing, Message, Recipient
from .services import send_mailing
from .services_cache import get_mailings_from_cache


################## вьюхи для Recipient #########################################################
class OwnerRequiredMixin(LoginRequiredMixin):
    """Проверяет, что пользователь является владельцем объекта."""

    def dispatch(self, request, *args, **kwargs):
        # Проверяем, авторизован ли пользователь (за это отвечает LoginRequiredMixin)
        if not request.user.is_authenticated:
            return super().dispatch(request, *args, **kwargs)

        obj = self.get_object()
        # Если текущий пользователь не владелец объекта — запрещаем доступ
        if obj.owner != request.user:
            raise PermissionDenied(
                "Вы не можете редактировать или удалять чужие данные."
            )
        return super().dispatch(request, *args, **kwargs)


class RecipientListView(LoginRequiredMixin, ListView):
    model = Recipient
    template_name = "mailings/recipient_list.html"
    context_object_name = "recipients"

    def get_queryset(self):
        user = self.request.user
        # Если пользователь в группе "Менеджеры", показываем всех
        if user.groups.filter(name="Менеджеры").exists():
            return Recipient.objects.all()
        # Иначе — только тех, кого он создал
        return Recipient.objects.filter(owner=user)


class RecipientCreateView(LoginRequiredMixin, CreateView):
    model = Recipient
    template_name = "mailings/recipient_form.html"
    form_class = RecipientForm
    success_url = reverse_lazy("mailings:recipient_list")

    def form_valid(self, form):
        form.instance.owner = self.request.user  # Назначаем владельца
        return super().form_valid(form)


class RecipientUpdateView(OwnerRequiredMixin, UpdateView):
    model = Recipient
    template_name = "mailings/recipient_form.html"
    form_class = RecipientForm
    success_url = reverse_lazy("mailings:recipient_list")


class RecipientDeleteView(OwnerRequiredMixin, DeleteView):
    model = Recipient
    template_name = "mailings/recipient_confirm_delete.html"
    success_url = reverse_lazy("mailings:recipient_list")


########################### вьюхи для Message ############################################################
class MessageListView(LoginRequiredMixin, ListView):
    model = Message
    template_name = "mailings/message_list.html"
    context_object_name = "messages"

    def get_queryset(self):
        user = self.request.user
        # Если пользователь — Менеджер, он видит все сообщения
        if user.groups.filter(name="Менеджеры").exists():
            return Message.objects.all()
        # Иначе — только свои
        return Message.objects.filter(owner=user)


class MessageCreateView(LoginRequiredMixin, CreateView):
    model = Message
    form_class = MessageForm
    template_name = "mailings/message_form.html"
    success_url = reverse_lazy("mailings:message_list")

    def form_valid(self, form):
        form.instance.owner = self.request.user
        return super().form_valid(form)


class MessageUpdateView(OwnerRequiredMixin, UpdateView):
    model = Message
    form_class = MessageForm
    template_name = "mailings/message_form.html"
    success_url = reverse_lazy("mailings:message_list")


class MessageDeleteView(OwnerRequiredMixin, DeleteView):
    model = Message
    template_name = "mailings/message_confirm_delete.html"
    success_url = reverse_lazy("mailings:message_list")


#################### ВЬЮХИ ДЛЯ РАССЫЛОК #######################################################
class MailingListView(LoginRequiredMixin, ListView):
    model = Mailing
    template_name = "mailings/mailing_list.html"
    context_object_name = "mailings"

    def get_queryset(self):
        # Теперь данные берутся из кеша!
        return get_mailings_from_cache(self.request.user)


class MailingCreateView(LoginRequiredMixin, CreateView):
    model = Mailing
    form_class = MailingForm
    template_name = "mailings/mailing_form.html"
    success_url = reverse_lazy("mailings:mailing_list")

    def form_valid(self, form):
        response = super().form_valid(form)
        # Очищаем кеш текущего пользователя после сохранения
        cache.delete(f"mailings_list_{self.request.user.id}")
        return response


class MailingUpdateView(OwnerRequiredMixin, UpdateView):
    model = Mailing
    form_class = MailingForm
    template_name = "mailings/mailing_form.html"
    success_url = reverse_lazy("mailings:mailing_list")

    def form_valid(self, form):
        response = super().form_valid(form)
        # Очищаем кеш текущего пользователя после сохранения
        cache.delete(f"mailings_list_{self.request.user.id}")
        return response


class MailingDeleteView(OwnerRequiredMixin, DeleteView):
    model = Mailing
    template_name = "mailings/mailing_confirm_delete.html"
    success_url = reverse_lazy("mailings:mailing_list")

    def delete(self, request, *args, **kwargs):
        response = super().delete(request, *args, **kwargs)
        # Очищаем кеш после удаления
        cache.delete(f"mailings_list_{self.request.user.id}")
        return response


######################################################################################
class MailingSendView(LoginRequiredMixin, View):
    def post(self, request, pk):
        # Вызываем наш сервис
        success, message_text = send_mailing(pk)

        # Показываем пользователю всплывающее сообщение
        if success:
            messages.success(request, message_text)
        else:
            messages.error(request, message_text)

        # Возвращаем пользователя обратно на список рассылок
        return redirect("mailings:mailing_list")


class HomeView(LoginRequiredMixin, TemplateView):
    template_name = "mailings/home.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user

        # Если это менеджер, считаем всех. Если юзер - только его.
        if user.groups.filter(name="Менеджеры").exists():
            mailings = Mailing.objects.all()
            recipients = Recipient.objects.all()
        else:
            mailings = Mailing.objects.filter(owner=user)
            recipients = Recipient.objects.filter(owner=user)

        context["total_mailings"] = mailings.count()
        context["active_mailings"] = sum(1 for m in mailings if m.status == "Запущена")
        context["total_recipients"] = recipients.count()

        return context
