import pytest
from neo4j_filters.exceptions import BadLoadFormat, BadSpec
from neo4j_filters.loads import apply_loads


class TestLoadNotApplied(object):

    @pytest.mark.parametrize("spec", [1, []])
    def test_wrong_spec_format(self, spec):
        query_context = {"Bar": "b"}
        load_spec = [spec]

        with pytest.raises(BadLoadFormat) as err:
            apply_loads(query_context, load_spec)

        expected_error = "Load spec `{}` should be a dictionary.".format(spec)
        assert expected_error == str(err.value)

    def test_field_not_provided(self):
        query_context = {"Bar": "b"}
        load_spec = [{}]

        with pytest.raises(BadLoadFormat) as err:
            apply_loads(query_context, load_spec)

        expected_error = "`fields` is a mandatory attribute."
        assert expected_error == str(err.value)


class TestLoadsApplied(object):

    def test_no_load_provided(self):
        query_context = {"Bar": "b"}
        load_spec = []

        cypher_loads = apply_loads(query_context, load_spec)
        assert cypher_loads == []

    def test_single_value(self):
        query_context = {"Bar": "b"}
        loads = [{"fields": ["name"]}]

        cypher_loads = apply_loads(query_context, loads)
        assert cypher_loads == ["b.name"]

    def test_multiple_values_single_model(self):
        query_context = {"Foo": "f"}
        loads = [{"fields": ["name", "count"]}]

        cypher_loads = apply_loads(query_context, loads)
        assert cypher_loads == ["f.name", "f.count"]

    def test_multiple_values_multiple_models(self):
        query_context = {"Foo": "f", "Bar": "b"}
        loads = [
            {"model": "Foo", "fields": ["count"]},
            {"model": "Bar", "fields": ["count"]},
        ]

        cypher_loads = apply_loads(query_context, loads)
        assert cypher_loads == ["f.count", "b.count"]

    def test_a_single_dict_can_be_supplied_as_load_spec(self):
        query_context = {"Foo": "f"}
        load_spec = {"fields": ["name", "count"]}

        cypher_loads = apply_loads(query_context, load_spec)
        assert cypher_loads == ["f.name", "f.count"]

    def test_a_list_of_fields_can_be_supplied_as_load_spec(self):
        query_context = {"Foo": "f"}
        load_spec = ["name", "count"]

        cypher_loads = apply_loads(query_context, load_spec)
        assert cypher_loads == ["f.name", "f.count"]

    def test_ambiguous_query(self):
        query_context = {"Foo": "f", "Bar": "b"}
        load_spec = [{"fields": ["count"]}]

        with pytest.raises(BadSpec) as err:
            apply_loads(query_context, load_spec)

        assert "Ambiguous spec. Please specify a model." == str(err.value)
