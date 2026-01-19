# NEO4j filters

> Filter, sort and paginate Neo4j Cypher queries. Ideal for exposing these actions over a REST API.

> Heavily inspired by [sqlalchemy-filters](https://github.com/juliotrigo/sqlalchemy-filters)

> search_filter_sort_paginate inspiration comes from Netflix project https://github.com/Netflix/dispatch

This library helps you generate fragments for Cypher queries based on a simple, declarative dictionary format. It aims to support building dynamic queries from API request parameters in a way similar to sqlalchemy-filters.

**TEMPORARY WARNING**: The adaptation from sqlalchemy to cypher was performed using Gemini 3 Flash model and antigravity with knowledge of sqlalchemy but not so big of cypher . Use at your own risk. 

TODO: Integration in progress.

## Installation
TODO: library build process
```shell
pip install neo4j-filters
```

## Basic Usage

The library provides individual functions for filters, sorting, and pagination, as well as a high-level `search_filter_sort_paginate` function.

### search_filter_sort_paginate

This is the easiest way to use the library if you are using a standard Neo4j driver session.

```python
from neo4j_filters import search_filter_sort_paginate

# Example parameters from an API request
filter_spec = {'field': 'name', 'op': 'contains', 'value': 'Alice'}
sort_by = [{'field': 'name', 'direction': 'asc'}]

result = search_filter_sort_paginate(
    neo4j_session=session,
    model_name='Person',
    filter_spec=filter_spec,
    page=1,
    items_per_page=10,
    sort_by=sort_by
)

# TODO: remove Nodes, convert back to model dict
# result is a dict:
# {
#   "items": [<Node...>, <Node...>],
#   "itemsPerPage": 10,
#   "page": 1,
#   "total": 42
# }
```

## Advanced Usage

If you need more control, you can use the low-level functions.

### Filtering

```python
from neo4j_filters import apply_filters

query_context = {"Person": "n"}  # Maps Labels to aliases used in your MATCH
filter_spec = [{'field': 'name', 'op': '==', 'value': 'Alice'}]

where_clauses, params = apply_filters(query_context, filter_spec)

# where_clauses: ["n.name = $p_0_0_..."]
# params: {"p_0_0_...": "Alice"}

cypher = f"MATCH (n:Person) WHERE {' AND '.join(where_clauses)} RETURN n"
results = session.run(cypher, **params)
```

### Sorting

```python
from neo4j_filters import apply_sort

query_context = {"Person": "n"}
sort_spec = [{'field': 'name', 'direction': 'asc'}]

sort_clauses = apply_sort(query_context, sort_spec)
# sort_clauses: ["n.name ASC"]

cypher = f"MATCH (n:Person) RETURN n ORDER BY {', '.join(sort_clauses)}"
```

### Pagination

```python
from neo4j_filters import apply_pagination

# returns a SKIP/LIMIT dict and a Pagination namedtuple
pagination_data, pagination = apply_pagination(page_number=2, page_size=10, total_results=100)

# pagination_data: {'skip': 10, 'limit': 10}
# pagination attributes: page_number, page_size, num_pages, total_results
```

## Filter Format

Filters can be a single dictionary or a list of dictionaries.

### Standard Operators

- `==`, `eq`
- `!=`, `ne`
- `>`, `gt`
- `<`, `lt`
- `>=`, `ge`
- `<=`, `le`
- `is_null`
- `is_not_null`
- `contains`
- `starts_with`
- `ends_with`
- `like` / `ilike` (uses Neo4j regex `=~`)
- `in` / `not_in`

### Boolean Functions

`and`, `or`, and `not` functions can be nested:

```python
filter_spec = {
    'or': [
        {'field': 'age', 'op': '>', 'value': 18},
        {'and': [
            {'field': 'has_permission', 'op': '==', 'value': True},
            {'field': 'role', 'op': '==', 'value': 'admin'}
        ]}
    ]
}
```

### Relationship Filters

You can filter nodes based on their relationships using the `relationship` key:

```python
filter_spec = {
    "relationship": "FRIEND",
    "direction": "out",             # 'out', 'in', or 'both' (default: 'out')
    "target_model": "Person",       # Optional: Label of the related node
    "value": {                      # Optional: Filters to apply to the related node
        "field": "name", 
        "op": "==", 
        "value": "Alice"
    }
}
```

This generates an `EXISTS { (n)-[:FRIEND]->(related:Person) WHERE ... }` subquery.

## Running Tests

Start the support container:

```shell
make container
```

Then run tests (requires `pytest`):

```shell
source .venv/bin/activate
make test
```

## License

MIT. See [LICENSE](LICENSE) for details.
