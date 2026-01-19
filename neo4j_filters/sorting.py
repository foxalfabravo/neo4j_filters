"""
Logic for building Cypher ORDER BY fragments.
"""
from .exceptions import BadSortFormat
from .models import Field, get_model_from_spec, get_default_model

SORT_ASCENDING = "asc"
SORT_DESCENDING = "desc"


class Sort:  # pylint: disable=too-few-public-methods
    """Represents a sorting criteria in a Cypher query."""

    def __init__(self, sort_spec):
        """
        Initialize a Sort object from a specification dictionary.

        :param sort_spec: A dictionary with 'field' and 'direction' keys.
        :raises BadSortFormat: If the specification is invalid.
        """
        self.sort_spec = sort_spec

        if not isinstance(sort_spec, dict):
            raise BadSortFormat(
                f"Sort spec `{sort_spec}` should be a dictionary."
            )

        try:
            field_name = sort_spec["field"]
            direction = sort_spec["direction"]
        except KeyError as exc:
            raise BadSortFormat("`field` and `direction` are mandatory attributes.") from exc

        if direction not in [SORT_ASCENDING, SORT_DESCENDING]:
            raise BadSortFormat(f"Direction `{direction}` not valid.")

        self.field_name = field_name
        self.direction = direction

    def format_for_cypher(self, query_context, default_model):
        """
        Produce a Cypher string for this sort criteria.

        :param query_context: A dictionary mapping model names to aliases.
        :param default_model: Default alias if none is specified in spec.
        :returns: A string like "n.name ASC".
        """
        model_alias = get_model_from_spec(self.sort_spec, query_context, default_model)
        field = Field(model_alias, self.field_name)
        cypher_field = field.get_cypher_field()

        direction = "ASC" if self.direction == SORT_ASCENDING else "DESC"
        return f"{cypher_field} {direction}"


def apply_sort(query_context, sort_spec):
    """
    Apply sorting to a Cypher query context.

    :param query_context:
        A dictionary mapping model names to their Cypher aliases.

    :param sort_spec:
        A dictionary or a list of dictionaries defining sort criteria.

    :returns:
        A list of Cypher order by fragments (e.g., ["n.name ASC", "n.id DESC"]).
    """
    if isinstance(sort_spec, dict):
        sort_spec = [sort_spec]

    sorts = [Sort(item) for item in sort_spec]
    default_model = get_default_model(query_context)

    cypher_sorts = [
        sort.format_for_cypher(query_context, default_model) for sort in sorts
    ]

    return cypher_sorts
