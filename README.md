# NEO4j filters

> Filter, sort and paginate Neo4j cypher queries. Ideal for exposing these actions over a REST API.
> Heavily inspired by [sqlalchemy-filters](https://github.com/juliotrigo/sqlalchemy-filters)

Doc to be migrated from sqlalchemy-filters

## Filtering

Assuming that we have a cypher query:

```python
from neo4j_filters import apply_filters

query = "MATCH (n:Person) WHERE n.name = $name RETURN n"
filter_spec = [{'field': 'name', 'op': '==', 'value': 'name_1'}]
filtered_query = apply_filters(query, filter_spec)
```

## Sort

```python
from neo4j_filters import apply_sort


# `query` should be a match cypher query

sort_spec = [
    {'model': 'Foo', 'field': 'name', 'direction': 'asc'},
    {'model': 'Bar', 'field': 'id', 'direction': 'desc'},
]
sorted_query = apply_sort(query, sort_spec)

result = sorted_query.all()
```

`apply_sort` will attempt to automatically join models to `query` if they're not already present and a model-specific sort is supplied. The behaviour is the same as in `apply_filters`.

This allows flexibility for clients to sort by fields on related objects without specifying all possible joins on the server beforehand.

## Pagination

```python
from neo4j_filters import apply_pagination


# `query` should be a Neo4j query object

query, pagination = apply_pagination(query, page_number=1, page_size=10)

page_size, page_number, num_pages, total_results = pagination

assert 10 == len(query)
assert 10 == page_size == pagination.page_size
assert 1 == page_number == pagination.page_number
assert 3 == num_pages == pagination.num_pages
assert 22 == total_results == pagination.total_results
```

## Filters format

Filters must be provided in a list and will be applied sequentially. Each filter will be a dictionary element in that list, using the following format:

```python
filter_spec = [
    {'model': 'model_name', 'field': 'field_name', 'op': '==', 'value': 'field_value'},
    {'model': 'model_name', 'field': 'field_2_name', 'op': '!=', 'value': 'field_2_value'},
    # ...
]
```

The `model` key is optional if the original query being filtered only applies to one model.

If there is only one filter, the containing list may be omitted:

```python
filter_spec = {'field': 'field_name', 'op': '==', 'value': 'field_value'}
```

Where `field` is the name of the field that will be filtered using the operator provided in `op` (optional, defaults to `==`) and the provided `value` (optional, depending on the operator).

This is the list of operators that can be used:

- `is_null`
- `is_not_null`
- `==`, `eq`
- `!=`, `ne`
- `>`, `gt`
- `<`, `lt`
- `>=`, `ge`
- `<=`, `le`
- `like`
- `ilike`
- `not_ilike`
- `in`
- `not_in`
- `any`
- `not_any`

### any / not_any

Neo4j specific operators allow to filter queries on properties of type `ARRAY`. Use `any` to filter if a value is present in an array and `not_any` if it's not.

### Boolean Functions

`and`, `or`, and `not` functions can be used and nested within the filter specification:

```python
filter_spec = [
    {
        'or': [
            {
                'and': [
                    {'field': 'field_name', 'op': '==', 'value': 'field_value'},
                    {'field': 'field_2_name', 'op': '!=', 'value': 'field_2_value'},
                ]
            },
            {
                'not': [
                    {'field': 'field_3_name', 'op': '==', 'value': 'field_3_value'}
                ]
            },
        ],
    }
]
```

Note: `or` and `and` must reference a list of at least one element. `not` must reference a list of exactly one element.

## Sort format

Sort elements must be provided as dictionaries in a list and will be applied sequentially:

```python
sort_spec = [
    {'model': 'Foo', 'field': 'name', 'direction': 'asc'},
    {'model': 'Bar', 'field': 'id', 'direction': 'desc'},
    # ...
]
```

Where `field` is the name of the field that will be sorted using the provided `direction`.

The `model` key is optional if the original query being sorted only applies to one model.

## Running tests

The default configuration uses **[Neo4j](https://www.neo4j.com/)** to run the tests, with the following URIs:

```shell
bolt://localhost:7687
```

A test graph will be created, used during the tests and destroyed afterwards.

Start support container:

```shell
$ make container
```

```shell
$ pip install -U --editable ".[dev,mysql,postgresql]"
$ # using default settings
$ make test
$ make coverage
```

## Neo4j support

The following Neo4j versions are supported: `5.x`.

## Changelog

## License

MIT. See [LICENSE](https://github.com/foxalfabravo/neo4j-filters/blob/master/LICENSE) for details.
