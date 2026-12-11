# How to explain this project

Notes for Raisa. Keep it to about two minutes, and lead with the business question, not the tools.

- **Problem.** An online store's orders sit in raw exports, so nobody can answer three questions:
  where does revenue come from, do customers come back, and does slow delivery hurt us? This is
  the kind of client analytics work I do at Kolom.AI, rebuilt here on synthetic data for a
  fictional store called MapleCart.

- **Approach.** I generate realistic data with a seeded Python script, then bulk-load it into a
  typed PostgreSQL staging layer. From there, SQL transforms build a star schema: two fact tables
  (order lines and orders) and dimensions for customer, product, category, seller, payment type
  and date. KPI views sit on top. Power BI and a Streamlit dashboard both read the same exported
  tables, so the numbers agree.

- **Key decision.** I modelled the customer as a person, not an account. Some shoppers had two
  accounts with the same email in a different case. Counting accounts would have overstated
  customers and understated repeat buying. I matched them on the cleaned email, and kept names
  and emails out of the reporting layer. I also wrote the revenue rules down once (net of
  cancellations and returns, no freight or tax) and used the same rules in SQL and DAX.

- **Result.** 24% of customers are repeat buyers and bring 47% of revenue: $577 per repeat
  customer against $207 for a one-time buyer. Late deliveries average 2.75 stars against 4.16
  on time, and remote regions wait three times longer. Lighting is returned four times as often
  as anything else. Each finding points to an action: invest in retention, renegotiate remote
  shipping, check Lighting quality. 63 automated tests, including reconciliation to the cent, run
  in CI on every push.

- **What I'd improve.** Move the SQL transforms to dbt for lineage and documentation. Add
  incremental loads instead of full rebuilds. Track customer acquisition cost, to compare
  lifetime value with what each customer cost to win (that's covered in my marketing
  attribution project).
