"""
Entry point for the high-level search_filter_sort_paginate function.
"""
import json
import logging
from .filters import apply_filters
from .sorting import apply_sort
from .pagination import apply_pagination
from .exceptions import FieldNotFound, BadFilterFormat

log = logging.getLogger(__name__)


def search_filter_sort_paginate(  # pylint: disable=too-many-locals,too-many-arguments,too-many-positional-arguments
    neo4j_session,
    model_name,
    filter_spec=None,
    page=1,
    items_per_page=5,
    sort_by=None,
):
    """
    Common functionality for searching, filtering, sorting, and pagination in Neo4j.

    :param neo4j_session: A Neo4j session object.
    :param model_name: The Label of the nodes to search for (e.g., 'Foo').
    :param filter_spec: Filter specification (dict or JSON string).
    :param page: Page number (starts at 1).
    :param items_per_page: Number of items per page.
    :param sort_by: List of sort dicts or a single sort dict.
    """
    try:
        # 1. Initialize context and base query
        # We use 'n' as the alias for the target nodes
        query_context = {model_name: "n"}
        base_match = f"MATCH (n:{model_name})"

        where_clauses = []
        all_params = {}

        # 2. Apply Filters
        if filter_spec:
            if isinstance(filter_spec, str):
                filter_spec = json.loads(filter_spec)

            clauses, params = apply_filters(query_context, filter_spec)
            where_clauses.extend(clauses)
            all_params.update(params)

        where_stmt = ""
        if where_clauses:
            where_stmt = f" WHERE {' AND '.join(where_clauses)}"

        # 3. Apply Sorting
        order_by_stmt = ""
        if sort_by:
            sort_clauses = apply_sort(query_context, sort_by)
            if sort_clauses:
                order_by_stmt = f" ORDER BY {', '.join(sort_clauses)}"

        # 4. Handle Pagination (Skip/Limit)
        # To get total results, we might need a separate count query or use collect/count
        # For simplicity, let's run a count query first if pagination is needed
        count_query = f"{base_match}{where_stmt} RETURN count(n) AS total"
        result = neo4j_session.run(count_query, **all_params)
        total_results = result.single()["total"]

        pagination_data, pagination = apply_pagination(
            page_number=page,
            page_size=items_per_page if items_per_page != -1 else None,
            total_results=total_results,
        )

        # 5. Build Final Query
        final_query = f"{base_match}{where_stmt} RETURN n"
        if order_by_stmt:
            final_query += order_by_stmt

        if pagination_data["skip"]:
            final_query += f" SKIP {pagination_data['skip']}"
        if pagination_data["limit"]:
            final_query += f" LIMIT {pagination_data['limit']}"

        # 6. Execute Final Query
        results = neo4j_session.run(final_query, **all_params)
        items = [record["n"] for record in results]

        return {
            "items": items,
            "itemsPerPage": pagination.page_size,
            "page": pagination.page_number,
            "total": pagination.total_results,
        }

    except (FieldNotFound, BadFilterFormat):
        log.error("Error building or applying filters")
        raise
    except Exception:
        log.error("Unexpected error in search_filter_sort_paginate")
        raise
