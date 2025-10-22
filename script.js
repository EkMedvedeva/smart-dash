
let lineChart;
let doughnutChart;
let gaugeChart;
let pieChart;
let aiTypingTimeout;
let conversationHistory = [];

// Display loading indicator
function showAITyping() {
  const chatContent = document.getElementById("chatContent");
  
  const typingMsg = document.createElement("div");
  typingMsg.className = "message ai typing";
  typingMsg.innerHTML = "AI insight is loading<span class='dots'></span>";
  chatContent.appendChild(typingMsg);
  chatContent.scrollTop = chatContent.scrollHeight;
  
  return typingMsg;
}

document.addEventListener("DOMContentLoaded", () => {
  const yearSelector = document.getElementById("yearSelector");
  const monthSelector = document.getElementById("monthSelector");
  
  // Populate dropdown
  const years = [2015, 2016, 2017, 2018];
  years.forEach(year => {
    const option = document.createElement("option");
    option.value = year;
    option.textContent = year;
    yearSelector.appendChild(option);
  });
  
  const monthLabels = {
    all: "All",
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr",
    5: "May", 6: "Jun", 7: "Jul", 8: "Aug",
    9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec"
  };
  
  // Load available months dynamically from server
  function loadAvailableMonths(year) {
    fetch(`/available_months?year=${year}`)
      .then(response => response.json())
      .then(data => {
        const availableMonths = data.months;
        monthSelector.innerHTML = "";
  
        availableMonths.forEach(month => {
          const option = document.createElement("option");
          option.value = month;
          option.textContent = monthLabels[month];
          monthSelector.appendChild(option);
        });
        monthSelector.value = availableMonths[0];
      });
   } 
   
  // Set default year to 2017
  const defaultYear = years.includes(2017) ? 2017 : years[0];
  yearSelector.value = defaultYear;
  loadAvailableMonths(defaultYear);
 
  yearSelector.addEventListener("change", () => {
    const year = yearSelector.value;
    loadAvailableMonths(year);
    setTimeout(() => loadChartData(year, monthSelector.value), 100);
  });

  monthSelector.addEventListener("change", () => {
    loadChartData(yearSelector.value, monthSelector.value);
  });

  setTimeout(() => loadChartData(defaultYear, monthSelector.value), 200);
});

// Determine gauge status based on on-time percentage
function interpretGaugeStatus(percentage) {
  if (percentage < 70) {
    return {
      status: "High Delay Rate",
      color: "#db4f5b"
    };
  } else if (percentage < 90) {
    return {
      status: "Acceptable performance",
      color: "#c9c430"
    };
  } else {
    return {
      status: "Good performance",
      color: "#6aa164"
    };
  }
}

// Fetch chart data from server and render all charts
function loadChartData(year, month) {
  fetch(`/chart_data?year=${year}&month=${month}`)
    .then(response => response.json())
    .then(data => {
      const lineData = data.line_chart;
      const doughnutData = data.doughnut_chart;
      const gaugeData = data.gauge_chart;
      const pieData = data.pie_chart;
      
      renderLineChart(lineData.actual.labels, lineData.actual.values, lineData.forecast.labels, lineData.forecast.values, null, month);
      renderDoughnutChart(doughnutData.labels, doughnutData.values);
      renderGaugeChart(gaugeData);
      renderPieChart(pieData.labels, pieData.values);
    });
}

// Render line chart with actual sales and forecast
function renderLineChart(actualLabels, actualValues, forecastLabels, forecastValues, groupPeriod, month) {
  const ctx = document.getElementById("lineChart").getContext("2d");
  if (lineChart) lineChart.destroy();
  const monthName = month !== 'all'
    ? new Date(0, parseInt(month) - 1).toLocaleString('en', { month: 'long' }) 
    : null;
  forecastValues = forecastValues.map((val, i) => (actualValues[i] !== null ? null : val));
  const showLegend = forecastValues && forecastValues.some(val => val !== null && !isNaN(val));
  lineChart = new Chart(ctx, {
    type: "line",
    data: {
      labels: actualLabels,
      datasets: [{
        label: "Actual Sales",
        data: actualValues,
        fill: false,
        borderColor: "rgb(75, 192, 192)",
        tension: 0.1
      },
      {
          label: "Sales Forecast (Prophet)",
          data: forecastValues,
          fill: false,
          borderColor: "#936eb5", 
          tension: 0.1
        } 
      ]
    },
    options: {
      responsive: true,
      animation: {
        animateScale: true,
        duration: 314
      },
      plugins: {
        legend: {
          display: showLegend,
          position: 'top',
          labels: {        
            color: '#333',
            font: {
              size: 14 
            }
          }
        },
        tooltip: {
          callbacks: {
        title: function(tooltipItems) {
          const label = tooltipItems[0].label;
          if (monthName) {
            const shortMonth = monthName.slice(0, 3);
            return `${label} ${shortMonth}`;
          }
          return label;
        },
        label: function(context) {
          return `Sales: ${context.formattedValue}`;
        }
       }
      }
     }
    }
  });
}

// Render doughnut chart for customer type distribution
function renderDoughnutChart(labels, values) {
  const ctx = document.getElementById("doughnutChart").getContext("2d");
  if (doughnutChart) {
    doughnutChart.destroy();
  }
  doughnutChart = new Chart(ctx, {
    type: "doughnut",
    data: {
      labels: labels,
      datasets: [{
        label: "Customer Type Distribution",
        data: values,
        backgroundColor: ["#7db569", "#ffcb6b", "#f09456"],
        hoverBackgroundColor:  ["#73a95f", "#f1bb57", "#e18348"],
        borderWidth: 1,
      }]
    },
    options: {
      responsive: true,
      hover: {
         mode: 'nearest',
         animationDuration: 500
      },
      animation: {
        animateScale: true,
        duration: 314
      },
      plugins: {
        legend: {
          display: true,
          position: 'top',
          align: 'start',
          labels: {
            usePointStyle: true,
            pointStyle: 'circle',         
            color: '#333',
            font: { 
              size: 14 
            }
          }
        },
        title: { 
          display: false 
        },
        datalabels: {
          color: '#fff',
          font: {
            weight: 'bold',
            size: 16 
          },
          formatter: (value, context) => {
            const total = context.chart.data.datasets[0].data.reduce((sum, val) => sum + val, 0);
            const percentage = ((value / total) * 100).toFixed(1);
            return percentage + '%';
          }
        }
     }
  },
  plugins: [ChartDataLabels]
});
}

// Render pie chart for delivery timing breakdown
function renderPieChart(labels, values) {
  const ctx = document.getElementById("pieChart").getContext("2d");
  if (pieChart) pieChart.destroy();
  pieChart = new Chart(ctx, {
    type: 'pie',
    data: {
      labels: labels,
      datasets: [{
        label: "Delivery Timing",
        data: values,
        backgroundColor: ['#6e8ce6', '#549657', '#c73a30'],
        hoverBackgroundColor: ['#5675c9', '#457d48', '#b73c32'],
        hoverOffset: 2.5,
        borderWidth: 1,   
      }]
    },
    options: {
      responsive: true,
      hover: {
         mode: 'nearest',
         animationDuration: 500
      },
      animation: {
        animateScale: true,
        duration: 314
      },
      plugins: {
        legend: {
          display: true,
          position: 'top',
          align: 'start',
          labels: {
            usePointStyle: true,
            pointStyle: 'circle',
            color: '#333', 
            font: { size: 14 }
          }
        },
        datalabels: {
          color: '#fff',
          font: {
            weight: 'bold',
            size: 16
          },
          formatter: (value, context) => {
            const total = context.chart.data.datasets[0].data.reduce((sum, val) => sum + val, 0);
            const percentage = ((value / total) * 100).toFixed(1);
            return percentage + '%';
          }
        }
      }
    },
    plugins: [ChartDataLabels]
  });
}

// Render gauge chart for delivery performance
function renderGaugeChart(data) {
  const ctx = document.getElementById("gaugeChart").getContext("2d");
  if (gaugeChart) gaugeChart.destroy();
  const { percentage, delayed_count, on_time_count } = data;
  const total = on_time_count + delayed_count;
  const { status, color } = interpretGaugeStatus(percentage);
  gaugeChart = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: ['On Time', 'Delayed'],
      datasets: [{
        data: [on_time_count, delayed_count],
        backgroundColor: ['#6aa164', '#db4f5b'],
        hoverBackgroundColor: ['#5c8d56', '#c84750'],
        hoverOffset: 2.5,
        borderWidth: 1,
        circumference: 180,
        rotation: -90,
        cutout: '70%',
      }]
    },
    options: {
      responsive: true,
      hover: {
        mode: 'nearest',
        animationDuration: 500
      },
      animation: {
        animateScale: true,
        duration: 314
      }, 
      plugins: {
        annotation: {
          annotations: {
            dLabel: {
              type: 'doughnutLabel',
              content: ({chart}) => [`${percentage}%`, 'On Time'],
              font: [{size: '50px', weight: 'bold'}, {size: '18px', weight: 'bold'}],
              color: ['black', 'black']
            }
          }
        },
        legend: {
          display: true,
          position: 'top',
          align: 'start',
          labels: {
            usePointStyle: true,
            pointStyle: 'circle',
            color: '#333', 
            font: { size: 14 }
          }
        },
        tooltip: {
          enabled: true,
          callbacks: {
            label: function (context) {
              const label = context.label || '';
              const value = context.parsed;
              return `${label}: ${value} deliveries`;
            }
          }
        },
        title: { display: false }
      }
    }
  });
  const valueElem = document.getElementById("gaugeValue");
  const statusElem = document.getElementById("gaugeStatus");
  statusElem.textContent = status;
  statusElem.style.color = color;
  statusElem.style.fontWeight = 'bold';
  statusElem.style.fontSize = '18px';
  statusElem.style.marginTop = '1px';
}

// Open AI chat window
function openAIInsight(chartType) {
  const chatWindow = document.getElementById("aiChatWindow");
  const launcher = document.getElementById("chatLauncher");

  chatWindow.style.display = "flex";
  launcher.style.display = "none";  

  const year = document.getElementById("yearSelector").value;
  const month = document.getElementById("monthSelector").value;
  const url = `/ai_insight?chart=${chartType}&year=${year}&month=${month}`;

  const typingMsg = showAITyping();

  fetch(url)
    .then(response => response.json())
    .then(data => {
      const insightText = data.insight || data.error || "No insight available.";

      const chartNames = {
        line_chart: "Monthly Sales",
        doughnut_chart: "Customer Type Distribution",
        pie_chart: "Delivery Timing Breakdown",
        gauge_chart: "Delivery Performance",
      };
      const chartLabel = chartNames[chartType] || chartType;

      const monthLabels = {
        all: "Full Year",
        1: "January", 2: "February", 3: "March", 4: "April",
        5: "May", 6: "June", 7: "July", 8: "August",
        9: "September", 10: "October", 11: "November", 12: "December"
      };

      const periodLabel = `${year} (${monthLabels[month] || month})`;
      const header = `**Chart Type: ${chartLabel}**\n**Period: ${periodLabel}**\n\n`;

      typingMsg.remove();
      addMessage("ai", header + insightText);
    })
    .catch(err => {
      console.error("AI Insight error:", err);
      typingMsg.remove();
      addMessage("ai", "⚠️ Failed to generate insight. Try again later.");
    });
}

// Close AI chat window
function toggleChatWindow() {
  const chatWindow = document.getElementById("aiChatWindow");
  const launcher = document.getElementById("chatLauncher");

  chatWindow.style.display = "none";
  launcher.style.display = "flex";
}

// Toggle chat window from launcher button
function toggleChatFromLauncher() {
  const chatWindow = document.getElementById("aiChatWindow");
  const launcher = document.getElementById("chatLauncher");

  if (chatWindow.style.display === "flex") {
    chatWindow.style.display = "none";
    launcher.style.display = "flex";
  } else {
    chatWindow.style.display = "flex";
    launcher.style.display = "none";
  }
}

document.addEventListener("DOMContentLoaded", () => {
  document.getElementById("aiChatWindow").style.display = "none";
  document.getElementById("chatLauncher").style.display = "flex";
});

// Add message to chat
function addMessage(sender, text) {
  const chatContent = document.getElementById("chatContent");
  const msg = document.createElement("div");
  msg.className = "message " + sender;
  const formatted = text.replace(/\*\*(.*?)\*\*/g, "<b>$1</b>").replace(/\n/g, "<br>");
  msg.innerHTML = formatted;
  chatContent.appendChild(msg);
  chatContent.scrollTop = chatContent.scrollHeight;
}

// Send user message to AI chatbot
function sendUserMessage() {
  const input = document.getElementById("userMessage");
  const text = input.value.trim();
  if (!text) return;

  addMessage("user", text);
  input.value = "";

  const typingMsg = showAITyping();

  fetch("/ai_chat", {
    method: "POST",
    headers: {
      "Content-Type": "application/json"
    },
    body: JSON.stringify({
      message: text,
      history: conversationHistory
    })
  })
    .then(response => response.json())
    .then(data => {
      typingMsg.remove();
      
      if (data.error) {
        addMessage("ai", "⚠️ Error: " + data.error);
      } else {
        addMessage("ai", data.response);
        conversationHistory = data.history || [];
      }
    })
    .catch(err => {
      console.error("Chat error:", err);
      typingMsg.remove();
      addMessage("ai", "⚠️ Error contacting AI. Please try again.");
    });
}

// Enable Enter key to send messages
document.addEventListener("DOMContentLoaded", () => {
  const input = document.getElementById("userMessage");
  if (input) {
    input.addEventListener("keypress", (e) => {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        sendUserMessage();
      }
    });
  }
});

// Make chat window draggable
(function() {
  const chatWindow = document.getElementById("aiChatWindow");
  const header = chatWindow.querySelector(".chat-header");
  let offsetX = 0, offsetY = 0, isDragging = false;

  header.addEventListener("mousedown", (e) => {
    isDragging = true;
    offsetX = e.clientX - chatWindow.offsetLeft;
    offsetY = e.clientY - chatWindow.offsetTop;
    document.addEventListener("mousemove", onMouseMove);
    document.addEventListener("mouseup", onMouseUp);
  });

  function onMouseMove(e) {
    if (!isDragging) return;
    chatWindow.style.left = `${e.clientX - offsetX}px`;
    chatWindow.style.top = `${e.clientY - offsetY}px`;
    chatWindow.style.bottom = "auto";
    chatWindow.style.right = "auto";
    chatWindow.style.position = "fixed";
  }

  function onMouseUp() {
    isDragging = false;
    document.removeEventListener("mousemove", onMouseMove);
    document.removeEventListener("mouseup", onMouseUp);
  }
})();

// Download latest AI insight as text file
function downloadInsight() {
  const chatContent = document.getElementById("chatContent");
  const aiMessages = chatContent.querySelectorAll(".message.ai");

  if (aiMessages.length === 0) {
    alert("No AI insight available to download.");
    return;
  }

  const lastInsight = aiMessages[aiMessages.length - 1].innerText;

  const blob = new Blob([lastInsight], { type: "text/plain" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "ai_insight.txt";
  link.click();
}

// Download entire chat history as text file
function downloadChat() {
  const chatContent = document.getElementById("chatContent").innerText;

  if (!chatContent.trim()) {
    alert("Chat is empty, nothing to download.");
    return;
  }

  const blob = new Blob([chatContent], { type: "text/plain" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "chat_history.txt";
  link.click();
}