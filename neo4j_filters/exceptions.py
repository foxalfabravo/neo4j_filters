class BadFilterFormat(Exception):
    """Exception raised when a filter specification has an invalid format."""
    pass


class BadSortFormat(Exception):
    """Exception raised when a sort specification has an invalid format."""
    pass


class BadLoadFormat(Exception):
    """Exception raised when a load specification has an invalid format."""
    pass


class BadSpec(Exception):
    """Exception raised when a specification (filter, sort, etc.) is ambiguous or invalid."""
    pass


class FieldNotFound(Exception):
    """Exception raised when a field specified in a query is not found."""
    pass


class BadQuery(Exception):
    """Exception raised when the query context is invalid or empty."""
    pass


class InvalidPage(Exception):
    """Exception raised when an invalid page number or size is provided."""
    pass
