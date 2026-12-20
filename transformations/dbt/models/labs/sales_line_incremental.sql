{{ config(materialized='incremental', incremental_strategy='merge', unique_key='order_line_id', on_schema_change='fail', enabled=var('incremental_lab', false)) }}
SELECT order_line_id, order_id, product_id, order_date, order_status, line_amount
FROM {{ ref('stg_order_lines') }}
