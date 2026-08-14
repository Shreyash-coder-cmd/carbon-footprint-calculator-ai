 let chartInstance = null;

document.getElementById('carbon-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    const payload = {
        electricity: document.getElementById('elec').value,
        travel: document.getElementById('travel').value,
        fuel: document.getElementById('fuel').value,
        diet: document.getElementById('diet').value,
        lpg: document.getElementById('lpg').value
    };

    const response = await fetch('/calculate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });

    const data = await response.json();

    // Update Score
    document.getElementById('total-val').innerText = data.total_carbon;

    // Update AI Suggestions
    document.getElementById('ai-output').innerText = data.ai_suggestion;

    // Render Pie Chart
    renderChart(data.breakdown);
});

function renderChart(breakdown) {
    const ctx = document.getElementById('emissionChart').getContext('2d');

    if (chartInstance) chartInstance.destroy();

    chartInstance = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Electricity', 'Travel', 'LPG', 'Diet'],
            datasets: [{
                data: [breakdown.electricity, breakdown.travel, breakdown.lpg, breakdown.diet],
                backgroundColor: ['#38bdf8', '#f59e0b', '#ef4444', '#10b981']
            }]
        },
        options: {
            plugins: {
                legend: { labels: { color: '#ffffff' } }
            }
        }
    });
}