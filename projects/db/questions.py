import marimo

__generated_with = "0.24.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import duckdb
    import polars as pl

    return duckdb, mo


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
def _():
    as_of = "2026-09-30"
    as_of
    return (as_of,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Checking Part A

    - Products priced below cost: 2 rows (PR003 Cappuccino, PR016 Avocado Toast) — matches.
    - Payments with method "voucher": 2 rows (PM000011, PM000501) — matches.
    - The database refuses an `order_lines` row with `quantity = 0`, shown in `build.py`'s "A Row It Refuses" — matches the schema's CHECK constraint.
    - Products never ordered: 2 — matches.
    - Options never used: 1 — matches.
    - -No mistake found in Part A. Nothing changed in `build.py` or the data.
    """)
    return


@app.cell
def _(ask):
    unordered_products = ask("""
        SELECT COUNT(*) AS products_never_ordered
        FROM products
        WHERE product_id NOT IN (SELECT product_id FROM order_lines)
    """)
    unused_options = ask("""
        SELECT COUNT(*) AS options_never_used
        FROM options
        WHERE option_id NOT IN (SELECT option_id FROM line_options)
    """)
    unordered_products, unused_options
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ##Question 1

    What were the three best-selling products last month, by units.
    """)
    return


@app.cell
def _(as_of, ask):
    best_sellers = ask(f"""
        SELECT
            p.product_id,
            p.product_name,
            SUM(ol.quantity) AS units_sold
        FROM order_lines ol
        JOIN orders o ON o.order_id = ol.order_id
        JOIN products p ON p.product_id = ol.product_id
        WHERE o.order_datetime >= DATE_TRUNC('month', DATE '{as_of}') - INTERVAL 1 MONTH
          AND o.order_datetime < DATE_TRUNC('month', DATE '{as_of}')
        GROUP BY p.product_id, p.product_name
        ORDER BY units_sold DESC
        LIMIT 3
    """)
    best_sellers
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The best selling products in August 2026 were the Americano which sold 36 units, the Mocha selling 32 units and Drip Coffee which sold 31 units.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ##Question 2

    Which menu categories are bringing in the highest revenue and profit margin once add-on options are included?
    """)
    return


@app.cell
def _(ask):
    category_margin = ask("""
        WITH combined AS (
            SELECT
                p.category AS category,
                ol.quantity * ol.unit_price AS revenue,
                ol.quantity * p.cost AS cost
            FROM order_lines ol
            JOIN products p ON p.product_id = ol.product_id

            UNION ALL

            SELECT
                p.category AS category,
                lo.unit_price AS revenue,
                opt.cost AS cost
            FROM line_options lo
            JOIN options opt ON opt.option_id = lo.option_id
            JOIN order_lines ol ON ol.order_line_id = lo.order_line_id
            JOIN products p ON p.product_id = ol.product_id
        )
        SELECT
            category,
            ROUND(SUM(revenue), 2) AS revenue,
            ROUND(SUM(cost), 2) AS cost,
            ROUND(SUM(revenue) - SUM(cost), 2) AS margin
        FROM combined
        GROUP BY category
        ORDER BY revenue DESC
    """)
    category_margin
    return (category_margin,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Coffee has both the highest revenue (5,997) and profit margin (3,119) with food coming in second for both parameters.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ##Question 3

    Who are highest value members, and how much have they spent in total?
    """)
    return


@app.cell
def _(ask):
    member_spend = ask("""
        WITH member_lines AS (
            SELECT
                m.member_id,
                m.first_name,
                o.order_id,
                ol.quantity * ol.unit_price AS line_amount
            FROM members m
            JOIN orders o ON o.member_id = m.member_id
            JOIN order_lines ol ON ol.order_id = o.order_id
        ),
        member_options AS (
            SELECT
                m.member_id,
                lo.unit_price AS line_amount
            FROM members m
            JOIN orders o ON o.member_id = m.member_id
            JOIN order_lines ol ON ol.order_id = o.order_id
            JOIN line_options lo ON lo.order_line_id = ol.order_line_id
        ),
        combined AS (
            SELECT member_id, first_name, order_id, line_amount FROM member_lines
            UNION ALL
            SELECT member_id, NULL AS first_name, NULL AS order_id, line_amount FROM member_options
        ),
        member_totals AS (
            SELECT
                member_id,
                MAX(first_name) AS first_name,
                COUNT(DISTINCT order_id) AS num_orders,
                SUM(line_amount) AS total_spent
            FROM combined
            GROUP BY member_id
        )
        SELECT
            member_id,
            first_name,
            num_orders,
            ROUND(total_spent, 2) AS total_spent,
            ROUND(total_spent / num_orders, 2) AS average_order
        FROM member_totals
        WHERE total_spent > (SELECT AVG(total_spent) FROM member_totals)
        ORDER BY total_spent DESC
    """)
    member_spend
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Chloe was the member who spent the most, placing 20 orders with a total of 265.31 spent. Overall 27 members have spent above the average member's total and are considered our most valuable members.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Question 4

    Do every order's payments add up to what was ordered?
    """)
    return


@app.cell
def _(ask):
    payment_mismatches = ask("""
        WITH line_totals AS (
            SELECT order_id, SUM(quantity * unit_price) AS lines_total
            FROM order_lines
            GROUP BY order_id
        ),
        option_totals AS (
            SELECT ol.order_id, SUM(lo.unit_price) AS options_total
            FROM order_lines ol
            JOIN line_options lo ON lo.order_line_id = ol.order_line_id
            GROUP BY ol.order_id
        ),
        order_totals AS (
            SELECT
                lt.order_id,
                lt.lines_total + COALESCE(ot.options_total, 0) AS order_total
            FROM line_totals lt
            LEFT JOIN option_totals ot ON ot.order_id = lt.order_id
        ),
        payment_totals AS (
            SELECT order_id, SUM(amount) AS paid_total
            FROM payments
            GROUP BY order_id
        )
        SELECT
            o.order_id,
            ROUND(ot.order_total, 2) AS order_total,
            ROUND(COALESCE(pt.paid_total, 0), 2) AS paid_total,
            ROUND(ot.order_total - COALESCE(pt.paid_total, 0), 2) AS difference
        FROM orders o
        JOIN order_totals ot ON ot.order_id = o.order_id
        LEFT JOIN payment_totals pt ON pt.order_id = o.order_id
        WHERE ROUND(ot.order_total, 2) != ROUND(COALESCE(pt.paid_total, 0), 2)
        ORDER BY difference DESC
    """)
    payment_mismatches
    payment_mismatches
    return (payment_mismatches,)


@app.cell
def _(payment_mismatches):
    payment_mismatches["difference"].value_counts()
    return


@app.cell
def _(ask):
    sign_check = ask("""
        WITH line_totals AS (
            SELECT order_id, SUM(quantity * unit_price) AS lines_total
            FROM order_lines
            GROUP BY order_id
        ),
        option_totals AS (
            SELECT ol.order_id, SUM(lo.unit_price) AS options_total
            FROM order_lines ol
            JOIN line_options lo ON lo.order_line_id = ol.order_line_id
            GROUP BY ol.order_id
        ),
        order_totals AS (
            SELECT
                lt.order_id,
                lt.lines_total + COALESCE(ot.options_total, 0) AS order_total
            FROM line_totals lt
            LEFT JOIN option_totals ot ON ot.order_id = lt.order_id
        ),
        payment_totals AS (
            SELECT order_id, SUM(amount) AS paid_total
            FROM payments
            GROUP BY order_id
        )
        SELECT
            CASE
                WHEN ROUND(ot.order_total - COALESCE(pt.paid_total, 0), 2) > 0 THEN 'paid less than ordered'
                WHEN ROUND(ot.order_total - COALESCE(pt.paid_total, 0), 2) < 0 THEN 'paid more than ordered'
                ELSE 'matched exactly'
            END AS result,
            COUNT(*) AS num_orders
        FROM orders o
        JOIN order_totals ot ON ot.order_id = o.order_id
        LEFT JOIN payment_totals pt ON pt.order_id = o.order_id
        GROUP BY result
    """)
    sign_check
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    No the order's payments do not add up to what was ordered. Interestingly with further queries it shows that any mismatch is due to the payment being more than the total owed and nothing below what was owed. This suggests that the AI when making the data added in voluntary tips despite not being explicitly instructed to include tips in the dataset generation. I'm going to keep the data generation as is since it adds a sense or realism to the data and creates an interesting challenge for data validation that I did not anticipate.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ##Question 5

    Do we have any members who have never placed an order?
    """)
    return


@app.cell
def _(ask):
    members_never_ordered = ask("""
        SELECT m.member_id, m.first_name, m.join_date
        FROM members m
        WHERE m.member_id NOT IN (
            SELECT member_id FROM orders WHERE member_id IS NOT NULL
        )
        ORDER BY m.join_date
    """)
    members_never_ordered
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Yes there are 6 members who have joined over the year who have never placed an order. The business should follow up via email to encourage them to make a purchase, potentially with a discount.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ##Question 6

    What percentage of orders each month were paid for with points?
    """)
    return


@app.cell
def _(ask):
    points_share_by_month = ask("""
        WITH order_months AS (
            SELECT
                order_id,
                DATE_TRUNC('month', order_datetime) AS order_month
            FROM orders
        ),
        points_orders AS (
            SELECT DISTINCT order_id
            FROM payments
            WHERE method = 'points'
        )
        SELECT
            om.order_month,
            COUNT(*) AS total_orders,
            COUNT(po.order_id) AS orders_with_points,
            ROUND(100.0 * COUNT(po.order_id) / COUNT(*), 1) AS pct_with_points
        FROM order_months om
        LEFT JOIN points_orders po ON po.order_id = om.order_id
        GROUP BY om.order_month
        ORDER BY om.order_month
    """)
    points_share_by_month
    return (points_share_by_month,)


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    On a monthly basis around a quarter of the orders placed are paid for at least partially with points, indicating that there is a good amount of customer engagement with the points program.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ##Question 7

    What products, on the menu or not, have not sold in the last 60 days?
    """)
    return


@app.cell
def _(as_of, ask):
    unsold_60_days = ask(f"""
        SELECT
            p.product_id,
            p.product_name,
            p.category,
            p.available_today
        FROM products p
        WHERE p.product_id NOT IN (
            SELECT ol.product_id
            FROM order_lines ol
            JOIN orders o ON o.order_id = ol.order_id
            WHERE o.order_datetime >= DATE '{as_of}' - INTERVAL 59 DAY
              AND o.order_datetime < DATE '{as_of}' + INTERVAL 1 DAY
        )
        ORDER BY p.available_today, p.product_name
    """)
    unsold_60_days
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    Two items both available on the menu today, Hot Chocolate and Iced Tea have not been ordered in the past 60 days.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ##Question 8

    For the top-selling add-on options by revenue, which product are they most often added to?
    """)
    return


@app.cell
def _(ask):
    top_option_pairings = ask("""
        WITH option_revenue AS (
            SELECT o.option_id, o.option_name, SUM(lo.unit_price) AS revenue
            FROM options o
            JOIN line_options lo ON lo.option_id = o.option_id
            GROUP BY o.option_id, o.option_name
        ),
        pair_counts AS (
            SELECT lo.option_id, ol.product_id, COUNT(*) AS times_used
            FROM line_options lo
            JOIN order_lines ol ON ol.order_line_id = lo.order_line_id
            GROUP BY lo.option_id, ol.product_id
        ),
        top_product_per_option AS (
            SELECT pc.option_id, pc.product_id, pc.times_used
            FROM pair_counts pc
            WHERE pc.times_used = (
                SELECT MAX(pc2.times_used)
                FROM pair_counts pc2
                WHERE pc2.option_id = pc.option_id
            )
        )
        SELECT
            orv.option_id,
            orv.option_name,
            ROUND(orv.revenue, 2) AS revenue,
            p.product_id,
            p.product_name,
            tp.times_used
        FROM option_revenue orv
        JOIN top_product_per_option tp ON tp.option_id = orv.option_id
        JOIN products p ON p.product_id = tp.product_id
        ORDER BY orv.revenue DESC
        LIMIT 3
    """)
    top_option_pairings
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    The top options by revenue are Extra Shot, Oat Milk and Almond Milk. However the items they are paired with largely do not make sense, this is likely an artifact from the generation of the data by the AI. I should have specified that the add on options were for coffee orders only to make it more realistic.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ##How I Know These Numbers Are Right
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Check 1, monthly order counts should equal the total orders
    """)
    return


@app.cell
def _(ask):
    total_orders_check = ask("SELECT COUNT(*) AS total_orders_overall FROM orders")
    total_orders_check
    return


@app.cell
def _(points_share_by_month):
    monthly_sum_check = points_share_by_month["total_orders"].sum()
    monthly_sum_check
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ###Check 2 category totals should add to the revenue total overall
    """)
    return


@app.cell
def _(ask):
    grand_revenue_check = ask("""
        SELECT ROUND(
            (SELECT SUM(quantity * unit_price) FROM order_lines)
            + (SELECT SUM(unit_price) FROM line_options)
        , 2) AS grand_total_revenue
    """)
    grand_revenue_check
    return


@app.cell
def _(category_margin):
    category_sum_check = category_margin["revenue"].sum()
    category_sum_check
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ##Working With the Agent
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    As pointed out in Question 4 there was a serious mismatch between the AI's initial output and what was expected from the data.

    The first piece of code written by the AI  summed the order_lines as the orders total and compared that to the total of payments. It ran clean and generated a result but that result was almost 3/4th of the orders flagging a difference between the order total and the payment total.

    I noticed that the AI did not initially include line_options in the count which i corrected which brought the total down to just under 600 which was still too high. I then worked with my AI agent to come up with a few tests to see what what happening with the data. It generated a cell that split up the payments into 3 categories, paid more, less, or exact and only more or exact returned. This indicated to me that the initial data that the AI created included tip amounts despite the fact that was not an explicit instruction.

    I decided to keep the data generation as is since it is an interesting quirk of the data, if I had more time I would perhaps go back and instruct the AI to designate a Tips bucket for any overpayments which might have interesting correlation to what member tips the most.
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Reading It Back

    **The question:** Every order's payments checked against its total, and a list of the orders where they do not match.

    **My prediction I think Joining the tables orders order_lines and payments before they are grouped will produce around 3,250 rows. Because if we look at the total rows between order_lines (2495) and the rows in payments (1262) I would expect each order line to match with each payment and then be grouped out by order number. So with 1000 orders to estimate I reduce the numbers by the order estimate (1000) (2.5x1.3) = 3.25 so around 3200 rows total.
    """)
    return


@app.cell
def _(ask):
    reading_it_back_count = ask("""
        SELECT COUNT(*) AS joined_row_count
        FROM orders o
        JOIN order_lines ol ON ol.order_id = o.order_id
        JOIN payments p ON p.order_id = o.order_id
    """)
    reading_it_back_count
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    running the bare joins gives 3,208 rows which was pretty close to the expected row count. The divergence between estimate and real numbers is to be expected as I was using averages, and the real data would not have the exact average on each order.

    One row of this result is a pairing of a single order line with a single payment that is associated with the same order id. So if an order had 3 order lines and 2 forms of payment we would see 6 rows for that single order in the joined result (3 order lines × 2 payments).
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ##Going Further
    """)
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    I wanted to create a dropdown menu where key information such as the top selling items, revenue by category, payment methods etc. With more time and a lot more knowledge on formatting one could create a larger dashboard with the information the buisness would find most valuable. I've tried the three charts mentioned above but with the dummy AI generated data, the differences between months is minimal. For a more realistic picture I would want to use real transaction data preferably from an API.
    """)
    return


@app.cell
def _():
    import altair as alt

    return (alt,)


@app.cell
def _(ask):
    available_months = ask("""
        SELECT DISTINCT DATE_TRUNC('month', order_datetime) AS month
        FROM orders
        ORDER BY month
    """)
    available_months
    return (available_months,)


@app.cell
def _(available_months, mo):
    month_labels = {m.strftime("%m/%d/%Y"): str(m.date()) for m in available_months["month"]}
    month_picker = mo.ui.dropdown(options=month_labels, value=list(month_labels.keys())[-1], label="Pick a month")
    month_picker
    return (month_picker,)


@app.cell
def _(ask, month_picker):
    category_revenue_by_month = ask(f"""
        WITH combined AS (
            SELECT
                p.category AS category,
                ol.quantity * ol.unit_price AS revenue
            FROM order_lines ol
            JOIN orders o ON o.order_id = ol.order_id
            JOIN products p ON p.product_id = ol.product_id
            WHERE DATE_TRUNC('month', o.order_datetime) = DATE '{month_picker.value}'

            UNION ALL

            SELECT
                p.category AS category,
                lo.unit_price AS revenue
            FROM line_options lo
            JOIN order_lines ol ON ol.order_line_id = lo.order_line_id
            JOIN orders o ON o.order_id = ol.order_id
            JOIN products p ON p.product_id = ol.product_id
            WHERE DATE_TRUNC('month', o.order_datetime) = DATE '{month_picker.value}'
        )
        SELECT category, CAST(ROUND(SUM(revenue), 2) AS DOUBLE) AS revenue
        FROM combined
        GROUP BY category
        ORDER BY revenue DESC
    """)
    category_revenue_by_month
    return (category_revenue_by_month,)


@app.cell
def _(alt, category_revenue_by_month, month_picker):
    category_chart = alt.Chart(category_revenue_by_month).mark_bar().encode(
        x=alt.X("category", title="Menu category", sort="-y"),
        y=alt.Y("revenue", title="Revenue ($)"),
        tooltip=["category", "revenue"]
    ).properties(
        title=f"Revenue by category — {month_picker.value}",
        width=400,
        height=300
    )
    category_chart
    return


@app.cell
def _(ask, month_picker):
    product_units_by_month = ask(f"""
        SELECT
            p.product_name,
            CAST(SUM(ol.quantity) AS DOUBLE) AS units_sold
        FROM order_lines ol
        JOIN orders o ON o.order_id = ol.order_id
        JOIN products p ON p.product_id = ol.product_id
        WHERE DATE_TRUNC('month', o.order_datetime) = DATE '{month_picker.value}'
        GROUP BY p.product_name
        ORDER BY units_sold DESC
        LIMIT 10
    """)
    product_units_by_month
    return (product_units_by_month,)


@app.cell
def _(alt, month_picker, product_units_by_month):
    product_chart = alt.Chart(product_units_by_month).mark_bar().encode(
        x=alt.X("units_sold", title="Units sold"),
        y=alt.Y("product_name", title="Product", sort="-x"),
        tooltip=["product_name", "units_sold"]
    ).properties(
        title=f"Top 10 products by units sold — {month_picker.value}",
        width=400,
        height=300
    )
    product_chart
    return


@app.cell
def _(ask, month_picker):
    payment_methods_by_month = ask(f"""
        SELECT
            p.method,
            CAST(COUNT(*) AS DOUBLE) AS num_payments
        FROM payments p
        JOIN orders o ON o.order_id = p.order_id
        WHERE DATE_TRUNC('month', o.order_datetime) = DATE '{month_picker.value}'
        GROUP BY p.method
        ORDER BY num_payments DESC
    """)
    payment_methods_by_month
    return (payment_methods_by_month,)


@app.cell
def _(alt, month_picker, payment_methods_by_month):
    payment_method_chart = alt.Chart(payment_methods_by_month).mark_bar().encode(
        x=alt.X("method", title="Payment method", sort="-y"),
        y=alt.Y("num_payments", title="Number of payments"),
        tooltip=["method", "num_payments"]
    ).properties(
        title=f"Payments by method — {month_picker.value}",
        width=400,
        height=300
    )
    payment_method_chart
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ##Time Spent

    This is hard to tell but I would say a minimum of 7 hours outside of class.
    """)
    return


if __name__ == "__main__":
    app.run()
