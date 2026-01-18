from .exceptions import BadSortFormat
from .models import Field, get_model_from_spec, get_default_model

SORT_ASCENDING = "asc"
SORT_DESCENDING = "desc"


class Sort(object):

    def __init__(self, sort_spec):
        self.sort_spec = sort_spec

        if not isinstance(sort_spec, dict):
            raise BadSortFormat(
                "Sort spec `{}` should be a dictionary.".format(sort_spec)
            )

        try:
            field_name = sort_spec["field"]
            direction = sort_spec["direction"]
        except KeyError:
            raise BadSortFormat("`field` and `direction` are mandatory attributes.")

        if direction not in [SORT_ASCENDING, SORT_DESCENDING]:
            raise BadSortFormat("Direction `{}` not valid.".format(direction))

        self.field_name = field_name
        self.direction = direction

    def format_for_cypher(self, query_context, default_model):
        model_alias = get_model_from_spec(self.sort_spec, query_context, default_model)
        field = Field(model_alias, self.field_name)
        cypher_field = field.get_cypher_field()

        direction = "ASC" if self.direction == SORT_ASCENDING else "DESC"
        return "{} {}".format(cypher_field, direction)


def apply_sort(query_context, sort_spec):
    """Apply sorting to a Cypher query context.

    :param query_context:
        A dictionary mapping model names to their Cypher aliases.

    :param sort_spec:
        A list of dictionaries.

    :returns:
        A list of Cypher order by fragments.
    """
    if isinstance(sort_spec, dict):
        sort_spec = [sort_spec]

    sorts = [Sort(item) for item in sort_spec]
    default_model = get_default_model(query_context)

    cypher_sorts = [
        sort.format_for_cypher(query_context, default_model) for sort in sorts
    ]

    return cypher_sorts
