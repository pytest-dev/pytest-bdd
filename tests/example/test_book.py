from __future__ import annotations

from book import Book

from pytest_bdd import given, parsers, scenarios, then, when

scenarios("book.feature")


@given(parsers.parse("a book with {pages:d} pages"), target_fixture="book")
def new_book(pages: int) -> Book:
    return Book(pages)


@when(parsers.parse("I read {pages:d} pages"))
def read_pages(book: Book, pages: int) -> None:
    book.read(pages)


@then(parsers.parse("{pages:d} pages remain"))
def check_pages_left(book: Book, pages: int) -> None:
    assert book.pages_left == pages


@then("the book is finished")
def check_finished(book: Book) -> None:
    assert book.pages_left == 0
