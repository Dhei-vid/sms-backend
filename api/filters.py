from django.db.models import Q
import operator
from functools import reduce


class QueryFilter:
    operators = {
        'eq': '__exact',
        'neq': '__exact',
        'gt': '__gt',
        'gte': '__gte',
        'lt': '__lt',
        'lte': '__lte',
        'like': '__icontains',
        'in': '__in',
        'notin': '__in',
    }

    @staticmethod
    def build_filters(params):
        filters = []
        excludes = []

        for key, value in params.items():
            if '[' not in key or ']' not in key:
                continue

            field, op = key.split('[', 1)
            op = op.rstrip(']')

            if op not in QueryFilter.operators:
                continue

            lookup = f"{field}{QueryFilter.operators[op]}"

            # Handle array values for 'in' and 'notin' operators
            if op in ['in', 'notin']:
                value = value.split(',')

            # Handle negation operators
            if op in ['neq', 'notin']:
                excludes.append(Q(**{lookup: value}))
            else:
                filters.append(Q(**{lookup: value}))

        return filters, excludes

    @staticmethod
    def apply_filters(queryset, params):
        filters, excludes = QueryFilter.build_filters(params)

        if filters:
            queryset = queryset.filter(reduce(operator.and_, filters))
        if excludes:
            queryset = queryset.exclude(reduce(operator.and_, excludes))

        return queryset

