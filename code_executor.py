import sys
from io import StringIO
from datetime import datetime, timezone
from database import ROWS

print("Loading database for query executor...")

# Execute Python code with restricted access to ROWS database
def execute_database_query(python_code):
    try:
        # Define allowed built-in functions (security-restricted environment)
        safe_builtins = {
            'len': len,
            'sum': sum,
            'min': min,
            'max': max,
            'sorted': sorted,
            'round': round,
            'enumerate': enumerate,
            'zip': zip,
            'list': list,
            'dict': dict,
            'set': set,
            'str': str,
            'int': int,
            'float': float,
            'range': range,
            'abs': abs,
            'bool': bool,
            '__import__': __import__,
            'print': print
        }
        
        # Define global variables
        safe_globals = {
            'ROWS': ROWS,
            'datetime': datetime,
            'timezone': timezone,
            '__builtins__': safe_builtins
        }

        # Initialize empty dictionary for variables created by executed code
        safe_locals = {}

        # Redirect stdout to capture print statements
        old_stdout = sys.stdout
        sys.stdout = StringIO()
        
        # Execute the Python code in restricted environment
        exec(python_code, safe_globals, safe_locals)
        
        # Retrieve captured output
        output = sys.stdout.getvalue()
        
        # Restore original stdout
        sys.stdout = old_stdout
        
        # Return result 
        if 'result' in safe_locals:
            return str(safe_locals['result'])
        elif output:
            return output.strip()
        else:
            return "Code executed but no result was set. Remember to set 'result' variable."
            
    except Exception as e:
        sys.stdout = old_stdout
        return f"Error: {str(e)}"
