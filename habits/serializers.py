from rest_framework import serializers

from habits.models import Habit
from habits.validators import PeriodicityValidator, PleasantHabitValidator, RelatedHabitMustBePleasantValidator, \
    RewardOrRelatedHabitValidator, TimeToActionValidator


class HabitSerializer(serializers.ModelSerializer):
    periodicity = serializers.IntegerField(default=1)
    time_to_action = serializers.IntegerField(default=60)

    class Meta:
        model = Habit
        fields = '__all__'
        read_only_fields = ('user', 'last_reminded_at')
        validators = [RewardOrRelatedHabitValidator(), RelatedHabitMustBePleasantValidator(), PleasantHabitValidator(),
                      TimeToActionValidator(), PeriodicityValidator(), ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            self.fields["related_habit"].queryset = Habit.objects.filter(
                user=request.user
            )

    def validate(self, attrs):
        merged = {
            "is_pleasant": attrs.get("is_pleasant", self.instance.is_pleasant if self.instance else False, ),
            "related_habit": attrs.get("related_habit", self.instance.related_habit if self.instance else None, ),
            "reward": attrs.get("reward", self.instance.reward if self.instance else None, ),
            "time_to_action": attrs.get("time_to_action", self.instance.time_to_action if self.instance else 60, ),
            "periodicity": attrs.get("periodicity", self.instance.periodicity if self.instance else 1, ),
        }

        for validator in self.Meta.validators:
            validator(merged)

        related_habit = merged["related_habit"]
        if related_habit and self.instance and related_habit.pk == self.instance.pk:
            raise serializers.ValidationError("Привычка не может ссылаться сама на себя.")

        return attrs
