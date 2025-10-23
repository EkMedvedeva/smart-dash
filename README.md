# 🧠 📊 Smart-Dash

**Smart-Dash** is an intelligent supply chain analytics dashboard with AI-powered insights.

It integrates **Claude (Anthropic)** for natural-language insights, **Prophet** for forecasting, and a **custom binary database engine** for ultra-fast data loading.

![Dashboard Preview](screenshot.png)

---

### 🎯 Purpose of the Project

Have you ever looked at a dashboard full of numbers and thought, “What does this really mean for us?”

Whether you’re a data professional managing extensive datasets or a colleague from another department less familiar with data, making sense of it all can be both challenging and time-consuming.

Smart-Dash was developed to bridge this gap. Its goal is to make data accessible, understandable, and actionable for everyone. It turns complex datasets into meaningful insights that are easy to explore, no matter your level of data expertise.

This intelligent dashboard helps in several ways:

🧩 Non-technical users can easily understand key metrics and insights without needing advanced data skills.  
⚡ Data teams can save time by generating queries and insights instantly through AI instead of manually analyzing data.  
🧠 AI-driven insights are available even for parts of the database that aren’t visualized directly in the dashboard — users can simply ask questions about any data.  
🤝 Clients and managers no longer need to wait for new monthly reports with written commentary — Smart-Dash automatically provides insights and explanations.  
💬 Instead of long calls or manual explanations, clients can interact directly with the AI assistant to explore results and ask questions.

---

## ✨ Features

### 🧩 Modular Architecture
- Clean separation of chart logic, forecasting, and AI assistant

### 🤖 AI-Powered Intelligence
- **Natural Language Chat**: Ask questions about your data in plain English
- **Automated Insights**: Click any chart to get instant AI analysis with actionable recommendations
- **Custom Tool System** — AI can execute database queries using tool calls
- **Database Queries**: AI writes and executes Python code to answer complex questions
- **Smart Comparisons**: AI queries historical data to provide context and benchmarks

### 🎯 Advanced Analytics
- **Prophet Forecasting**: Facebook Prophet ML model for sales predictions
- **Time-Based Filtering**: View data by year or specific month
- **Trend Analysis**: Detect anomalies, patterns, and seasonal variations

### 🔒 Security Features
- **Sandboxed Execution**: AI-generated code runs in a restricted environment
- **Binary Data Engine**: Efficient data serialization for fast loading
- **No External Dependencies**: Self-contained binary database

---

## 🛠️ How It Works

### 1️⃣ AI Insight Generation

**User clicks "Get AI Insight" button on any chart**

1. **Data Collection**: Current chart data (visible on dashboard) is sent to Claude AI  
2. **Initial Analysis**: AI analyzes the displayed metrics (sales, performance, distributions)  
3. **Historical Context** (Optional): If AI determines comparison would be valuable, it:  
   - Writes Python code to query the database  
   - Compares current period with previous periods (e.g., 2017 vs 2015–2016)  
   - Identifies trends, anomalies, or performance gaps  
   - Generates insight  

**Example Flow:**
```
User clicks "✨ Get Ai Insight" button → Chart data sent to AI → AI sees Q4 2017 drop →
AI queries Nov-Dec data from 2015-2016 → Compares to 2017 →
Generates insight: "Q4 sales collapsed 45% below historical average..."
```

### 2️⃣ AI Chatbot

**User types a question in natural language**

1. **Question Processing**: User asks about the database (e.g., "What were top products in 2016?")  
2. **Code Generation**: Claude AI writes Python code to query the database  
3. **Sandboxed Execution**: Code runs in a secure environment with database access  
4. **Result Interpretation**: AI receives query results and formats them clearly  
5. **Conversational Response**: AI explains findings in friendly, easy-to-understand language  

**Example Conversation:**
```
User: "What were total sales in November 2017?"

AI generates code:
from datetime import datetime, timezone
filtered = [r for r in ROWS if 
    datetime(2017,11,1,tzinfo=timezone.utc).timestamp() <= r.order_date < 
    datetime(2017,12,1,tzinfo=timezone.utc).timestamp()]
result = f'Total: ${sum(r.sales for r in filtered)/100:,.2f}'

AI responds: 
"Total sales for November 2017 were $1,043,250.00 across 5,234 orders."
```

---

## 📝 License

This project is open source and available under the [MIT License](LICENSE).

---

## 🤝 Contributing

Feel free to contribute to Smart-Dash by sharing your ideas and improvements!
You can help by working on:

🐞 Bug fixes  
🎨 UI / UX enhancements  
🤖 AI prompt optimization  

---

*🧠 “Smart data deserves smart insights — that’s what Smart-Dash delivers.”*

