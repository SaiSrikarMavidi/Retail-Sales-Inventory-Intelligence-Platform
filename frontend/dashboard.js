// Base URL of your FastAPI backend
const API_BASE = 'http://localhost:8000';

// Format a number as British Pounds currency
function formatCurrency(value) {
    return new Intl.NumberFormat('en-GB', { 
        style: 'currency', 
        currency: 'GBP',
        minimumFractionDigits: 0,
        maximumFractionDigits: 0
    }).format(value);
}

// Format a number with comma separators (e.g., 18,536)
function formatNumber(value) {
    return new Intl.NumberFormat('en-GB').format(value);
}

// Main function to load all dashboard data
async function loadDashboard() {
    const startDate = document.getElementById('start-date').value;
    const endDate = document.getElementById('end-date').value;
    const country = document.getElementById('country-filter').value;
    
    // Build query string from filter values
    const params = new URLSearchParams();
    if (startDate) params.append('start_date', startDate);
    if (endDate) params.append('end_date', endDate);
    if (country) params.append('country', country);
    
    await loadKPIs(params);
    await loadTopProducts();
}

async function loadKPIs(params) {
    // Show loading state
    ['kpi-revenue', 'kpi-orders', 'kpi-customers', 'kpi-aov'].forEach(id => {
        document.getElementById(id).textContent = 'Loading...';
    });
    
    try {
        const url = `${API_BASE}/api/sales/summary?${params.toString()}`;
        const response = await fetch(url);
        
        if (!response.ok) {
            throw new Error(`API error: ${response.status}`);
        }
        
        const data = await response.json();
        
        document.getElementById('kpi-revenue').textContent = formatCurrency(data.total_revenue);
        document.getElementById('kpi-orders').textContent = formatNumber(data.total_orders);
        document.getElementById('kpi-customers').textContent = formatNumber(data.total_customers);
        document.getElementById('kpi-aov').textContent = formatCurrency(data.avg_order_value);
        
        document.querySelectorAll('.kpi-card').forEach(card => card.classList.remove('loading'));
        
    } catch (error) {
        console.error('Failed to load KPIs:', error);
        ['kpi-revenue', 'kpi-orders', 'kpi-customers', 'kpi-aov'].forEach(id => {
            document.getElementById(id).textContent = 'Error';
        });
    }
}

async function loadTopProducts() {
    document.getElementById('products-loading').style.display = 'block';
    document.getElementById('products-table').style.display = 'none';
    
    try {
        const response = await fetch(`${API_BASE}/api/products/top?n=10&metric=revenue`);
        const data = await response.json();
        
        const tbody = document.getElementById('products-tbody');
        tbody.innerHTML = '';
        
        data.products.forEach((product, index) => {
            const rank = index + 1;
            const badgeClass = rank === 1 ? 'gold' : rank === 2 ? 'silver' : rank === 3 ? 'bronze' : '';
            
            const row = document.createElement('tr');
            row.innerHTML = `
                <td><span class="rank-badge ${badgeClass}">${rank}</span></td>
                <td><code>${product.stock_code}</code></td>
                <td>${product.description}</td>
                <td><strong>${formatCurrency(product.total_revenue)}</strong></td>
                <td>${formatNumber(product.total_quantity)}</td>
            `;
            tbody.appendChild(row);
        });
        
        document.getElementById('products-loading').style.display = 'none';
        document.getElementById('products-table').style.display = 'table';
        
    } catch (error) {
        document.getElementById('products-loading').textContent = 
            'Failed to load products. Is the API running?';
    }
}

// Load dashboard when page opens
document.addEventListener('DOMContentLoaded', loadDashboard);