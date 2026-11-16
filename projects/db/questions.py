import marimo

__generated_with = "0.24.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import duckdb
    import polars as pl

    return duckdb, mo, pl


@app.cell
def _(duckdb, mo):
    database = mo.notebook_dir() / "database.duckdb"

    def ask(sql):
        with duckdb.connect(database, read_only=True) as _con:
            return _con.sql(sql).pl()

    return (ask,)


@app.cell
def _(ask):
    date_range = ask("SELECT MIN(order_datetime) AS earliest, MAX(order_datetime) AS latest FROM orders")
    date_range
    return


@app.cell
def _(pl):
    as_of = pl.date(2026, 9, 30)
    as_of
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Reading It Back

    **The question:** Every order's payments checked against its total, and a list of the orders where they do not match.
    """)
    return


if __name__ == "__main__":
    app.run()
