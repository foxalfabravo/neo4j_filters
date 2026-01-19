import pytest
from neo4j_filters.filters import apply_filters

class TestRelationshipFilters:

    def test_basic_relationship_filter(self):
        query_context = {"Person": "n"}
        filters = [
            {
                "relationship": "FRIEND",
                "direction": "out",
                "value": {"field": "name", "op": "==", "value": "Alice"}
            }
        ]

        where_clauses, params = apply_filters(query_context, filters)

        assert len(where_clauses) == 1
        # We expect something like EXISTS { (n)-[:FRIEND]->(related) WHERE related.name = $p0_... }
        assert "EXISTS { (n)-[:FRIEND]->(" in where_clauses[0]
        assert "WHERE" in where_clauses[0]
        assert ".name = $" in where_clauses[0]
        assert params != {}

    def test_relationship_filter_with_target_model(self):
        query_context = {"Person": "n"}
        filters = [
            {
                "relationship": "ACTED_IN",
                "target_model": "Movie",
                "value": {"field": "title", "op": "==", "value": "The Matrix"}
            }
        ]

        where_clauses, params = apply_filters(query_context, filters)

        assert "[:ACTED_IN]->(rel_p_0:Movie)" in where_clauses[0]

    def test_relationship_filter_direction_in(self):
        query_context = {"Person": "n"}
        filters = [
            {
                "relationship": "FOLLOWED_BY",
                "direction": "in",
                "value": {"field": "name", "op": "==", "value": "Bob"}
            }
        ]

        where_clauses, params = apply_filters(query_context, filters)

        assert "<-[:FOLLOWED_BY]-(rel_p_0)" in where_clauses[0]

    def test_relationship_filter_direction_both(self):
        query_context = {"Person": "n"}
        filters = [
            {
                "relationship": "KNOWS",
                "direction": "both",
                "value": {"field": "name", "op": "==", "value": "Charlie"}
            }
        ]

        where_clauses, params = apply_filters(query_context, filters)

        assert "-[:KNOWS]-(rel_p_0)" in where_clauses[0]

    def test_relationship_filter_no_value(self):
        query_context = {"Person": "n"}
        filters = [
            {
                "relationship": "HAS_CAR",
            }
        ]

        where_clauses, params = apply_filters(query_context, filters)

        assert "EXISTS { (n)-[:HAS_CAR]->() }" in where_clauses[0]
        assert params == {}

    def test_relationship_filter_multiple_conditions(self):
        query_context = {"Person": "n"}
        filters = [
            {
                "relationship": "HAS_CAR",
                "value": [
                    {"field": "brand", "op": "==", "value": "Tesla"},
                    {"field": "model", "op": "==", "value": "Model 3"}
                ]
            }
        ]

        where_clauses, params = apply_filters(query_context, filters)

        assert "EXISTS { (n)-[:HAS_CAR]->(rel_p_0) WHERE rel_p_0.brand =" in where_clauses[0]
        assert " AND rel_p_0.model =" in where_clauses[0]
        # Check that we have different param values
        assert len(params) == 2

    def test_nested_relationship_filter(self):
        query_context = {"Person": "n"}
        # Person who has a friend who owns a Tesla
        filters = [
            {
                "relationship": "FRIEND",
                "value": {
                    "relationship": "OWNS",
                    "target_model": "Car",
                    "value": {"field": "brand", "op": "==", "value": "Tesla"}
                }
            }
        ]

        where_clauses, params = apply_filters(query_context, filters)

        # The inner filter will also use a unique alias
        assert "EXISTS { (n)-[:FRIEND]->(rel_p_0) WHERE EXISTS { (rel_p_0)-[:OWNS]->(rel_p_0_0:Car) WHERE rel_p_0_0.brand =" in where_clauses[0]
