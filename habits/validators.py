from rest_framework.serializers import ValidationError


class RewardOrRelatedHabitValidator:
    """ Исключить одновременный выбор связанной привычки и указания вознаграждения. """
    def __call__(self, attrs):
        if attrs.get('reward') and attrs.get('related_habit'):
            raise ValidationError('Нельзя одновременно указывать вознаграждение и связанную привычку.')


class RelatedHabitMustBePleasantValidator:
    """ В связанные привычки могут попадать только привычки с признаком приятной привычки. """
    def __call__(self, attrs):
        related_habit = attrs.get('related_habit')
        if related_habit and not related_habit.is_pleasant:
            raise ValidationError('В связанную привычку можно добавлять только приятную привычку.')


class PleasantHabitValidator:
    """ У приятной привычки не может быть вознаграждения или связанной привычки. """
    def __call__(self, attrs):
        if attrs.get('is_pleasant') and (attrs.get('reward') or attrs.get('related_habit')):
            raise ValidationError('У приятной привычки не может быть вознаграждения или связанной привычки.')


class TimeToActionValidator:
    """ Время выполнения должно быть не больше 120 секунд. """
    def __call__(self, attrs):
        time_to_action = attrs.get('time_to_action')
        if time_to_action is not None and not (1 <= time_to_action <= 120):
            raise ValidationError('Время на выполнение должно быть от 1 до 120 секунд.')


class PeriodicityValidator:
    """ Нельзя выполнять привычку реже, чем 1 раз в 7 дней. """
    def __call__(self, attrs):
        periodicity = attrs.get('periodicity')
        if periodicity is not None and not (1 <= periodicity <= 7):
            raise ValidationError('Периодичность должна быть от 1 до 7 дней.')
