from django.contrib import admin

from .models import Mailing, MailingAttempt, Message, Recipient


@admin.register(Recipient)
class RecipientAdmin(admin.ModelAdmin):
    list_display = ("id", "email", "full_name")
    search_fields = ("email", "full_name")


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ("id", "subject")
    search_fields = ("subject",)


@admin.register(Mailing)
class MailingAdmin(admin.ModelAdmin):
    # Отображаем поля в списке
    list_display = ("id", "message", "start_time", "end_time", "display_status")
    # Фильтры справа
    list_filter = ("start_time", "end_time")
    # Удобный виджет для выбора получателей (два окна со стрелочками)
    filter_horizontal = ("recipients",)

    def display_status(self, obj):
        """Выводим динамический статус в админке."""
        return obj.status

    display_status.short_description = "Статус"


@admin.register(MailingAttempt)
class MailingAttemptAdmin(admin.ModelAdmin):
    list_display = ("id", "mailing", "attempt_time", "status")
    list_filter = ("status", "attempt_time")
