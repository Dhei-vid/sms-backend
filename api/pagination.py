from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class CustomPagination(PageNumberPagination):
    page_size = 100
    page_size_query_param = 'per_page'
    max_page_size = 1000

    def get_paginated_response(self, data):
        return Response({
            'data': data,
            'pagination': {
                'total': self.page.paginator.count,
                'per_page': self.page_size,
                'current_page': self.page.number,
                'last_page': self.page.paginator.num_pages,
                'from': (self.page.number - 1) * self.page_size + 1,
                'to': min(self.page.number * self.page_size, self.page.paginator.count),
                'next_page_url': self.get_next_link(),
                'previous_page_url': self.get_previous_link(),
            }
        })

    def paginate_queryset(self, queryset, request, view=None):
        if '_all' in request.query_params:
            return None
        return super().paginate_queryset(queryset, request, view)
