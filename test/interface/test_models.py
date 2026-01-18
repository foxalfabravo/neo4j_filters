import pytest
from neo4j_filters.exceptions import BadSpec, BadQuery
from neo4j_filters.models import get_default_model, get_model_from_spec


class TestGetModelFromSpec:

    def test_query_context_empty(self):
        query_context = {}
        spec = {"field": "name", "op": "==", "value": "name_1"}

        with pytest.raises(BadQuery) as err:
            get_model_from_spec(spec, query_context)

        assert "The query context is empty." == str(err.value)

    def test_query_with_named_model(self):
        query_context = {"Bar": "b"}
        spec = {"model": "Bar"}

        model_alias = get_model_from_spec(spec, query_context)
        assert model_alias == "b"

    def test_query_with_missing_named_model(self):
        query_context = {"Bar": "b"}
        spec = {"model": "Buz"}

        with pytest.raises(BadSpec) as err:
            get_model_from_spec(spec, query_context)

        assert "The query does not contain model `Buz`." == str(err.value)

    def test_multiple_models_ambiguous_spec(self):
        query_context = {"Bar": "b", "Qux": "q"}
        spec = {"field": "name", "op": "==", "value": "name_1"}

        with pytest.raises(BadSpec) as err:
            get_model_from_spec(spec, query_context)

        assert "Ambiguous spec. Please specify a model." == str(err.value)


class TestGetDefaultModel:

    def test_single_model_query(self):
        query_context = {"Foo": "f"}
        assert get_default_model(query_context) == "f"

    def test_multi_model_query(self):
        query_context = {"Foo": "f", "Bar": "b"}
        assert get_default_model(query_context) is None

    def test_empty_query(self):
        query_context = {}
        assert get_default_model(query_context) is None
