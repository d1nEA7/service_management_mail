from django.core.cache import cache

from .models import Mailing


def get_mailings_from_cache(user):
    """
    Возвращает список рассылок для пользователя.
    Сначала проверяет кеш, если там пусто — берет из БД и сохраняет в кеш.
    """
    # Ключ кеша делаем уникальным для каждого пользователя (по его ID)
    cache_key = f"mailings_list_{user.id}"

    # Пытаемся получить данные из кеша
    mailings = cache.get(cache_key)

    if mailings is None:
        # Если в кеше нет, идем в БД (учитывая роль пользователя)
        if user.groups.filter(name="Менеджеры").exists():
            mailings = list(Mailing.objects.all())
        else:
            mailings = list(Mailing.objects.filter(owner=user))

        # Сохраняем в кеш на 15 минут (900 секунд)
        cache.set(cache_key, mailings, timeout=900)

    return mailings
