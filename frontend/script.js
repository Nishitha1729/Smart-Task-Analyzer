// Global state
let tasks = [];
let taskIdCounter = 1;

// Initialize on page load
document.addEventListener("DOMContentLoaded", () => {
  setupEventListeners();
  updateStrategyDescription();
  setDefaultDate();
});

// Setup event listeners
function setupEventListeners() {
  // Task form submission
  document.getElementById("task-form").addEventListener("submit", (e) => {
    e.preventDefault();
    addTask();
  });

  // Strategy selector
  document
    .getElementById("strategy")
    .addEventListener("change", updateStrategyDescription);

  // Importance slider
  document.getElementById("task-importance").addEventListener("input", (e) => {
    document.getElementById("importance-value").textContent = e.target.value;
  });
}

// Set default date to today
function setDefaultDate() {
  const today = new Date().toISOString().split("T")[0];
  document.getElementById("task-date").value = today;
}

// Update strategy description
function updateStrategyDescription() {
  const strategy = document.getElementById("strategy").value;
  const descriptions = {
    smart_balance: "Balances all factors intelligently",
    fastest_wins: "Prioritizes quick, low-effort tasks",
    high_impact: "Focuses on importance above all else",
    deadline_driven: "Emphasizes urgent deadlines",
  };
  document.getElementById("strategy-description").textContent =
    descriptions[strategy];
}

// Add task to the list
function addTask() {
  const title = document.getElementById("task-title").value.trim();
  const dueDate = document.getElementById("task-date").value;
  const hours = parseInt(document.getElementById("task-hours").value);
  const importance = parseInt(document.getElementById("task-importance").value);

  if (!title || !dueDate) {
    showError("Please fill in all required fields");
    return;
  }

  const task = {
    id: taskIdCounter++,
    title: title,
    due_date: dueDate,
    estimated_hours: hours,
    importance: importance,
    dependencies: [],
  };

  tasks.push(task);
  renderTaskList();
  resetForm();
  hideError();
}

// Remove task from list
function removeTask(id) {
  tasks = tasks.filter((task) => task.id !== id);
  renderTaskList();
}

// Render task list
function renderTaskList() {
  const container = document.getElementById("task-items");
  const countElement = document.getElementById("task-count");

  countElement.textContent = tasks.length;

  if (tasks.length === 0) {
    container.innerHTML =
      '<p style="color: #888; text-align: center; padding: 20px;">No tasks added yet</p>';
    return;
  }

  container.innerHTML = tasks
    .map(
      (task) => `
        <div class="task-item">
            <div class="task-item-info">
                <div class="task-item-title">${escapeHtml(task.title)}</div>
                <div class="task-item-details">
                    Due: ${task.due_date} | ${
        task.estimated_hours
      }h | Importance: ${task.importance}/10
                </div>
            </div>
            <button class="task-item-remove" onclick="removeTask(${
              task.id
            })">Remove</button>
        </div>
    `
    )
    .join("");
}

// Reset form
function resetForm() {
  document.getElementById("task-form").reset();
  document.getElementById("importance-value").textContent = "5";
  setDefaultDate();
}

// Load tasks from JSON input
function loadFromJSON() {
  const jsonInput = document.getElementById("json-input").value.trim();

  if (!jsonInput) {
    showError("Please paste JSON data first");
    return;
  }

  try {
    const parsedTasks = JSON.parse(jsonInput);

    if (!Array.isArray(parsedTasks)) {
      showError("JSON must be an array of tasks");
      return;
    }

    // Validate each task
    for (let i = 0; i < parsedTasks.length; i++) {
      const task = parsedTasks[i];
      if (!task.title || !task.due_date) {
        showError(`Task ${i + 1}: Missing required fields (title, due_date)`);
        return;
      }
    }

    // Add IDs if missing
    parsedTasks.forEach((task) => {
      if (!task.id) {
        task.id = taskIdCounter++;
      }
      if (!task.estimated_hours) task.estimated_hours = 3;
      if (!task.importance) task.importance = 5;
      if (!task.dependencies) task.dependencies = [];
    });

    tasks = parsedTasks;
    renderTaskList();
    document.getElementById("json-input").value = "";
    hideError();
  } catch (e) {
    showError("Invalid JSON format: " + e.message);
  }
}

// Analyze tasks
async function analyzeTasks() {
  if (tasks.length === 0) {
    showError("Please add some tasks first");
    return;
  }

  const strategy = document.getElementById("strategy").value;

  showLoading();
  hideError();
  hideSuggestions();

  try {
    const response = await fetch("/api/tasks/analyze/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        tasks: tasks,
        strategy: strategy,
      }),
    });

    const data = await response.json();

    if (!response.ok || !data.success) {
      throw new Error(data.error || "Failed to analyze tasks");
    }

    displayResults(data);
  } catch (error) {
    showError("Error analyzing tasks: " + error.message);
    console.error("Error:", error);
  } finally {
    hideLoading();
  }
}

// Get top 3 suggestions
async function getSuggestions() {
  if (tasks.length === 0) {
    showError("Please add some tasks first");
    return;
  }

  const strategy = document.getElementById("strategy").value;

  showLoading();
  hideError();

  try {
    const response = await fetch("/api/tasks/suggest/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        tasks: tasks,
        strategy: strategy,
      }),
    });

    const data = await response.json();

    if (!response.ok || !data.success) {
      throw new Error(data.error || "Failed to get suggestions");
    }

    displaySuggestions(data);
  } catch (error) {
    showError("Error getting suggestions: " + error.message);
    console.error("Error:", error);
  } finally {
    hideLoading();
  }
}

// Display results
function displayResults(data) {
  const resultsContainer = document.getElementById("task-results");
  const resultsCount = document.getElementById("results-count");
  const resultsStrategy = document.getElementById("results-strategy");

  resultsCount.textContent = `${data.count} task(s) analyzed`;
  resultsStrategy.textContent = formatStrategy(data.strategy);

  resultsContainer.innerHTML = data.tasks
    .map((item, index) => {
      const task = item.task;
      const priorityClass = getPriorityClass(item.score);

      return `
            <div class="task-result ${priorityClass}">
                <div class="task-result-header">
                    <div class="task-result-rank">#${index + 1}</div>
                    <div class="task-result-info">
                        <div class="task-result-title">${escapeHtml(
                          task.title
                        )}</div>
                        <div class="task-result-metadata">
                            <span>📅 ${task.due_date}</span>
                            <span>⏱️ ${task.estimated_hours}h</span>
                            <span>⭐ ${task.importance}/10</span>
                        </div>
                    </div>
                    <div class="task-result-score">${item.score.toFixed(
                      1
                    )}</div>
                </div>
                
                <div class="task-result-explanation">
                    ${item.explanation}
                </div>
                
                <div class="task-result-breakdown">
                    <div class="breakdown-item">
                        <div class="breakdown-label">Urgency</div>
                        <div class="breakdown-value">${item.breakdown.urgency.score.toFixed(
                          0
                        )}</div>
                        <div class="breakdown-message">${
                          item.breakdown.urgency.message
                        }</div>
                    </div>
                    <div class="breakdown-item">
                        <div class="breakdown-label">Importance</div>
                        <div class="breakdown-value">${item.breakdown.importance.score.toFixed(
                          0
                        )}</div>
                        <div class="breakdown-message">${
                          item.breakdown.importance.message
                        }</div>
                    </div>
                    <div class="breakdown-item">
                        <div class="breakdown-label">Effort</div>
                        <div class="breakdown-value">${item.breakdown.effort.score.toFixed(
                          0
                        )}</div>
                        <div class="breakdown-message">${
                          item.breakdown.effort.message
                        }</div>
                    </div>
                    <div class="breakdown-item">
                        <div class="breakdown-label">Dependencies</div>
                        <div class="breakdown-value">${item.breakdown.dependencies.score.toFixed(
                          0
                        )}</div>
                        <div class="breakdown-message">${
                          item.breakdown.dependencies.message
                        }</div>
                    </div>
                </div>
            </div>
        `;
    })
    .join("");

  showResults();
}

// Display suggestions
function displaySuggestions(data) {
  const summaryContainer = document.getElementById("suggestions-summary");
  const resultsContainer = document.getElementById("task-results");
  const resultsCount = document.getElementById("results-count");
  const resultsStrategy = document.getElementById("results-strategy");

  resultsCount.textContent = `Top 3 suggestions from ${data.total_tasks} task(s)`;
  resultsStrategy.textContent = formatStrategy(data.strategy);

  // Display summary
  summaryContainer.innerHTML = `
        <h3>📌 Today's Focus (${data.date})</h3>
        <p>${data.summary}</p>
    `;
  summaryContainer.classList.remove("hidden");

  // Display top 3 tasks
  resultsContainer.innerHTML = data.suggestions
    .map((item) => {
      const task = item.task;
      const priorityClass = getPriorityClass(item.score);

      return `
            <div class="task-result ${priorityClass}">
                <div class="task-result-header">
                    <div class="task-result-rank">#${item.rank}</div>
                    <div class="task-result-info">
                        <div class="task-result-title">${escapeHtml(
                          task.title
                        )}</div>
                        <div class="task-result-metadata">
                            <span>📅 ${task.due_date}</span>
                            <span>⏱️ ${task.estimated_hours}h</span>
                            <span>⭐ ${task.importance}/10</span>
                        </div>
                    </div>
                    <div class="task-result-score">${item.score.toFixed(
                      1
                    )}</div>
                </div>
                
                <div class="task-result-explanation">
                    <strong>Why this task?</strong><br>
                    ${item.reason}
                </div>
                
                <div class="task-result-breakdown">
                    <div class="breakdown-item">
                        <div class="breakdown-label">Urgency</div>
                        <div class="breakdown-value">${item.breakdown.urgency.score.toFixed(
                          0
                        )}</div>
                        <div class="breakdown-message">${
                          item.breakdown.urgency.message
                        }</div>
                    </div>
                    <div class="breakdown-item">
                        <div class="breakdown-label">Importance</div>
                        <div class="breakdown-value">${item.breakdown.importance.score.toFixed(
                          0
                        )}</div>
                        <div class="breakdown-message">${
                          item.breakdown.importance.message
                        }</div>
                    </div>
                    <div class="breakdown-item">
                        <div class="breakdown-label">Effort</div>
                        <div class="breakdown-value">${item.breakdown.effort.score.toFixed(
                          0
                        )}</div>
                        <div class="breakdown-message">${
                          item.breakdown.effort.message
                        }</div>
                    </div>
                    <div class="breakdown-item">
                        <div class="breakdown-label">Dependencies</div>
                        <div class="breakdown-value">${item.breakdown.dependencies.score.toFixed(
                          0
                        )}</div>
                        <div class="breakdown-message">${
                          item.breakdown.dependencies.message
                        }</div>
                    </div>
                </div>
            </div>
        `;
    })
    .join("");

  showResults();
}

// Get priority class based on score
function getPriorityClass(score) {
  if (score >= 90) return "priority-critical";
  if (score >= 70) return "priority-high";
  if (score >= 50) return "priority-medium";
  return "priority-low";
}

// Format strategy name
function formatStrategy(strategy) {
  const names = {
    smart_balance: "Smart Balance",
    fastest_wins: "Fastest Wins",
    high_impact: "High Impact",
    deadline_driven: "Deadline Driven",
  };
  return names[strategy] || strategy;
}

// Clear all tasks
function clearAll() {
  if (tasks.length === 0) return;

  if (confirm("Are you sure you want to clear all tasks?")) {
    tasks = [];
    taskIdCounter = 1;
    renderTaskList();
    hideResults();
    hideError();
  }
}

// UI Helper Functions
function showLoading() {
  document.getElementById("loading").classList.remove("hidden");
  document.getElementById("results").classList.add("hidden");
  document.getElementById("empty-state").classList.add("hidden");
}

function hideLoading() {
  document.getElementById("loading").classList.add("hidden");
}

function showResults() {
  document.getElementById("results").classList.remove("hidden");
  document.getElementById("empty-state").classList.add("hidden");
}

function hideResults() {
  document.getElementById("results").classList.add("hidden");
  document.getElementById("empty-state").classList.remove("hidden");
  hideSuggestions();
}

function hideSuggestions() {
  document.getElementById("suggestions-summary").classList.add("hidden");
}

function showError(message) {
  const errorElement = document.getElementById("error-message");
  errorElement.textContent = message;
  errorElement.classList.remove("hidden");

  // Auto-hide after 5 seconds
  setTimeout(() => {
    hideError();
  }, 5000);
}

function hideError() {
  document.getElementById("error-message").classList.add("hidden");
}

// Utility function to escape HTML
function escapeHtml(text) {
  const div = document.createElement("div");
  div.textContent = text;
  return div.innerHTML;
}
