Feature: Tracking reading progress
    Background:
        Given a book with 30 pages

    Scenario: Reading in two sittings
        When I read 5 pages
        And I read 10 pages
        Then 15 pages remain

    Scenario: Finishing the book
        When I read 30 pages
        Then the book is finished
