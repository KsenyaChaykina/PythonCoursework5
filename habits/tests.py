from datetime import date, datetime, time, timedelta
from unittest.mock import patch
from zoneinfo import ZoneInfo

from django.test import TestCase

from habits.tasks import send_habit_reminders

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from habits.models import Habit

User = get_user_model()


def create_test_user(email, password, chat_id=None):
    user = User(email=email, chat_id=chat_id)
    user.set_password(password)
    user.save()
    return user


class HabitAPITestCase(APITestCase):
    def setUp(self):
        self.user = create_test_user(
            email="owner@example.com",
            password="StrongPassword123",
            chat_id="111111",
        )
        self.other_user = create_test_user(
            email="other@example.com",
            password="StrongPassword123",
            chat_id="222222",
        )
        self.pleasant_habit = Habit.objects.create(
            user=self.user,
            place="дома",
            time="20:00:00",
            action="принять ванну с пеной",
            is_pleasant=True,
            time_to_action=120,
            is_public=False,
        )
        self.useful_habit = Habit.objects.create(
            user=self.user,
            place="вокруг квартала",
            time="19:30:00",
            action="прогуляться после ужина",
            is_pleasant=False,
            related_habit=self.pleasant_habit,
            periodicity=1,
            time_to_action=120,
            is_public=False,
        )
        self.public_other_habit = Habit.objects.create(
            user=self.other_user,
            place="парк",
            time="08:00:00",
            action="сделать зарядку",
            is_pleasant=False,
            reward="кофе",
            periodicity=1,
            time_to_action=90,
            is_public=True,
        )
        self.client.force_authenticate(user=self.user)

    def test_create_habit_sets_current_user(self):
        url = reverse("habits:habit-list")
        payload = {
            "place": "кухня",
            "time": "07:30:00",
            "action": "выпить стакан воды",
            "is_pleasant": False,
            "reward": "фрукт",
            "periodicity": 1,
            "time_to_action": 60,
            "last_reminded_at": "2026-12-01",
        }
        response = self.client.post(url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["user"], self.user.id)
        self.assertIsNone(response.data["last_reminded_at"])

    def test_list_returns_only_own_habits_with_pagination(self):
        for i in range(5):
            Habit.objects.create(
                user=self.user,
                place="дом",
                time=f"10:0{i}:00",
                action=f"привычка {i}",
                reward="чай",
            )

        url = reverse("habits:habit-list")
        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 7)
        self.assertEqual(len(response.data["results"]), 5)
        ids = [item["id"] for item in response.data["results"]]
        self.assertNotIn(self.public_other_habit.id, ids)

    def test_public_list_shows_public_habits_and_forbids_write(self):
        url = reverse("habits:public-list")

        get_resp = self.client.get(url)
        self.assertEqual(get_resp.status_code, status.HTTP_200_OK)
        ids = [item["id"] for item in get_resp.data["results"]]
        self.assertIn(self.public_other_habit.id, ids)
        self.assertNotIn(self.useful_habit.id, ids)

        post_resp = self.client.post(url, {}, format="json")
        self.assertEqual(post_resp.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)

    def test_other_user_habit_not_accessible_for_crud(self):
        detail_url = reverse("habits:habit-detail", args=[self.public_other_habit.id])

        self.assertEqual(self.client.get(detail_url).status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(
            self.client.patch(detail_url, {"action": "взлом"}, format="json").status_code,
            status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(
            self.client.delete(detail_url).status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_update_and_delete_own_habit(self):
        self.useful_habit.last_reminded_at = date(2026, 12, 10)
        self.useful_habit.save(update_fields=["last_reminded_at"])

        detail_url = reverse("habits:habit-detail", args=[self.useful_habit.id])

        patch_resp = self.client.patch(
            detail_url,
            {"place": "сквер", "last_reminded_at": "2026-12-01"},
            format="json",
        )
        self.assertEqual(patch_resp.status_code, status.HTTP_200_OK)
        self.useful_habit.refresh_from_db()
        self.assertEqual(self.useful_habit.place, "сквер")
        self.assertEqual(self.useful_habit.last_reminded_at, date(2026, 12, 10))

        del_resp = self.client.delete(detail_url)
        self.assertEqual(del_resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Habit.objects.filter(pk=self.useful_habit.pk).exists())

    def test_forbid_reward_and_related_habit_together(self):
        url = reverse("habits:habit-list")
        payload = {
            "place": "дом",
            "time": "18:00:00",
            "action": "читать 2 минуты",
            "reward": "шоколад",
            "related_habit": self.pleasant_habit.id,
        }
        response = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_related_habit_must_be_pleasant(self):
        url = reverse("habits:habit-list")
        payload = {
            "place": "дом",
            "time": "18:00:00",
            "action": "растяжка",
            "related_habit": self.useful_habit.id,
        }
        response = self.client.post(url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_pleasant_habit_cannot_have_reward_on_create_or_patch(self):
        url = reverse("habits:habit-list")
        create_resp = self.client.post(
            url,
            {
                "place": "дом",
                "time": "21:00:00",
                "action": "травяной чай",
                "is_pleasant": True,
                "reward": "сериал",
            },
            format="json",
        )
        self.assertEqual(create_resp.status_code, status.HTTP_400_BAD_REQUEST)

        detail_url = reverse("habits:habit-detail", args=[self.pleasant_habit.id])
        patch_resp = self.client.patch(detail_url, {"reward": "сериал"}, format="json")
        self.assertEqual(patch_resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_time_to_action_limit(self):
        url = reverse("habits:habit-list")
        response = self.client.post(
            url,
            {
                "place": "дом",
                "time": "09:00:00",
                "action": "планка",
                "reward": "смузи",
                "time_to_action": 121,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_periodicity_limit(self):
        url = reverse("habits:habit-list")
        response = self.client.post(
            url,
            {
                "place": "дом",
                "time": "09:00:00",
                "action": "уборка стола",
                "reward": "музыка",
                "periodicity": 8,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unauthorized_user_gets_401(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(
            self.client.get(reverse("habits:habit-list")).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )
        self.assertEqual(
            self.client.get(reverse("habits:public-list")).status_code,
            status.HTTP_401_UNAUTHORIZED,
        )


class HabitReminderTaskTestCase(TestCase):
    def setUp(self):
        self.tz = ZoneInfo("Europe/Moscow")
        self.fixed_now = datetime(2026, 12, 11, 9, 30, 0, tzinfo=self.tz)
        self.user = create_test_user(
            email="tg@example.com",
            password="StrongPassword123",
            chat_id="555555",
        )
        self.user_no_chat = create_test_user(
            email="nochat@example.com",
            password="StrongPassword123",
            chat_id=None,
        )
        self.pleasant = Habit.objects.create(
            user=self.user,
            place="дома",
            time=time(9, 30),
            action="выпить какао",
            is_pleasant=True,
        )
        self.habit = Habit.objects.create(
            user=self.user,
            place="парк",
            time=time(9, 30),
            action="пробежаться",
            is_pleasant=False,
            related_habit=self.pleasant,
            periodicity=3,
        )
        Habit.objects.create(
            user=self.user_no_chat,
            place="дом",
            time=time(9, 30),
            action="зарядка",
            is_pleasant=False,
            reward="кофе",
        )

    @patch("habits.tasks.timezone.localtime")
    @patch("habits.tasks.send_telegram_message")
    def test_sends_reminder_and_sets_last_reminded_at(
            self, mock_send, mock_localtime
    ):
        mock_localtime.return_value = self.fixed_now

        sent = send_habit_reminders()

        self.assertEqual(sent, 1)
        mock_send.assert_called_once()
        chat_id, text = mock_send.call_args.args
        self.assertEqual(chat_id, "555555")
        self.assertIn("пробежаться", text)
        self.assertIn("выпить какао", text)

        self.habit.refresh_from_db()
        self.assertEqual(self.habit.last_reminded_at, date(2026, 12, 11))

    @patch("habits.tasks.timezone.localtime")
    @patch("habits.tasks.send_telegram_message")
    def test_skips_when_periodicity_not_elapsed(self, mock_send, mock_localtime):
        mock_localtime.return_value = self.fixed_now
        self.habit.last_reminded_at = self.fixed_now.date() - timedelta(days=2)
        self.habit.save(update_fields=["last_reminded_at"])

        sent = send_habit_reminders()

        self.assertEqual(sent, 0)
        mock_send.assert_not_called()

    @patch("habits.tasks.timezone.localtime")
    @patch("habits.tasks.send_telegram_message")
    def test_sends_again_when_periodicity_elapsed(self, mock_send, mock_localtime):
        mock_localtime.return_value = self.fixed_now
        self.habit.last_reminded_at = self.fixed_now.date() - timedelta(days=3)
        self.habit.save(update_fields=["last_reminded_at"])

        sent = send_habit_reminders()

        self.assertEqual(sent, 1)
        mock_send.assert_called_once()
