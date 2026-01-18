from .exceptions import BadQuery, BadSpec


class Field(object):

    def __init__(self, model_alias, field_name):
        self.model_alias = model_alias  # This is the variable name in Cypher, e.g., 'n' in 'MATCH (n:Person)'
        self.field_name = field_name

    def get_cypher_field(self):
        return "{}.{}".format(self.model_alias, self.field_name)


def get_model_from_spec(spec, query, default_model=None):
    """
    In Cypher, we map 'model' (Label) to an alias.
    'query' is expected to be a dict or object mapping Label -> Alias.
    """
    if not query:
        raise BadQuery("The query context is empty.")

    model_name = spec.get("model")
    if model_name is not None:
        if model_name not in query:
            raise BadSpec("The query does not contain model `{}`.".format(model_name))
        return query[model_name]
    else:
        if len(query) == 1:
            return list(query.values())[0]
        elif default_model is not None:
            return default_model
        else:
            raise BadSpec("Ambiguous spec. Please specify a model.")


def get_default_model(query):
    if len(query) == 1:
        return list(query.values())[0]
    return None
