# Power BI build guide: MapleCart Revenue & Retention

Step-by-step instructions for building `maplecart_revenue_retention.pbix` from the CSV exports in
this folder. You need Power BI Desktop (free, Windows). Budget 2 to 3 hours.

The data is already modelled as a star schema, so this guide only covers loading, relating, adding
measures and laying out the pages.

## 1. Get the data

The committed CSVs are enough, so you don't need to run the pipeline. To rebuild them from scratch,
run `make setup`, `make run` and `make export`.

In Power BI Desktop: **Home → Get data → Text/CSV**, then load each file below. Keep the query
name the same as the file name.

| File | Table type |
|---|---|
| `data/star/fact_order_items.csv` | Fact, one row per order line |
| `data/star/fact_orders.csv` | Fact, one row per order |
| `data/star/dim_customer.csv` | Dimension |
| `data/star/dim_date.csv` | Dimension (date table) |
| `data/star/dim_product.csv` | Dimension |
| `data/star/dim_product_category.csv` | Dimension (snowflaked from `dim_product`) |
| `data/star/dim_seller.csv` | Dimension |
| `data/star/dim_payment_type.csv` | Dimension |
| `data/kpi/cohort_retention.csv` | Pre-computed cohort matrix. Rename the query to `cohort_retention` |

## 2. Check the data types (Power Query)

Open **Transform data** and set:

- All `*_key` columns, `line_no`, `quantity`, `units`, `delivery_days`, `review_score`,
  `customer_order_number`: **Whole number**
- Money columns (`*_amount`, `*_price`, `*_value`, `*_total`, `net_revenue`, `net_cost`,
  `unit_cost`): **Fixed decimal number**
- `full_date`, `month_start`, `week_start`, `first_order_date`, `cohort_month`,
  `estimated_delivery_date`, `delivered_date`: **Date**
- `order_purchase_ts`: **Date/Time**
- `is_*` and `has_return`: **True/False**

Then click **Close & Apply**.

## 3. Mark the date table

Select `dim_date` → **Table tools → Mark as date table** → choose `full_date`.

## 4. Relationships (Model view)

Delete any relationships Power BI auto-detected, then create these. All are many-to-one with
single-direction filtering, pointing from the dimension to the fact.

| From (many side) | To (one side) |
|---|---|
| `fact_order_items[order_id]` | `fact_orders[order_id]` |
| `fact_order_items[product_key]` | `dim_product[product_key]` |
| `fact_order_items[seller_key]` | `dim_seller[seller_key]` |
| `fact_orders[customer_key]` | `dim_customer[customer_key]` |
| `fact_orders[order_date_key]` | `dim_date[date_key]` |
| `fact_orders[payment_type_key]` | `dim_payment_type[payment_type_key]` |
| `dim_product[category_key]` | `dim_product_category[category_key]` |

`fact_order_items` reaches dates and customers through `fact_orders`. That keeps a single filter
path, with no ambiguous relationships. Leave `cohort_retention` unrelated: it is a finished
matrix.

Hide every `*_key` column from report view (right-click → **Hide in report view**).

## 5. Theme

**View → Themes → Browse for themes** → pick `maplecart_theme.json` in this folder.

## 6. Measures

**Home → Enter data** → name the table `_Measures` → **Load**. Then select it and create every
measure in `../measures.md` (**New measure**, paste the DAX, set the format). Once it has
measures, delete the default `Column1`.

## 7. Pages

Every page gets a slicer on `dim_date[year]` at the top right, and a text box at the bottom:
*"Synthetic data for a portfolio project. MapleCart is a fictional company."*

### Page 1: Executive Overview

- **Cards (top row):** Total Revenue, Orders, AOV, Active Customers, Revenue YoY %
- **Line chart:** X = `dim_date[month_start]`, Y = Total Revenue. Title: "Revenue peaks in December and on Black Friday weekend"
- **Clustered bar:** Y = `dim_product_category[category_name]`, X = Total Revenue, sorted descending
- **Donut:** Legend = `dim_payment_type[payment_type_name]`, Values = Orders

### Page 2: Customer Retention

- **Cards:** Repeat Customer Rate, Repeat Customer Revenue %, New Customers
- **Matrix (cohort heatmap):** Rows = `cohort_retention[cohort_month]`, Columns =
  `cohort_retention[months_since_first]`, Values = Cohort Retention %. Format → Cell elements →
  Background color → Gradient, from white to navy. Title: "About 1 in 12 customers buy again the month after their first order"
- **Stacked column:** X = `dim_date[month_start]`, Y = Orders, Legend = a new calculated column
  `fact_orders[order_type] = IF ( fact_orders[customer_order_number] = 1, "First order", "Repeat order" )`

### Page 3: Operations

- **Bar:** Y = `dim_customer[province]`, X = Avg Delivery Days, sorted descending. Title: "Remote regions wait 3x longer for deliveries"
- **Table:** province, Avg Delivery Days, Late Delivery %, Avg Review Score, with conditional formatting on Late Delivery %
- **Clustered column:** X = `fact_orders[is_late]`, Y = Avg Review Score. Title: "Late deliveries cost more than a star in reviews"
- **Bar:** Y = `dim_product_category[category_name]`, X = Return Rate %. Title: "Lighting is returned 4x as often as other categories"

Write titles that state the finding, and check that the numbers in your titles match what the
visual shows.

## 8. Check the numbers

Compare the cards against the KPI CSVs, as listed at the end of `measures.md`. They should match
to the cent.

## 9. Save and publish

1. Save as `dashboards/powerbi/maplecart_revenue_retention.pbix`.
2. **File → Export → Export to PDF** → save as `dashboards/powerbi/maplecart_revenue_retention.pdf`.
3. Take a screenshot of each page (1600 px wide) and save it in `docs/images/` as
   `powerbi_overview.png`, `powerbi_retention.png` and `powerbi_operations.png`.
4. In `README.md`, swap the Streamlit screenshots for the Power BI ones, and tick the box in the
   "Power BI report" section.
5. Optional: **Publish → Publish to web** (needs a Power BI account), then add the link to the README.
