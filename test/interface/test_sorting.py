import pytest
from neo4j_filters.exceptions import BadSortFormat, BadSpec
from neo4j_filters.sorting import apply_sort


class TestSortNotApplied(object):

    def test_no_sort_provided(self):
        query_context = {"Bar": "b"}
        sort_spec = []

        cypher_sorts = apply_sort(query_context, sort_spec)

        assert cypher_sorts == []

    @pytest.mark.parametrize("sort", ["some text", 1, []])
    def test_wrong_sort_format(self, sort):
        query_context = {"Bar": "b"}
        sort_spec = [sort]

        with pytest.raises(BadSortFormat) as err:
            apply_sort(query_context, sort_spec)

        expected_error = "Sort spec `{}` should be a dictionary.".format(sort)
        assert expected_error == str(err.value)

    def test_field_not_provided(self):
        query_context = {"Bar": "b"}
        sort_spec = [{"direction": "asc"}]

        with pytest.raises(BadSortFormat) as err:
            apply_sort(query_context, sort_spec)

        assert "`field` and `direction` are mandatory attributes." == str(err.value)

    def test_direction_not_provided(self):
        query_context = {"Bar": "b"}
        sort_spec = [{"field": "name"}]

        with pytest.raises(BadSortFormat) as err:
            apply_sort(query_context, sort_spec)

        assert "`field` and `direction` are mandatory attributes." == str(err.value)

    def test_invalid_direction(self):
        query_context = {"Bar": "b"}
        sort_spec = [{"field": "name", "direction": "invalid_direction"}]

        with pytest.raises(BadSortFormat) as err:
            apply_sort(query_context, sort_spec)

        assert "Direction `invalid_direction` not valid." == str(err.value)


class TestSortApplied(object):

    def test_single_sort_field_asc(self):
        query_context = {"Bar": "b"}
        sort_spec = [{"field": "name", "direction": "asc"}]

        cypher_sorts = apply_sort(query_context, sort_spec)
        assert cypher_sorts == ["b.name ASC"]

    def test_single_sort_field_desc(self):
        query_context = {"Bar": "b"}
        sort_spec = [{"field": "name", "direction": "desc"}]

        cypher_sorts = apply_sort(query_context, sort_spec)
        assert cypher_sorts == ["b.name DESC"]

    def test_multiple_sort_fields(self):
        query_context = {"Bar": "b"}
        sort_spec = [
            {"field": "name", "direction": "asc"},
            {"field": "count", "direction": "desc"},
        ]

        cypher_sorts = apply_sort(query_context, sort_spec)
        assert cypher_sorts == ["b.name ASC", "b.count DESC"]

    def test_multiple_models(self):
        query_context = {"Bar": "b", "Qux": "q"}
        sort_spec = [
            {"model": "Bar", "field": "name", "direction": "asc"},
            {"model": "Qux", "field": "count", "direction": "asc"},
        ]

        cypher_sorts = apply_sort(query_context, sort_spec)
        assert cypher_sorts == ["b.name ASC", "q.count ASC"]

    def test_a_single_dict_can_be_supplied_as_sort_spec(self):
        query_context = {"Bar": "b"}
        sort_spec = {"field": "name", "direction": "desc"}

        cypher_sorts = apply_sort(query_context, sort_spec)
        assert cypher_sorts == ["b.name DESC"]

    def test_ambiguous_query(self):
        query_context = {"Bar": "b", "Foo": "f"}
        sort_spec = [{"field": "name", "direction": "asc"}]

        with pytest.raises(BadSpec) as err:
            apply_sort(query_context, sort_spec)

        assert "Ambiguous spec. Please specify a model." == str(err.value)
