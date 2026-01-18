from collections import namedtuple
from collections.abc import Iterable
from itertools import chain

from .exceptions import BadFilterFormat
from .models import Field, get_model_from_spec, get_default_model


BooleanFunction = namedtuple("BooleanFunction", ("key", "operator", "only_one_arg"))
BOOLEAN_FUNCTIONS = [
    BooleanFunction("or", "OR", False),
    BooleanFunction("and", "AND", False),
    BooleanFunction("not", "NOT", True),
]


class Operator(object):

    OPERATORS = {
        "is_null": lambda f, v, p: "{} IS NULL".format(f),
        "is_not_null": lambda f, v, p: "{} IS NOT NULL".format(f),
        "==": lambda f, v, p: "{} = ${}".format(f, p),
        "eq": lambda f, v, p: "{} = ${}".format(f, p),
        "!=": lambda f, v, p: "{} <> ${}".format(f, p),
        "ne": lambda f, v, p: "{} <> ${}".format(f, p),
        ">": lambda f, v, p: "{} > ${}".format(f, p),
        "gt": lambda f, v, p: "{} > ${}".format(f, p),
        "<": lambda f, v, p: "{} < ${}".format(f, p),
        "lt": lambda f, v, p: "{} < ${}".format(f, p),
        ">=": lambda f, v, p: "{} >= ${}".format(f, p),
        "ge": lambda f, v, p: "{} >= ${}".format(f, p),
        "<=": lambda f, v, p: "{} <= ${}".format(f, p),
        "le": lambda f, v, p: "{} <= ${}".format(f, p),
        "like": lambda f, v, p: "{} =~ ${}".format(f, p),
        "ilike": lambda f, v, p: "{} =~ ('(?i)' + ${})".format(f, p),
        "contains": lambda f, v, p: "{} CONTAINS ${}".format(f, p),
        "starts_with": lambda f, v, p: "{} STARTS WITH ${}".format(f, p),
        "ends_with": lambda f, v, p: "{} ENDS WITH ${}".format(f, p),
        "in": lambda f, v, p: "{} IN ${}".format(f, p),
        "not_in": lambda f, v, p: "NOT ({} IN ${})".format(f, p),
    }

    def __init__(self, operator=None):
        if not operator:
            operator = "=="

        if operator not in self.OPERATORS:
            raise BadFilterFormat("Operator `{}` not valid.".format(operator))

        self.operator = operator
        self.function = self.OPERATORS[operator]


class Filter(object):

    def __init__(self, filter_spec):
        self.filter_spec = filter_spec

        if not isinstance(filter_spec, dict):
            raise BadFilterFormat(
                "Filter spec `{}` should be a dictionary.".format(filter_spec)
            )

        if "field" not in filter_spec:
            raise BadFilterFormat("`field` is a mandatory filter attribute.")

        self.operator = Operator(filter_spec.get("op"))
        self.value = filter_spec.get("value")

        # Check arity (roughly)
        op_name = self.operator.operator
        if op_name not in ["is_null", "is_not_null"] and "value" not in filter_spec:
            raise BadFilterFormat("`value` must be provided.")

    def format_for_cypher(self, query_context, default_model, param_prefix="p"):
        filter_spec = self.filter_spec
        model_alias = get_model_from_spec(filter_spec, query_context, default_model)

        field_name = self.filter_spec["field"]
        field = Field(model_alias, field_name)
        cypher_field = field.get_cypher_field()

        param_name = "{}_{}".format(param_prefix, id(self))

        if self.operator.operator in ["is_null", "is_not_null"]:
            return self.operator.function(cypher_field, None, None), {}

        # For 'like', we might want to escape or transform SQL-like wildcards if the user expects them
        # But here we just pass it as is, assuming regex or handling in the value
        return self.operator.function(cypher_field, self.value, param_name), {
            param_name: self.value
        }


class BooleanFilter(object):

    def __init__(self, operator, *filters):
        self.operator = operator  # 'AND', 'OR', 'NOT'
        self.filters = filters

    def format_for_cypher(self, query_context, default_model, param_prefix="p"):
        fragments = []
        all_params = {}

        for i, filter in enumerate(self.filters):
            fragment, params = filter.format_for_cypher(
                query_context, default_model, "{}_{}".format(param_prefix, i)
            )
            fragments.append(fragment)
            all_params.update(params)

        if self.operator == "NOT":
            return "NOT ({})".format(fragments[0]), all_params

        joint = " {} ".format(self.operator)
        return "({})".format(joint.join(fragments)), all_params


def _is_iterable_filter(filter_spec):
    return isinstance(filter_spec, Iterable) and not isinstance(
        filter_spec, (str, dict)
    )


def build_filters(filter_spec):
    if _is_iterable_filter(filter_spec):
        return list(chain.from_iterable(build_filters(item) for item in filter_spec))

    if isinstance(filter_spec, dict):
        for boolean_function in BOOLEAN_FUNCTIONS:
            if boolean_function.key in filter_spec:
                fn_args = filter_spec[boolean_function.key]

                if not _is_iterable_filter(fn_args):
                    raise BadFilterFormat(
                        "`{}` value must be an iterable".format(boolean_function.key)
                    )
                if boolean_function.only_one_arg and len(fn_args) != 1:
                    raise BadFilterFormat(
                        "`{}` must have one argument".format(boolean_function.key)
                    )
                if not boolean_function.only_one_arg and len(fn_args) < 1:
                    raise BadFilterFormat(
                        "`{}` must have one or more arguments".format(
                            boolean_function.key
                        )
                    )

                return [
                    BooleanFilter(boolean_function.operator, *build_filters(fn_args))
                ]

    return [Filter(filter_spec)]


def apply_filters(query_context, filter_spec):
    """Apply filters to a Cypher query context.

    :param query_context:
        A dictionary mapping model names to their Cypher aliases.
        Example: {'Foo': 'f', 'Bar': 'b'}

    :param filter_spec:
        A dict or an iterable of dicts.

    :returns:
        A tuple (cypher_where_clauses, parameters)
        Where cypher_where_clauses is a list of strings to be joined by AND.
    """
    filters = build_filters(filter_spec)
    default_model = get_default_model(query_context)

    cypher_filters = []
    all_params = {}

    for i, filter in enumerate(filters):
        fragment, params = filter.format_for_cypher(
            query_context, default_model, "p{}".format(i)
        )
        cypher_filters.append(fragment)
        all_params.update(params)

    return cypher_filters, all_params
