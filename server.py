import http.server
import socketserver
import json
from urllib.parse import urlparse, parse_qs
from datetime import datetime, timezone
from ai_assistant import generate_ai_insight, chat_with_database
from charts import (get_chart_data_line_chart,
                    get_chart_data_forecast,
                    get_chart_data_doughnut_chart,
                    get_chart_data_pie_chart,
                    get_chart_data_gauge_chart,
                    ROWS)
from code_executor import execute_database_query

PORT = 8000

def get_period_filter_and_group(query):
    year = int(query.get('year', [2017])[0])
    month_parameter = query.get('month', ['all'])[0]
    if month_parameter == 'all':
        start_date = datetime(year, 1, 1, tzinfo=timezone.utc)
        end_date = datetime(year + 1, 1, 1, tzinfo=timezone.utc)
        group_period = 'month'
    else:
        month = int(month_parameter)
        start_date = datetime(year, month, 1, tzinfo=timezone.utc)
        if month == 12:
            end_date = datetime(year + 1, 1, 1, tzinfo=timezone.utc)
        else:
            end_date = datetime(year, month + 1, 1, tzinfo=timezone.utc)
        group_period = 'day'
    period_filter = (int(start_date.timestamp()), int(end_date.timestamp()))
    return period_filter, group_period
    
class Handler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed_path = urlparse(self.path)

        # 1: Endpoint (Get available months for a given year)
        if parsed_path.path == '/available_months':
            query = parse_qs(parsed_path.query)
            year = int(query.get('year', [2017])[0])
            available_months = sorted({row.order_date_obj.month for row in ROWS if row.order_date_obj.year == year})
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            data = {
                "months": ["all"] + available_months
            }
            self.wfile.write(json.dumps(data).encode())
            return

        # 2: Endpoint (Get chart data for dashboard visualization)
        if parsed_path.path == '/chart_data':
            query = parse_qs(parsed_path.query)           
            period_filter, group_period = get_period_filter_and_group(query)
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()          
            data = {
                "line_chart": {
                    "actual": get_chart_data_line_chart(period_filter=period_filter, group_period=group_period),
                    "forecast": get_chart_data_forecast(period_filter=period_filter, group_period=group_period),
                },
                "doughnut_chart": get_chart_data_doughnut_chart(period_filter=period_filter),
                "pie_chart": get_chart_data_pie_chart(period_filter=period_filter),
                "gauge_chart": get_chart_data_gauge_chart(period_filter=period_filter)
            }
            self.wfile.write(json.dumps(data).encode())
            return

        # 3: Endpoint (Generate AI insight for a specific chart)
        if parsed_path.path == '/ai_insight':
            query = parse_qs(parsed_path.query)
            chart_type = query.get("chart", [None])[0]
            if not chart_type:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": "Missing 'chart' parameter"}).encode())
                return
            period_filter, group_period = get_period_filter_and_group(query)         
            chart_functions = {
                "line_chart": lambda: {
                    "actual": get_chart_data_line_chart(period_filter=period_filter, group_period=group_period),
                    "forecast": get_chart_data_forecast(period_filter=period_filter, group_period=group_period),
                },
                "doughnut_chart": lambda: get_chart_data_doughnut_chart(period_filter=period_filter),
                "pie_chart": lambda: get_chart_data_pie_chart(period_filter=period_filter),
                "gauge_chart": lambda: get_chart_data_gauge_chart(period_filter=period_filter)
            }
            if chart_type in chart_functions:
                chart_data = chart_functions[chart_type]()
            else:
                chart_data = {}
            ai_text = generate_ai_insight(chart_data, chart_type)
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"insight": ai_text}).encode())
            return

        else:
            super().do_GET()

    def do_POST(self):
        parsed_path = urlparse(self.path)

        # 1: Endpoint (Execute user-provided Python code against the database)
        if parsed_path.path == '/execute_query':
            try:
                content_length = int(self.headers.get('Content-Length', 0))
                if content_length == 0:
                    self.send_response(400)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "Empty request"}).encode())
                    return
                post_data = self.rfile.read(content_length)
                request_data = json.loads(post_data.decode('utf-8'))
                python_code = request_data.get('python_code', '')
                query_description = request_data.get('query_description', 'Unknown query')
                print(f"Executing query: {query_description}")
                if not python_code:
                    self.send_response(400)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "No code provided"}).encode())
                    return
                result = execute_database_query(python_code)
                print(f"Query result: {result[:100]}...")
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({
                    "result": result,
                    "query_description": query_description
                }).encode())
                return
            except Exception as e:
                print(f"ERROR in execute_query: {e}")
                import traceback
                traceback.print_exc()
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
                return

        # 2: Endpoint: (AI chat)
        if parsed_path.path == '/ai_chat':
            try:
                content_length = int(self.headers.get('Content-length', 0))               
                if content_length == 0:
                    self.send_response(400)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "Empty request"}).encode())
                    return
                post_data = self.rfile.read(content_length)
                request_data = json.loads(post_data.decode('utf-8'))
                user_message = request_data.get('message', '')
                print(f"Chat message: {user_message}")
                if not user_message:
                    self.send_response(400)
                    self.send_header('Content-Type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps({"error": "No message provided"}).encode())
                    return
                response_text, _ = chat_with_database(user_message, conversation_history=None)                
                print(f"Chat response: {response_text}")
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({
                    "response": response_text,
                    "history": []
                }).encode())
                return
            except Exception as e:
                print(f"ERROR in ai_chat: {e}")
                import traceback
                traceback.print_exc()
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": str(e)}).encode())
                return
            
        else:
            self.send_response(404)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Endpoint not found"}).encode())
    

if __name__ == "__main__":
    with socketserver.ThreadingTCPServer(("", PORT), Handler) as httpd:
        print(f"Serving at http://localhost:{PORT}")
        httpd.serve_forever()
