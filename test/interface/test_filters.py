import pytest
from neo4j_filters.exceptions import BadFilterFormat
from neo4j_filters.filters import apply_filters


class TestFiltersNotApplied:

    def test_no_filters_provided(self):
        query_context = {"Bar": "b"}
        filters = []

        where_clauses, params = apply_filters(query_context, filters)

        assert where_clauses == []
        assert params == {}

    @pytest.mark.parametrize("filter_", ["some text", 1, ""])
    def test_wrong_filters_format(self, filter_):
        query_context = {"Bar": "b"}
        filters = [filter_]

        with pytest.raises(BadFilterFormat) as err:
            apply_filters(query_context, filters)

        expected_error = "Filter spec `{}` should be a dictionary.".format(filter_)
        assert expected_error == str(err.value)

    def test_invalid_operator(self):
        query_context = {"Bar": "b"}
        filters = [{"field": "name", "op": "op_not_valid", "value": "name_1"}]

        with pytest.raises(BadFilterFormat) as err:
            apply_filters(query_context, filters)

        assert "Operator `op_not_valid` not valid." == str(err.value)

    def test_no_field_provided(self):
        query_context = {"Bar": "b"}
        filters = [{"op": "==", "value": "name_1"}]

        with pytest.raises(BadFilterFormat) as err:
            apply_filters(query_context, filters)

        expected_error = "`field` is a mandatory filter attribute."
        assert expected_error == str(err.value)

    def test_no_value_provided(self):
        query_context = {"Bar": "b"}
        filters = [
            {
                "field": "name",
                "op": "==",
            }
        ]

        with pytest.raises(BadFilterFormat) as err:
            apply_filters(query_context, filters)

        assert "`value` must be provided." == str(err.value)


class TestMultipleModels:

    def test_multiple_models(self):
        query_context = {"Bar": "b", "Qux": "q"}
        filters = [
            {"model": "Bar", "field": "name", "op": "==", "value": "name_1"},
            {"model": "Qux", "field": "name", "op": "==", "value": "name_1"},
        ]

        where_clauses, params = apply_filters(query_context, filters)

        assert len(where_clauses) == 2
        assert any("b.name = $p_0_" in clause for clause in where_clauses)
        assert any("q.name = $p_1_" in clause for clause in where_clauses)


class TestApplyIsNullFilter:

    def test_filter_field_with_null_values(self):
        query_context = {"Bar": "b"}
        filters = [{"field": "count", "op": "is_null"}]

        where_clauses, params = apply_filters(query_context, filters)

        assert "b.count IS NULL" in where_clauses[0]


class TestApplyIsNotNullFilter:

    def test_filter_field_with_not_null_values(self):
        query_context = {"Bar": "b"}
        filters = [{"field": "count", "op": "is_not_null"}]

        where_clauses, params = apply_filters(query_context, filters)

        assert "b.count IS NOT NULL" in where_clauses[0]


class TestApplyBooleanFunctions:

    def test_and(self):
        query_context = {"Bar": "b"}
        filters = {
            "and": [
                {"field": "name", "op": "==", "value": "name_1"},
                {"field": "count", "op": "==", "value": 5},
            ]
        }

        where_clauses, params = apply_filters(query_context, filters)

        assert len(where_clauses) == 1
        assert "b.name = $p_0_" in where_clauses[0]
        assert " AND " in where_clauses[0]
        assert "b.count = $p_0_" in where_clauses[0]

    def test_or(self):
        query_context = {"Bar": "b"}
        filters = {
            "or": [
                {"field": "name", "op": "==", "value": "name_1"},
                {"field": "name", "op": "==", "value": "name_2"},
            ]
        }

        where_clauses, params = apply_filters(query_context, filters)

        assert len(where_clauses) == 1
        assert " OR " in where_clauses[0]

    def test_not(self):
        query_context = {"Bar": "b"}
        filters = {"not": [{"field": "name", "op": "==", "value": "name_1"}]}

        where_clauses, params = apply_filters(query_context, filters)

        assert len(where_clauses) == 1
        assert "NOT (b.name = $p_0_" in where_clauses[0]


class TestApplySearchOperators:

    def test_contains(self):
        query_context = {"Bar": "b"}
        filters = [{"field": "name", "op": "contains", "value": "foo"}]

        where_clauses, params = apply_filters(query_context, filters)
        assert "b.name CONTAINS $p_0_" in where_clauses[0]

    def test_starts_with(self):
        query_context = {"Bar": "b"}
        filters = [{"field": "name", "op": "starts_with", "value": "foo"}]

        where_clauses, params = apply_filters(query_context, filters)
        assert "b.name STARTS WITH $p_0_" in where_clauses[0]

    def test_ends_with(self):
        query_context = {"Bar": "b"}
        filters = [{"field": "name", "op": "ends_with", "value": "foo"}]

        where_clauses, params = apply_filters(query_context, filters)
        assert "b.name ENDS WITH $p_0_" in where_clauses[0]
