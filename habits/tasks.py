from celery import shared_task
from django.utils import timezone

from habits.models import Habit
from habits.services import send_telegram_message


def build_reminder_text(habit: Habit) -> str:
    text = f"Напоминание: я буду {habit.action} в {habit.time:%H:%M} в {habit.place}."
    if habit.related_habit:
        text += f"\nПосле этого: {habit.related_habit.action}."
    elif habit.reward:
        text += f"\nВознаграждение: {habit.reward}."
    return text


@shared_task
def send_habit_reminders() -> int:
    now = timezone.localtime()
    today = now.date()

    habits = (
        Habit.objects.filter(
            is_pleasant=False,
            time__hour=now.hour,
            time__minute=now.minute,
            user__chat_id__isnull=False,
        )
        .exclude(user__chat_id="")
        .select_related("user", "related_habit")
    )

    sent_count = 0
    for habit in habits:
        if (
                habit.last_reminded_at is not None
                and (today - habit.last_reminded_at).days < habit.periodicity
        ):
            continue

        send_telegram_message(habit.user.chat_id, build_reminder_text(habit))
        habit.last_reminded_at = today
        habit.save(update_fields=["last_reminded_at"])
        sent_count += 1

    return sent_count
