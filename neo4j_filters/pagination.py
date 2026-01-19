"""
Logic for calculating Cypher SKIP and LIMIT values.
"""
import math
from collections import namedtuple

from .exceptions import InvalidPage

Pagination = namedtuple(
    "Pagination", ["page_number", "page_size", "num_pages", "total_results"]
)
"""
Named tuple for pagination results.
Contains: page_number, page_size, num_pages, total_results.
"""


def apply_pagination(page_number=None, page_size=None, total_results=None):
    """
    Calculate pagination values (SKIP/LIMIT) and metadata for Cypher.

    :param page_number:
        Page to be returned (starts and defaults to 1).

    :param page_size:
        Maximum number of results to be returned in the page.

    :param total_results:
        Total results (optional). If provided, num_pages will be calculated.

    :returns:
        A 2-tuple with a dictionary containing 'skip' and 'limit', and
        a Pagination namedtuple.
    """
    # Page number defaults to 1
    if page_number is None:
        page_number = 1

    if page_number < 1:
        raise InvalidPage(f"Page number should be positive: {page_number}")

    if page_size is not None and page_size < 0:
        raise InvalidPage(f"Page size should not be negative: {page_size}")

    skip = (page_number - 1) * page_size if page_size is not None else 0
    limit = page_size

    num_pages = None
    if total_results is not None and page_size is not None and page_size > 0:
        num_pages = math.ceil(float(total_results) / float(page_size))

    return {"skip": skip, "limit": limit}, Pagination(
        page_number, page_size, num_pages, total_results
    )
