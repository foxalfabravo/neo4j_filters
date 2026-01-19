"""
Logic for building and applying Cypher WHERE filters.
"""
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


class Operator:  # pylint: disable=too-few-public-methods
    """
    Handles Cypher operators and their transformation to query fragments.
    """

    OPERATORS = {
        "is_null": lambda f, v, p: f"{f} IS NULL",
        "is_not_null": lambda f, v, p: f"{f} IS NOT NULL",
        "==": lambda f, v, p: f"{f} = ${p}",
        "eq": lambda f, v, p: f"{f} = ${p}",
        "!=": lambda f, v, p: f"{f} <> ${p}",
        "ne": lambda f, v, p: f"{f} <> ${p}",
        ">": lambda f, v, p: f"{f} > ${p}",
        "gt": lambda f, v, p: f"{f} > ${p}",
        "<": lambda f, v, p: f"{f} < ${p}",
        "lt": lambda f, v, p: f"{f} < ${p}",
        ">=": lambda f, v, p: f"{f} >= ${p}",
        "ge": lambda f, v, p: f"{f} >= ${p}",
        "<=": lambda f, v, p: f"{f} <= ${p}",
        "le": lambda f, v, p: f"{f} <= ${p}",
        "like": lambda f, v, p: f"{f} =~ ${p}",
        "ilike": lambda f, v, p: f"{f} =~ ('(?i)' + ${p})",
        "contains": lambda f, v, p: f"{f} CONTAINS ${p}",
        "starts_with": lambda f, v, p: f"{f} STARTS WITH ${p}",
        "ends_with": lambda f, v, p: f"{f} ENDS WITH ${p}",
        "in": lambda f, v, p: f"{f} IN ${p}",
        "not_in": lambda f, v, p: f"NOT ({f} IN ${p})",
    }

    def __init__(self, operator=None):
        """
        Initialize an Operator.

        :param operator: String representation of the operator (e.g., '==', 'gt').
        :raises BadFilterFormat: If the operator is not supported.
        """
        if not operator:
            operator = "=="

        if operator not in self.OPERATORS:
            raise BadFilterFormat(f"Operator `{operator}` not valid.")

        self.operator = operator
        self.function = self.OPERATORS[operator]


class Filter:  # pylint: disable=too-few-public-methods
    """Represents a simple attribute filter in a Cypher query."""

    def __init__(self, filter_spec):
        """
        Initialize a Filter from a specification dictionary.

        :param filter_spec: A dictionary with 'field', 'op', and 'value' keys.
        :raises BadFilterFormat: If the specification is invalid.
        """
        self.filter_spec = filter_spec

        if not isinstance(filter_spec, dict):
            raise BadFilterFormat(
                f"Filter spec `{filter_spec}` should be a dictionary."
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
        """
        Format the filter into a Cypher WHERE fragment and parameters.

        :param query_context: Context mapping models to aliases.
        :param default_model: Default alias to use.
        :param param_prefix: Prefix for generated parameter names.
        :returns: A tuple (cypher_fragment, parameters_dict).
        """
        filter_spec = self.filter_spec
        model_alias = get_model_from_spec(filter_spec, query_context, default_model)

        field_name = self.filter_spec["field"]
        field = Field(model_alias, field_name)
        cypher_field = field.get_cypher_field()

        param_name = f"{param_prefix}_{id(self)}"

        if self.operator.operator in ["is_null", "is_not_null"]:
            return self.operator.function(cypher_field, None, None), {}

        return self.operator.function(cypher_field, self.value, param_name), {
            param_name: self.value
        }


class BooleanFilter:  # pylint: disable=too-few-public-methods
    """Represents a boolean combination (AND, OR, NOT) of multiple filters."""

    def __init__(self, operator, *filters):
        """
        Initialize a BooleanFilter.

        :param operator: The boolean operator ('AND', 'OR', 'NOT').
        :param filters: Child filter objects.
        """
        self.operator = operator  # 'AND', 'OR', 'NOT'
        self.filters = filters

    def format_for_cypher(self, query_context, default_model, param_prefix="p"):
        """
        Produce a combined Cypher fragment for all nested filters.

        :param query_context: Context mapping models to aliases.
        :param default_model: Default alias to use.
        :param param_prefix: Prefix for generated parameter names.
        :returns: A tuple (cypher_fragment, parameters_dict).
        """
        fragments = []
        all_params = {}

        for i, filter_obj in enumerate(self.filters):
            fragment, params = filter_obj.format_for_cypher(
                query_context, default_model, f"{param_prefix}_{i}"
            )
            fragments.append(fragment)
            all_params.update(params)

        if self.operator == "NOT":
            return f"NOT ({fragments[0]})", all_params

        joint = f" {self.operator} "
        return f"({joint.join(fragments)})", all_params


class RelationshipFilter:  # pylint: disable=too-few-public-methods
    """Represents a filter based on node relationships using Cypher EXISTS subqueries."""

    def __init__(self, filter_spec):
        """
        Initialize a RelationshipFilter from a specification dictionary.

        :param filter_spec: Dictionary containing 'relationship', 'direction', 'target_model', etc.
        :raises BadFilterFormat: If 'relationship' attribute is missing.
        """
        self.filter_spec = filter_spec
        if "relationship" not in filter_spec:
            raise BadFilterFormat("`relationship` is a mandatory attribute.")
        self.relationship = filter_spec["relationship"]
        self.direction = filter_spec.get("direction", "out")
        self.target_model = filter_spec.get("target_model")
        self.value = filter_spec.get("value")

    def format_for_cypher(self, query_context, default_model, param_prefix="p"):
        """
        Format the relationship filter into an EXISTS { ... } Cypher fragment.

        :param query_context: Context mapping models to aliases.
        :param default_model: Default alias to use.
        :param param_prefix: Prefix for generated parameter names.
        :returns: A tuple (cypher_fragment, parameters_dict).
        """
        source_alias = get_model_from_spec(
            self.filter_spec, query_context, default_model
        )
        # Use a unique alias for the target node to avoid collisions in nested filters
        target_alias = f"rel_{param_prefix}"

        rel_cypher = f"[:{self.relationship}]"

        target_node = f"({target_alias})"
        if self.target_model:
            target_node = f"({target_alias}:{self.target_model})"

        if self.direction == "out":
            pattern = f"({source_alias})-{rel_cypher}->{target_node}"
        elif self.direction == "in":
            pattern = f"({source_alias})<-{rel_cypher}-{target_node}"
        elif self.direction == "both":
            pattern = f"({source_alias})-{rel_cypher}-{target_node}"
        else:
            raise BadFilterFormat(f"Invalid direction `{self.direction}`")

        if not self.value:
            # Optimization: if no filters and no target model, use anonymous node
            if not self.target_model:
                if self.direction == "out":
                    p = f"({source_alias})-{rel_cypher}->()"
                elif self.direction == "in":
                    p = f"({source_alias})<-{rel_cypher}-()"
                else:
                    p = f"({source_alias})-{rel_cypher}-()"
                return f"EXISTS {{ {p} }}", {}
            return f"EXISTS {{ {pattern} }}", {}

        # Recursive call for nested filters
        related_query_context = {self.target_model or "Related": target_alias}

        # We pass the current param_prefix to ensure uniqueness
        clauses, params = apply_filters(related_query_context, self.value,
                                        param_prefix=param_prefix)

        where_stmt = ""
        if clauses:
            where_stmt = f" WHERE {' AND '.join(clauses)}"

        return f"EXISTS {{ {pattern}{where_stmt} }}", params


def _is_iterable_filter(filter_spec):
    """
    Check if the filter specification is an iterable (but not a string or dict).

    :param filter_spec: The specification to check.
    :returns: Boolean.
    """
    return isinstance(filter_spec, Iterable) and not isinstance(
        filter_spec, (str, dict)
    )


def build_filters(filter_spec):  # pylint: disable=too-many-branches,too-many-return-statements
    """
    Recursively build Filter, BooleanFilter, or RelationshipFilter objects from a specification.

    :param filter_spec: A dictionary or list of dictionaries.
    :returns: A list of Filter-like objects.
    :raises BadFilterFormat: If the format is invalid.
    """
    if _is_iterable_filter(filter_spec):
        return list(chain.from_iterable(build_filters(item) for item in filter_spec))

    if isinstance(filter_spec, dict):
        for boolean_function in BOOLEAN_FUNCTIONS:
            if boolean_function.key in filter_spec:
                fn_args = filter_spec[boolean_function.key]

                if not _is_iterable_filter(fn_args):
                    raise BadFilterFormat(
                        f"`{boolean_function.key}` value must be an iterable"
                    )
                if boolean_function.only_one_arg and len(fn_args) != 1:
                    raise BadFilterFormat(
                        f"`{boolean_function.key}` must have one argument"
                    )
                if not boolean_function.only_one_arg and len(fn_args) < 1:
                    raise BadFilterFormat(
                        f"`{boolean_function.key}` must have one or more arguments"
                    )

                return [
                    BooleanFilter(boolean_function.operator, *build_filters(fn_args))
                ]

        if "relationship" in filter_spec:
            return [RelationshipFilter(filter_spec)]

    return [Filter(filter_spec)]


def apply_filters(query_context, filter_spec, param_prefix="p"):
    """
    Apply filters to a Cypher query context.

    :param query_context:
        A dictionary mapping model names to their Cypher aliases.
        Example: {'Foo': 'f', 'Bar': 'b'}

    :param filter_spec:
        A dict or an iterable of dicts.

    :param param_prefix:
        Prefix for generated Cypher parameters.

    :returns:
        A tuple (cypher_where_clauses, parameters)
        Where cypher_where_clauses is a list of strings to be joined by AND.
    """
    filters = build_filters(filter_spec)
    default_model = get_default_model(query_context)

    cypher_filters = []
    all_params = {}

    for i, filter_obj in enumerate(filters):
        fragment, params = filter_obj.format_for_cypher(
            query_context, default_model, f"{param_prefix}_{i}"
        )
        cypher_filters.append(fragment)
        all_params.update(params)

    return cypher_filters, all_params
