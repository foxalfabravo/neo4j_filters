from neo4j_filters import apply_filters


def test_apply_filters_simple():
    query_context = {"Bar": "b"}
    filters = [{"model": "Bar", "field": "name", "op": "==", "value": "name_1"}]

    where_clauses, params = apply_filters(query_context, filters)

    assert len(where_clauses) == 1
    # Check that it contains "b.name = $p0_"
    assert "b.name = $p_0_" in where_clauses[0]
    assert len(params) == 1
    # Since I used id(self), I can't predict the exact param name easily without checking the logic
    # But I can check if the value is correct
    assert list(params.values())[0] == "name_1"


def test_apply_filters_multiple_models():
    query_context = {"Foo": "f", "Bar": "b"}
    filters = [
        {"model": "Foo", "field": "count", "op": ">", "value": 10},
        {"model": "Bar", "field": "name", "op": "==", "value": "bar1"},
    ]

    where_clauses, params = apply_filters(query_context, filters)

    assert len(where_clauses) == 2
    assert any("f.count > $p_0_" in clause for clause in where_clauses)
    assert any("b.name = $p_1_" in clause for clause in where_clauses)
    assert 10 in params.values()
    assert "bar1" in params.values()


def test_apply_filters_and_or():
    query_context = {"Foo": "f"}
    filters = {
        "or": [
            {"field": "id", "op": "==", "value": 1},
            {"field": "id", "op": "==", "value": 2},
        ]
    }

    where_clauses, params = apply_filters(query_context, filters)

    assert len(where_clauses) == 1
    assert " OR " in where_clauses[0]
    assert "f.id = $p_0_" in where_clauses[0]
    assert len(params) == 2


def test_apply_filters_not():
    query_context = {"Foo": "f"}
    filters = {"not": [{"field": "id", "op": "==", "value": 1}]}

    where_clauses, params = apply_filters(query_context, filters)

    assert len(where_clauses) == 1
    assert "NOT (f.id = $p_0_" in where_clauses[0]
    assert params[list(params.keys())[0]] == 1
