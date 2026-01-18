from collections import namedtuple
import pytest
from neo4j_filters.exceptions import InvalidPage
from neo4j_filters.pagination import apply_pagination

Pagination = namedtuple(
    "Pagination", ["page_number", "page_size", "num_pages", "total_results"]
)


class TestWrongPagination(object):

    @pytest.mark.parametrize(
        "page_number, page_size",
        [
            (-2, None),
            (-2, 0),
            (-2, 1),
            (-2, 2),
            (-1, None),
            (-1, 0),
            (-1, 1),
            (-1, 2),
            (0, None),
            (0, 0),
            (0, 1),
            (-0, 2),
        ],
    )
    def test_wrong_page_number(self, page_number, page_size):
        with pytest.raises(InvalidPage) as err:
            apply_pagination(page_number, page_size)

        expected_error = "Page number should be positive: {}".format(page_number)
        assert str(err.value) == expected_error

    @pytest.mark.parametrize(
        "page_number, page_size",
        [
            (None, -2),
            (1, -2),
            (2, -2),
            (None, -1),
            (1, -1),
            (2, -1),
        ],
    )
    def test_wrong_page_size(self, page_number, page_size):
        with pytest.raises(InvalidPage) as err:
            apply_pagination(page_number, page_size)

        expected_error = "Page size should not be negative: {}".format(page_size)
        assert str(err.value) == expected_error


class TestPaginationCalculations(object):

    def test_no_pagination_info_provided(self):
        page_size = None
        page_number = None
        total_results = 8

        pagination_data, pagination = apply_pagination(
            page_number, page_size, total_results
        )

        assert pagination_data == {"skip": 0, "limit": None}
        assert (
            Pagination(page_number=1, page_size=None, num_pages=None, total_results=8)
            == pagination
        )

    def test_page_size_provided(self):
        page_size = 2
        page_number = None
        total_results = 8

        pagination_data, pagination = apply_pagination(
            page_number, page_size, total_results
        )

        assert pagination_data == {"skip": 0, "limit": 2}
        assert (
            Pagination(page_number=1, page_size=2, num_pages=4, total_results=8)
            == pagination
        )

    def test_page_number_and_page_size_provided(self):
        page_size = 2
        page_number = 3
        total_results = 8

        pagination_data, pagination = apply_pagination(
            page_number, page_size, total_results
        )

        assert pagination_data == {"skip": 4, "limit": 2}
        assert (
            Pagination(page_number=3, page_size=2, num_pages=4, total_results=8)
            == pagination
        )

    def test_get_individual_record(self):
        page_size = 1
        page_number = 5
        total_results = 8

        pagination_data, pagination = apply_pagination(
            page_number, page_size, total_results
        )

        assert pagination_data == {"skip": 4, "limit": 1}
        assert (
            Pagination(page_number=5, page_size=1, num_pages=8, total_results=8)
            == pagination
        )

    def test_last_complete_page(self):
        page_size = 2
        page_number = 4
        total_results = 8

        pagination_data, pagination = apply_pagination(
            page_number, page_size, total_results
        )

        assert pagination_data == {"skip": 6, "limit": 2}
        assert (
            Pagination(page_number=4, page_size=2, num_pages=4, total_results=8)
            == pagination
        )

    def test_last_incomplete_page(self):
        page_size = 5
        page_number = 2
        total_results = 8

        pagination_data, pagination = apply_pagination(
            page_number, page_size, total_results
        )

        assert pagination_data == {"skip": 5, "limit": 5}
        assert (
            Pagination(page_number=2, page_size=5, num_pages=2, total_results=8)
            == pagination
        )
