from rest_framework.pagination import PageNumberPagination


class HabitPagination(PageNumberPagination):
    """ Вывод по 5 привычек на странице. """
    page_size = 5
    page_size_query_param = "page_size"
    max_page_size = 50
