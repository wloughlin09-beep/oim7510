import marimo

__generated_with = "0.26.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import os
    import marimo as mo
    from dotenv import load_dotenv

    load_dotenv()

    # Only print which keys exist, never their values
    _env_keys = [k for k in os.environ.keys() if "KEY" in k.upper() or "OPENROUTER" in k.upper()]
    print(_env_keys)
    return (mo,)


@app.cell
def _(mo):
    mo.md(r"""
    # Shelf Scout

    Type what you're looking to stock, in plain English. For example:
    *"something atmospheric from the 1800s with lots of editions"* or
    *"a popular mystery series"*.
    """)


@app.cell
def _():
    import duckdb
    import requests
    import json
    import polars as pl
    import altair as alt

    return (duckdb,)


@app.cell
def _(duckdb, mo):
    db_path = str(mo.notebook_dir() / "db" / "database.duckdb")
    con = duckdb.connect(db_path, read_only=True)

    valid_subjects = ["mystery", "science_fiction", "fantasy", "romance", "history", "business", "biography"]


if __name__ == "__main__":
    app.run()
