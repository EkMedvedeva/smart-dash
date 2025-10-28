# 🧠📊 Smart-Dash: Project Architecture & Technical Analysis

## 📐 System Architecture Overview

Smart-Dash implements a modular, multi-layered architecture designed for performance, security, and maintainability. The project separates concerns across backend processing, AI integration, data management, and frontend presentation.

```
┌─────────────────────────────────────────────────────────────────────┐
│                        FRONTEND (Client-Side)                       │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │  index.html          User Interface Structure                 │  │
│  │  style.css           Visual Styling & Layout                  │  │
│  │  script.js           Client Logic & Chart Rendering           │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                                                                     │
│  Responsibilities:                                                  │
│  • Display charts and visualizations (Chart.js)                     │
│  • Handle user interactions (clicks, filters, chat input)           │
│  • Send HTTP requests to backend                                    │
│  • Render AI insights and chat responses                            │
│  • Manage draggable/resizable UI elements                           │
└─────────────────────────────┬───────────────────────────────────────┘
                              │
                     HTTP Requests
                     GET /chart_data?year=2017&month=11
                     GET /ai_insight?chart=line_chart
                     POST /ai_chat {"message": "..."}
                              │
┌─────────────────────────────▼───────────────────────────────────────┐
│                        BACKEND (Server-Side)                        │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │                 HTTP Server & Request Router                  │  │
│  │  • server.py         - Routes requests to correct handlers    │  │
│  │                      - Returns JSON responses                 │  │
│  │                      - Manages threading for concurrency      │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                                                                     │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │                    Data Processing Layer                      │  │
│  │ • row_loader.py          - Binary data engine                 │  │
│  │ • database.py            - Database loading                   │  │
│  │ • charts.py:             - Aggregates data for visualizations │  │
│  │ • forecast_loader.py     - Loads Prophet forecasts            │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                                                                     │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │                    AI Integration Layer                       │  │
│  │ • ai_assistant.py          - Dual AI systems (Insight + Chat) │  │
│  │ • ai_assistant_prompts.py  - Prompt engineering templates     │  │
│  │ • database_tools.py        - AI tool specification            │  │
│  │ • code_executor.py         - Sandboxed Python execution       │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                                                                     │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │                    ML/Forecasting Layer                       │  │
│  │ • forecast_prophet.py     - Prophet model training & selection│  │
│  └───────────────────────────────────────────────────────────────┘  │
│                                                                     │
│  Responsibilities:                                                  │
│  • Process and aggregate data                                       │
│  • Generate AI insights and handle chat                             │
│  • Execute database queries securely                                │
│  • Serve static files (HTML, CSS, JS)                               │
│  • Manage ML models and forecasts                                   │
└─────────────────────────────────────────────────────────────────────┘
```
---

## 📁 Detailed Project Architecture

### **1. Frontend (index.html, script.js, style.css)** - User Experience Excellence
**Purpose**: Interactive, user-friendly dashboard interface

**User Experience Advantages**:

***Interactive AI Chat Window***
- **Draggable Positioning**: Users can move chat anywhere on screen by dragging header, preventing chart obstruction
- **Resizable Window**: CSS `resize: both` allows users to adjust chat size from 250x300px minimum to any dimension
- **Launcher Button**: Button in bottom-right provides easy access when chat closed

***Progress Feedback & Loading States***
- **"AI insight is loading" Indicator**: Shows animated dots (`.`, `..`, `...`) while waiting for AI response  
  - **Why Important**: Provides feedback during 3-5 second AI processing, preventing perceived freezing
- **Auto-Remove**: Loading indicator automatically removed when AI responds or errors occur
- **Error Messages**: Clear, user-friendly error text (⚠️ Failed to generate insight) when API calls fail

***Download & Export Features***
- **Download Insight**: Extracts latest AI message, saves as `ai_insight.txt`  
  - **UX Benefit**: Users can save insights for reports, emails, presentations
- **Download Chat History**: Exports entire conversation as `chat_history.txt`  
  - **UX Benefit**: Preserves question-answer history for documentation

--- 

### **2. server.py** - HTTP Request Handler
**Purpose**: HTTP server handling chart data requests, AI insights, and chat interactions

**Technical Strengths**:
- **ThreadingTCPServer**: Handles concurrent requests from multiple users without blocking
- **URL Parsing**: Clean extraction of year/month filters from query parameters
- **Lazy Evaluation of Charts**: Lambda functions defer chart generation until called, avoiding unnecessary computation
- **Error Status Codes**: Proper HTTP codes (200, 400, 500) for different scenarios
- **Static File Serving**: Efficiently serves HTML/CSS/JS files
- **Minimal Dependencies**: No Flask/Django overhead; only uses Python standard library

---

### **3. row_loader.py** - Binary Data Engine

**Purpose**: Custom binary system for ultra-fast database loading

**Technical Strengths**:
- **Metaclass Implementation**: Custom metaclass design for automatic field mapping
- **Binary Serialization**: Converts CSV data into compact binary format with fixed-width fields
- **Performance Gain**: Achieves 3x faster loading compared to traditional CSV parsing
- **Type Safety**: Each column validates data types and bounds at serialization time, catching errors early
- **Multi-Type Support**: Supports 50+ data fields including financial (cents), geographic (fixed-point), and temporal (Unix timestamps) data types
- **Schema Flexibility**: Adding new columns requires only a single line of code, system automatically handles serialization
- **Zero External Dependencies**: Eliminates need for database servers (PostgreSQL, MySQL) reducing deployment complexity

---

### **4. charts.py** - Data Aggregation Engine
**Purpose**: Transform raw database into chart-ready data structures

**Technical Strengths**:
- **Flexible Time Filtering**: Single function handles both monthly and daily aggregations based on `group_period` parameter
- **Consistent Interface**: All chart functions accept `period_filter` parameter, enabling uniform filtering
- **Dictionary Return Format**: Consistent structure (`{"labels": [...], "values": [...]}`) simplifies frontend integration
- **Complete Label Generation**: `get_labels()` creates full set of expected time periods (e.g., Jan-Dec for year view)
- **Smart Null Placement**: `add_missing_labels()` fills missing periods with None, ensuring chart displays gaps correctly

---

### **5. ai_assistant.py** - Dual-Mode AI Integration Architecture
**Purpose**: Implements two specialized AI workflows with shared error handling

**Technical Strengths**:
- **Separation of Logic**: Two independent functions prevent feature interference and simplify debugging
- **Different Prompts**: Each function uses its own system prompt (from `ai_assistant_prompts.py`), enabling independent behavior customization
- **Single Responsibility Principle**: Each AI system has one clear purpose  
  - **AI Insight Generator** (analyzes charts, optionally enriching results with database queries)
  - **AI Chatbot** (conversational database queries)
- **Tool Use Management**: Handles complex multi-step AI reasoning (query → analyze → respond)
- **Chart Data Formatting**: `format_chart_data()` converts chart JSON into human-readable text for AI analysis
- **Decorator-Based Recovery**: `@handle_anthropic_errors` catches all Anthropic API exceptions (overloaded, rate limit, timeout, connection) and returns user-friendly messages
- **Graceful Degradation**: If AI fails, system returns helpful error message instead of crashing
- **Iteration Control**: Iteration limits prevent infinite AI loops

---

### **6. ai_assistant_prompts.py** - Prompt Engineering Framework

**Purpose**: Centralized, optimized prompts for AI interactions

**Prompt Engineering Advantages**:
- **Separation of Concerns**: Isolates prompt logic from execution logic for easier maintenance and testing
- **Context-Aware Instructions**: Different prompts optimized for different use cases (get ai insight vs. chatbot)
- **Domain Knowledge Integration**: Embeds supply chain context (outliers, currency, forecasting model) directly in prompts
- **Paragraph Structure**: Instructs AI to separate ideas into distinct paragraphs for better readability
- **Iterative Refinement**: Prompts evolved through testing to handle edge cases and improve accuracy
- **Token Efficiency**: Concise instructions minimize API costs while maximizing output quality

---

### **7. database_tools.py** - Tool Definition & Query Patterns

**Purpose**: Defines the `query_database` tool that Claude AI uses to execute database queries

**Tool Design Advantages**:
- **Tool-Use Implementation**: Implements Anthropic's tool-use API specification
- **Comprehensive Database Schema**: Gives the AI full visibility into the database structure, ensuring accurate understanding and execution of database queries
- **Field-Level Details**: Every database field documented with type, unit (cents for money, fixed-point for coordinates), and enum mappings (e.g., customer_type: 0=Consumer, 1=Home Office, 2=Corporate)
- **Data Type Clarity**: Explicitly states which fields need conversion (divide by 100 for dollars, divide by 10000000 for lat/long), preventing calculation errors
- **Code Examples**: Includes code examples teaching AI proper query patterns
- **Available Functions List**: Tells AI exactly which Python functions are allowed (safe_builtins), preventing attempts to use unavailable functions
- **Inline DateTime Pattern**: Requires datetime calls directly in filter expressions, preventing variable definition errors
- **Result Variable Requirement**: ALWAYS set `result` variable with final answer ensures consistent output format

---

### **8. code_executor.py** - Secure Sandboxed Execution Environment

**Purpose**: Safely execute AI-generated Python code with restricted access to database

**Technical and Security Advantages**:
- **Security-First Design**: Restricted `exec()` environment with explicit whitelist of safe built-ins prevents arbitrary code execution
- **Restricted Builtins**: Only 20 safe functions allowed (`len`, `sum`, `min`, `max`, `sorted`, `round`, `enumerate`, `zip`, `list`, `dict`, `set`, `str`, `int`, `float`, `range`, `abs`, `bool`, `print`), excluding dangerous functions like `eval`, `exec`, `open`, `__import__` (except datetime)
- **Read-Only Database**: `ROWS` is immutable at execution scope - code can filter and aggregate but never modify source data
- **Namespace Isolation**: `safe_locals` dictionary ensures executed code cannot pollute global namespace or access parent scope variables
- **Stdout Capture**: Captures stdout to return print statements as results

---

### **9. forecast_prophet.py** - Automated ML Pipeline
**Purpose**: Comprehensive forecasting system with model selection and validation

**Description**:
Implements an end-to-end ML pipeline for sales forecasting. Tests 15 model configurations (5 preprocessing strategies × 3 Prophet settings), validates on holdout data, selects best model by MAPE, and generates forecast.

**Technical Strengths**:

***Preprocessing Excellence***:
- **Five Datasets**: Original, log-transformed, capped, outliers-removed, smoothed
- **Automated Outlier Detection**: IQR (Interquartile Range) method with configurable factor
- **Strategy Comparison**: All approaches tested objectively against same holdout set

***Model Selection Process***:
- **Cutoff Date**: Trains on data through Sept 2017, tests on Oct 2017-Jan 2018 (4 months)
- **3 Seasonality Modes**: Tests basic, additive, and multiplicative seasonality
- **Multiple Metrics**: MAE, RMSE, MAPE for comprehensive evaluation
- **Grid Search**: Systematically evaluates all combinations
- **Growth Factor Analysis**: Compares forecast average to historical average  
  - Warns if forecast >5x or <0.2x historical (likely model failure)  
  - Prints "Forecast appears reasonable" if within expected bounds
- **MAPE Threshold**: Rejects models with MAPE >500% 
- **Best Model Selection**: Chooses lowest MAPE automatically

***Production Readiness***:
- **Model Serialization**: Saves trained model as JSON (using Prophet's built-in serializer) for consistent predictions
- **Forecast Export**: Stores predictions in Parquet format (efficient, type-safe)
- **Visualization Suite**: Generates diagnostic plots for model interpretation

***Code Quality***:
- **Comprehensive Logging**: Prints progress, metrics, and warnings
- **Error Handling**: MAPE calculation handles zero-division

---

## 🚀 Ready to Build Something Innovative?

***If Smart-Dash demonstrates the technical expertise you're looking for, I'd be excited to discuss how I can contribute to your team or project.***

**What I bring:**
- Full-stack development (Python, JavaScript, CSS, HTML)
- AI/ML integration expertise
- Data visualization and data analytics
- User-centered UX design and interactive experience
- Performance optimization and project automation
- Production-ready, scalable solutions
 
**Let's talk:**  
📧 ek.medvedeva26@gmail.com  
💼 www.linkedin.com/in/ekaterina-m-39422824a


