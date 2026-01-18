from .exceptions import BadLoadFormat
from .models import get_model_from_spec, get_default_model


class LoadOnly(object):

    def __init__(self, load_spec):
        self.load_spec = load_spec

        if not isinstance(load_spec, dict):
            raise BadLoadFormat(
                "Load spec `{}` should be a dictionary.".format(load_spec)
            )

        try:
            field_names = load_spec["fields"]
        except KeyError:
            raise BadLoadFormat("`fields` is a mandatory attribute.")

        self.field_names = field_names

    def format_for_cypher(self, query_context, default_model):
        model_alias = get_model_from_spec(self.load_spec, query_context, default_model)

        return [
            "{}.{}".format(model_alias, field_name) for field_name in self.field_names
        ]


def apply_loads(query_context, load_spec):
    """Apply load restrictions to a Cypher query context.

    :param load_spec:
        A list of dictionaries or a list of field names.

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
