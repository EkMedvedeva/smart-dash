
# Custom Tools for querying the database

DATABASE_TOOL = {
    "name": "query_database",
    "description": """Query the supply chain database (2015-2018) using Python code. Database is loaded as ROWS (list of Row objects).

DATABASE SCHEMA:
# Dates (Unix timestamps - use datetime to convert)
- order_date, shipping_date

# Financial (cents - divide by 100 for dollars)
- sales, order_profit, order_item_discount, order_item_product_price, product_price

# Customer
- customer_type: int (0=Consumer, 1=Home Office, 2=Corporate)
- customer_id, customer_first_name, customer_last_name, customer_city, customer_state

# Product
- product_name, category_name, category_id, product_status (0=available, 1=not available)

# Delivery
- actual_shipping_days, scheduled_shipping_days
- delivery_status: int (0=Advance, 1=Late, 2=On-time, 3=Canceled)
- late_delivery_risk: int (0=on-time, 1=late)
- shipping_mode: int (0=Standard Class, 1=First Class, 2=Second Class, 3=Same Day)

# Order
- order_id, order_status (0=COMPLETE, 1=PENDING, 2=CLOSED, etc.)
- order_item_quantity, order_destination_city, order_delivery_region

# Store Location (divide by 10000000 for actual coordinates)
- store_latitude, store_longitude: int (multiply by 10000000, divide by 10000000 to get real lat/long)

# Other
- market: int (0=Pacific Asia, 1=USCA, 2=Africa, 3=Europe, 4=LATAM)
- store_department_name

Available functions: datetime, timezone, len, sum, min, max, sorted, round, enumerate, zip""",
    
    "input_schema": {
        "type": "object",
        "properties": {
            "query_description": {
                "type": "string",
                "description": "Brief description of what data you're retrieving"
            },
            "python_code": {
                "type": "string",
                "description": """Python code to execute. Must set result variable with the answer.

CODE PATTERNS:

INLINE PATTERN (ONLY PATTERN - all datetime calls inline):
from datetime import datetime, timezone
filtered = [r for r in ROWS if datetime(2017, 8, 1, tzinfo=timezone.utc).timestamp() <= r.order_date < datetime(2017, 9, 1, tzinfo=timezone.utc).timestamp()]
avg_sales = sum(r.sales for r in filtered) / len(filtered) / 100 if filtered else 0
result = f'Average sales: ${round(avg_sales, 2):,.2f} ({len(filtered)} orders)'

MULTIPLE PERIODS (inline datetime calls):
from datetime import datetime, timezone
y2015 = sum([r.sales for r in ROWS if datetime(2015,11,1,tzinfo=timezone.utc).timestamp() <= r.order_date < datetime(2016,1,1,tzinfo=timezone.utc).timestamp()]) / 100
y2016 = sum([r.sales for r in ROWS if datetime(2016,11,1,tzinfo=timezone.utc).timestamp() <= r.order_date < datetime(2017,1,1,tzinfo=timezone.utc).timestamp()]) / 100
avg = (y2015 + y2016) / 2
result = f"Avg: ${avg:,.0f}"

CRITICAL REQUIREMENTS:
- ALWAYS import datetime and timezone at the top
- Put datetime() calls INLINE in filter expressions (never in separate variables)
- ALWAYS set 'result' variable with final answer
- Handle empty lists
- Keep code simple: maximum 2-3 calculations
- If query gets too complex, skip it and analyze without database query
- Always format monetary results nicely (e.g., $1,234.56)"""
            }
        },
        "required": ["query_description", "python_code"]
    }
}
