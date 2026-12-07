import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import duckdb
    import polars as pl
    return duckdb, mo, pl


@app.cell
def _(mo):
    mo.md(r"""
    ##Building the Shelf Scout Database

    This notebook builds `db/database.duckdb` from the files in `db/data/`.
    Run it with `uv run python db/build.py`.
    """)
    return


@app.cell
def _(mo):
    database = mo.notebook_dir() / "database.duckdb"
    return (database,)


@app.cell
def _(mo):
    mo.md(r"""
    ##The Tables

    `books` holds one row per book per genre: the same book can show up twice
    if Open Library tagged it under two subjects, so its key is
    `(book_key, subject)`, not `book_key` alone.

    `book_authors` holds one row per author credited on a book. A book with
    two authors has two rows here, both sharing the same `book_key`.
    """)
    return


@app.cell
def _(mo):
    _df = mo.sql(
        f"""
        DROP TABLE IF EXISTS book_authors;
        DROP TABLE IF EXISTS books;

        CREATE TABLE books (
            book_key             VARCHAR NOT NULL,
            title                VARCHAR NOT NULL,
            subject              VARCHAR NOT NULL,
            first_publish_year   INTEGER,
            edition_count        INTEGER,
            cover_id             VARCHAR,
            PRIMARY KEY (book_key, subject)
        );

        CREATE TABLE book_authors (
            book_key      VARCHAR NOT NULL,
            author_name   VARCHAR,
            author_key    VARCHAR
        );
        """
    )
    return


@app.cell
def _(mo):
    mo.md(r"""
    ##The Data

    Data is fetched by `fetch_books.py` from the Open Library Subjects API
    and loaded from `db/data/`.
    """)
    return


@app.cell
def _(duckdb, mo, pl):
    _data_dir = mo.notebook_dir() / "data"

    _books = pl.read_csv(_data_dir / "books.csv")
    _book_authors = pl.read_csv(_data_dir / "book_authors.csv")

    duckdb.register("_books_view", _books)
    duckdb.register("_book_authors_view", _book_authors)

    duckdb.sql("DELETE FROM book_authors")
    duckdb.sql("DELETE FROM books")

    duckdb.sql("INSERT INTO books SELECT * FROM _books_view")
    duckdb.sql("INSERT INTO book_authors SELECT * FROM _book_authors_view")

    print("loaded books:", len(_books))
    print("loaded book_authors:", len(_book_authors))

    _repeated = (
        _books.group_by("book_key")
        .len()
        .filter(pl.col("len") > 1)
    )
    print(f"book_keys tagged under more than one genre: {len(_repeated)}")

    _no_cover = _books.filter(pl.col("cover_id").is_null())
    print(f"books with no cover_id: {len(_no_cover)}")
    return


@app.cell
def _(database, duckdb):
    _file_path = str(database)

    duckdb.query(f"ATTACH '{_file_path}' AS filedb")
    duckdb.query("USE filedb")

    duckdb.query("DROP TABLE IF EXISTS book_authors")
    duckdb.query("DROP TABLE IF EXISTS books")

    duckdb.query("""
        CREATE TABLE books (
            book_key             VARCHAR NOT NULL,
            title                VARCHAR NOT NULL,
            subject              VARCHAR NOT NULL,
            first_publish_year   INTEGER,
            edition_count        INTEGER,
            cover_id             VARCHAR,
            PRIMARY KEY (book_key, subject)
        )
    """)

    duckdb.query("""
        CREATE TABLE book_authors (
            book_key      VARCHAR NOT NULL,
            author_name   VARCHAR,
            author_key    VARCHAR
        )
    """)

    # load in an order that respects the schema above; "memory" is the name
    # duckdb gives the notebook's original in-memory database
    duckdb.query("INSERT INTO books SELECT * FROM memory.books")
    duckdb.query("INSERT INTO book_authors SELECT * FROM memory.book_authors")

    duckdb.query("USE memory")
    duckdb.query("DETACH filedb")
    print("wrote tables to", _file_path)
    return


@app.cell
def _(mo):
    mo.md(r"""##Row Counts""")
    return


@app.cell
def _(mo):
    _df = mo.sql(
        f"""
        SELECT 'books' AS table_name, COUNT(*) AS num_rows FROM books
        UNION ALL SELECT 'book_authors', COUNT(*) FROM book_authors
        ORDER BY table_name
        """
    )
    return


@app.cell
def _(mo):
    mo.md(r"""##A Join: Books With Their Authors""")
    return


@app.cell
def _(mo):
    _df = mo.sql(
        f"""
        SELECT b.title, b.subject, b.first_publish_year, a.author_name
        FROM books b
        JOIN book_authors a ON a.book_key = b.book_key
        ORDER BY b.first_publish_year DESC
        LIMIT 10
        """
    )
    return


if __name__ == "__main__":
    app.run()
