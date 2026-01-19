"""
Logic for field selection (load restrictions) in Cypher queries.
"""
from .exceptions import BadLoadFormat
from .models import get_model_from_spec, get_default_model


class LoadOnly:  # pylint: disable=too-few-public-methods
    """Represents a set of fields to be loaded (returned) for a specific model."""

    def __init__(self, load_spec):
        """
        Initialize a LoadOnly object from a specification dictionary.

        :param load_spec: A dictionary with a 'fields' key (list of field names).
        :raises BadLoadFormat: If the specification is invalid.
        """
        self.load_spec = load_spec

        if not isinstance(load_spec, dict):
            raise BadLoadFormat(
                f"Load spec `{load_spec}` should be a dictionary."
            )

        try:
            field_names = load_spec["fields"]
        except KeyError as exc:
            raise BadLoadFormat("`fields` is a mandatory attribute.") from exc

        self.field_names = field_names

    def format_for_cypher(self, query_context, default_model):
        """
        Produce a list of return fragments for Cypher.

        :param query_context: A dictionary mapping model names to aliases.
        :param default_model: Default alias if none is specified in spec.
        :returns: A list of strings like ["n.id", "n.name"].
        """
        model_alias = get_model_from_spec(self.load_spec, query_context, default_model)

        return [
            f"{model_alias}.{field_name}" for field_name in self.field_names
        ]


def apply_loads(query_context, load_spec):
    """
    Apply load restrictions (field selection) to a Cypher query context.

    :param query_context:
        A dictionary mapping model names to their Cypher aliases.

    :param load_spec:
        A dictionary, list of dictionaries, or a simple list of field names.

    :returns:
        A list of Cypher return fragments (e.g., ["n.id", "n.name"]).
    """
    if isinstance(load_spec, list) and all(
        map(lambda item: isinstance(item, str), load_spec)
    ):
        load_spec = {"fields": load_spec}

    if isinstance(load_spec, dict):
        load_spec = [load_spec]

    loads = [LoadOnly(item) for item in load_spec]
    default_model = get_default_model(query_context)

    cypher_loads = []
    for load in loads:
        cypher_loads.extend(load.format_for_cypher(query_context, default_model))

    return cypher_loads
