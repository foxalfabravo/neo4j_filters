import pytest
from neo4j_filters import search_filter_sort_paginate


@pytest.mark.usefixtures("sample_data")
class TestRealQueries:

    def test_filter_by_name_equality(self, neo4j_session):
        filter_spec = {"field": "name", "op": "==", "value": "foo1"}
        result = search_filter_sort_paginate(
            neo4j_session, "Foo", filter_spec=filter_spec
        )

        assert result["total"] == 1
        assert len(result["items"]) == 1
        assert result["items"][0]["name"] == "foo1"

    def test_filter_by_count_range(self, neo4j_session):
        filter_spec = {"field": "count", "op": ">", "value": 15}
        # Expected: foo2 (20), foo3 (30)
        result = search_filter_sort_paginate(
            neo4j_session,
            "Foo",
            filter_spec=filter_spec,
            sort_by={"field": "count", "direction": "asc"},
        )

        assert result["total"] == 2
        assert result["items"][0]["name"] == "foo2"
        assert result["items"][1]["name"] == "foo3"

    def test_filter_contains(self, neo4j_session):
        filter_spec = {"field": "name", "op": "contains", "value": "bar"}
        result = search_filter_sort_paginate(
            neo4j_session, "Bar", filter_spec=filter_spec
        )

        assert result["total"] == 2
        names = [item["name"] for item in result["items"]]
        assert "bar1" in names
        assert "bar2" in names

    def test_filter_in_list(self, neo4j_session):
        filter_spec = {"field": "id", "op": "in", "value": [1, 3]}
        result = search_filter_sort_paginate(
            neo4j_session,
            "Foo",
            filter_spec=filter_spec,
            sort_by={"field": "id", "direction": "asc"},
        )

        assert result["total"] == 2
        assert result["items"][0]["id"] == 1
        assert result["items"][1]["id"] == 3

    def test_sorting_descending(self, neo4j_session):
        result = search_filter_sort_paginate(
            neo4j_session, "Foo", sort_by={"field": "count", "direction": "desc"}
        )

        assert result["items"][0]["name"] == "foo3"  # 30
        assert result["items"][1]["name"] == "foo2"  # 20
        assert result["items"][2]["name"] == "foo1"  # 10

    def test_pagination(self, neo4j_session):
        # 3 Foos total. items_per_page=2.
        # Page 1
        result_p1 = search_filter_sort_paginate(
            neo4j_session,
            "Foo",
            page=1,
            items_per_page=2,
            sort_by={"field": "id", "direction": "asc"},
        )
        assert len(result_p1["items"]) == 2
        assert result_p1["total"] == 3
        assert result_p1["items"][0]["id"] == 1
        assert result_p1["items"][1]["id"] == 2

        # Page 2
        result_p2 = search_filter_sort_paginate(
            neo4j_session,
            "Foo",
            page=2,
            items_per_page=2,
            sort_by={"field": "id", "direction": "asc"},
        )
        assert len(result_p2["items"]) == 1
        assert result_p2["items"][0]["id"] == 3

    def test_boolean_and_filter(self, neo4j_session):
        filter_spec = {
            "and": [
                {"field": "name", "op": "contains", "value": "foo"},
                {"field": "count", "op": "<", "value": 25},
            ]
        }
        # Expected: foo1 (10), foo2 (20). foo3 (30) is excluded.
        result = search_filter_sort_paginate(
            neo4j_session, "Foo", filter_spec=filter_spec
        )

        assert result["total"] == 2
        names = [item["name"] for item in result["items"]]
        assert "foo1" in names
        assert "foo2" in names
        assert "foo3" not in names
