from __future__ import annotations


class Book:
    def __init__(self, pages: int) -> None:
        self.pages_left = pages

    def read(self, pages: int) -> None:
        self.pages_left = max(0, self.pages_left - pages)
