from django.core.mail import send_mail
from django.utils import timezone
from django.conf import settings
from .models import Mailing, MailingAttempt


def send_mailing(mailing_id):
    try:
        mailing = Mailing.objects.get(pk=mailing_id)
    except Mailing.DoesNotExist:
        return False, "Рассылка не найдена."

    now = timezone.now()

    # Валидация времени
    if now < mailing.start_time:
        return False, "Рассылка ещё не началась."
    if now > mailing.end_time:
        return False, "Время рассылки истекло."

    recipients = mailing.recipients.all()
    if not recipients.exists():
        return False, "В рассылке нет получателей."

    attempts_to_create = []  # <--- Собираем попытки сюда
    success_count = 0

    for recipient in recipients:
        try:
            send_mail(
                subject=mailing.message.subject,
                message=mailing.message.body,
                from_email="noreply@example.com",
                recipient_list=[recipient.email],
                fail_silently=False,
            )
            # Если успешно, готовим запись в список
            attempts_to_create.append(
                MailingAttempt(
                    mailing=mailing,
                    status='Успешно',
                    server_response='Письмо отправлено.'
                )
            )
            success_count += 1
        except Exception as e:
            # Если ошибка, тоже готовим запись в список
            attempts_to_create.append(
                MailingAttempt(
                    mailing=mailing,
                    status='Не успешно',
                    server_response=str(e)
                )
            )

    # 🚀 СОХРАНЯЕМ ВСЁ ОДНИМ ЗАПРОСОМ (BATCH)
    if attempts_to_create:
        MailingAttempt.objects.bulk_create(attempts_to_create)

    return True, f"Рассылка завершена. Успешно: {success_count}, Ошибок: {len(attempts_to_create) - success_count}."