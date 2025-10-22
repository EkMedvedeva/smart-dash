from datetime import datetime, timezone, timedelta
from collections import defaultdict, Counter
import pandas as pd
from row_loader import Row
from forecast_loader import load_forecast
from database import ROWS

# Convert Unix timestamps to datetime objects for easier date manipulation
for row in ROWS:
    row.order_date_obj = datetime.fromtimestamp(row.order_date, timezone.utc).replace(tzinfo=None)

# Group data rows by time period
def group_rows_by_period(period_filter, group_period):
    if period_filter is not None:
        start_time_filter, end_time_filter = period_filter
    else:
        start_time_filter = None
        end_time_filter = None
    result = defaultdict(list)
    for row in ROWS:
        if start_time_filter is not None and row.order_date < start_time_filter:
            continue
        if end_time_filter is not None and row.order_date >= end_time_filter:
            continue
        year = row.order_date_obj.year
        month = row.order_date_obj.month
        if group_period == 'month':
            key = (year, month)
        elif group_period == 'day':
            day = row.order_date_obj.day
            key = (year, month, day)
        result[key].append(row)
    return result

# Return the next time period based on the grouping mode
def get_next_group_period(group_time, group_period):
    if group_period == 'day':
        return group_time + timedelta(days=1)
    if group_period == 'month':
        if group_time.month == 12:
            return datetime(group_time.year + 1, 1, 1)
        else:
            return datetime(group_time.year, group_time.month + 1, 1)

# Generate all labels between the given start and end time
def get_labels(period_filter, group_period):
    start = datetime.utcfromtimestamp(period_filter[0])
    end = datetime.utcfromtimestamp(period_filter[1])
    labels = []
    label_lookup = {}
    current = start
    while current < end:
        if group_period == 'month':
            label = current.strftime("%b")
            key = (current.year, current.month)
        elif group_period == 'day':
            label = str(current.day)
            key = (current.year, current.month, current.day) 
        label_lookup[key] = len(labels)
        labels.append(label)
        current = get_next_group_period(current, group_period)
    return labels, label_lookup

# Fill gaps with None values
def add_missing_labels(keys, values, period_filter, group_period):
    all_labels, label_lookup = get_labels(period_filter, group_period)
    all_values = [None] * len(all_labels)
    for key, value in zip(keys, values):
        index = label_lookup[key]
        all_values[index] = value
    return {
        "labels": all_labels,
        "values": all_values
    }

# Line chart
def get_chart_data_line_chart(period_filter=None, group_period='month'):
    grouped_rows = group_rows_by_period(period_filter, group_period)
    keys = sorted(grouped_rows)
    values = []
    for key in keys:
        rows = grouped_rows[key]
        sales_sum = sum(row.sales for row in rows) / 100
        values.append(sales_sum)
    data = add_missing_labels(keys, values, period_filter, group_period)
    return data
    
# Forecast chart (Prophet, prediction Feb–Dec 2018)
def get_chart_data_forecast(period_filter=None, group_period='month'):
    if group_period == 'day':
        return {
            "labels": [],
            "values": []
        }
    data_frame = load_forecast()
    data_frame["ds"] = pd.to_datetime(data_frame["ds"])
    data_frame["year"] = data_frame["ds"].dt.year
    data_frame["month"] = data_frame["ds"].dt.month
    data_frame["day"] = data_frame["ds"].dt.day
    data_frame["epoch"] = data_frame["ds"].astype("int64") // 10**9
    mask = (data_frame["epoch"] >= period_filter[0]) & (data_frame["epoch"] < period_filter[1])
    forecast_data_frame = data_frame[mask]
    years = forecast_data_frame["year"].tolist()
    months = forecast_data_frame["month"].tolist()
    days = forecast_data_frame["day"].tolist()
    values = forecast_data_frame["yhat"].tolist()
    if group_period == 'month':
        keys = [(year, month) for year, month in zip(years, months)]
    elif group_period == 'day':
        keys = [(year, month, day) for year, month, day in zip(years, months, days)]
    data = add_missing_labels(keys, values, period_filter, group_period)
    return data
    
# Doughnut chart
def get_chart_data_doughnut_chart(period_filter=None):
    grouped_rows = group_rows_by_period(period_filter, 'month')
    all_rows = []
    for rows in grouped_rows.values():
        all_rows.extend(rows)
    counter = Counter(row.customer_type for row in all_rows)
    labels = []
    values = []
    for type_id, count in sorted(counter.items()):
        label = Row.CUSTOMER_TYPE.data_class.CHOICES[type_id].name
        labels.append(label)
        values.append(count)
    return {
        "labels": labels,
        "values": values
    }

# Pie chart
def get_chart_data_pie_chart(period_filter=None):
    grouped_rows = group_rows_by_period(period_filter, 'month')
    all_rows = []
    for rows in grouped_rows.values():
        all_rows.extend(rows)
    categories = Counter()
    for row in all_rows:
        actual = row.actual_shipping_days
        scheduled = row.scheduled_shipping_days
        if actual < scheduled:
            categories['Early'] += 1
        elif actual == scheduled:
            categories['On Time'] += 1 
        else:
            categories['Delayed'] += 1    
    labels = ['Early', 'On Time', 'Delayed']
    values = [categories[label] for label in labels]  
    return {
        "labels": labels,
        "values": values
    }

# Gauge chart
def get_chart_data_gauge_chart(period_filter=None):
    grouped_rows = group_rows_by_period(period_filter, 'month')
    all_rows = []
    for rows in grouped_rows.values():
        all_rows.extend(rows)
    delayed_count = 0
    on_time_count = 0
    for row in all_rows:
        actual = row.actual_shipping_days
        scheduled = row.scheduled_shipping_days
        if actual > scheduled:
            delayed_count += 1
        else:
            on_time_count += 1
    total = delayed_count + on_time_count
    if total == 0:
        on_time_percentage = 0
    else:
        on_time_percentage = on_time_count / total * 100
    return {
        "percentage": round(on_time_percentage, 1),
        "delayed_count": delayed_count,
        "on_time_count": on_time_count
    }


