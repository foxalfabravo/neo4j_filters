"""
Internal representation of models and fields, and context management.
"""
from .exceptions import BadQuery, BadSpec


class Field:  # pylint: disable=too-few-public-methods
    """Represents a field in a Cypher query, associated with a model alias."""

    def __init__(self, model_alias, field_name):
        """
        Initialize a Field.

        :param model_alias: The variable name in Cypher, e.g., 'n' in 'MATCH (n:Person)'
        :param field_name: The name of the property on the node.
        """
        self.model_alias = model_alias
        self.field_name = field_name

    def get_cypher_field(self):
        """
        Return the Cypher representation of the field (e.g., 'n.name').

        :returns: A string representing the field in Cypher.
        """
        return f"{self.model_alias}.{self.field_name}"


def get_model_from_spec(spec, query, default_model=None):
    """
    Identify the Cypher alias for a model based on the specification.

    In Cypher, we map 'model' (Label) to an alias.
    'query' is expected to be a dict mapping Label -> Alias.

    :param spec: A dictionary containing an optional 'model' key.
    :param query: A query context mapping model names to aliases.
    :param default_model: An optional default alias if none is specified.
    :returns: The Cypher alias for the model.
    :raises BadQuery: If the query context is empty.
    :raises BadSpec: If the model is not found or is ambiguous.
    """
    if not query:
        raise BadQuery("The query context is empty.")

    model_name = spec.get("model")
    if model_name is not None:
        if model_name not in query:
            raise BadSpec(f"The query does not contain model `{model_name}`.")
        return query[model_name]

    if len(query) == 1:
        return list(query.values())[0]
    if default_model is not None:
        return default_model

    raise BadSpec("Ambiguous spec. Please specify a model.")


def get_default_model(query):
    """
    Get the default model alias from a query context.

    If there is exactly one model in the context, it is returned.

    :param query: A query context mapping model names to aliases.
    :returns: The alias of the single model in the context, or None.
    """
    if len(query) == 1:
        return list(query.values())[0]
    return None
