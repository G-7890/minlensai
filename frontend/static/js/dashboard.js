/**
 * Dashboard Component for MinLens
 * Displays health and stress metrics with interactive visualizations.
 */

class Dashboard {
  constructor(containerId) {
    this.container = document.getElementById(containerId);
    if (!this.container) {
      console.error(`Container with ID '${containerId}' not found`);
      return;
    }
    
    this.apiBaseUrl = '/api';
    this.init();
  }

  async init() {
    try {
      // Load dashboard data
      const data = await this.fetchDashboardData();
      this.renderDashboard(data);
      this.setupEventListeners();
    } catch (error) {
      console.error('Failed to initialize dashboard:', error);
      this.showError('Failed to load dashboard data. Please try again later.');
    }
  }

  async fetchDashboardData() {
    const response = await fetch(`${this.apiBaseUrl}/dashboard/summary`);
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    return await response.json();
  }

  renderDashboard(data) {
    if (data.status !== 'success') {
      throw new Error('Invalid data format received from server');
    }

    const { stress_metrics, health_metrics, recommendations, trends } = data.data;
    
    // Clear container
    this.container.innerHTML = '';
    
    // Create dashboard layout
    const dashboard = document.createElement('div');
    dashboard.className = 'dashboard';
    
    // Add header
    const header = this.createHeader();
    dashboard.appendChild(header);
    
    // Create metrics grid
    const metricsGrid = document.createElement('div');
    metricsGrid.className = 'dashboard-grid';
    
    // Add stress metrics card
    if (stress_metrics) {
      const stressCard = this.createStressCard(stress_metrics);
      metricsGrid.appendChild(stressCard);
    }
    
    // Add health metrics card
    if (health_metrics) {
      const healthCard = this.createHealthCard(health_metrics);
      metricsGrid.appendChild(healthCard);
    }
    
    dashboard.appendChild(metricsGrid);
    
    // Add recommendations section
    if (recommendations && recommendations.length > 0) {
      const recSection = this.createRecommendationsSection(recommendations);
      dashboard.appendChild(recSection);
    }
    
    // Add trends section
    if (trends) {
      const trendsSection = this.createTrendsSection(trends);
      dashboard.appendChild(trendsSection);
    }
    
    this.container.appendChild(dashboard);
    
    // Initialize charts after DOM is updated
    this.initializeCharts(data.data);
  }

  createHeader() {
    const header = document.createElement('div');
    header.className = 'dashboard-header';
    
    const title = document.createElement('h1');
    title.textContent = 'Health & Wellness Dashboard';
    
    const lastUpdated = document.createElement('div');
    lastUpdated.className = 'last-updated';
    lastUpdated.textContent = `Last updated: ${new Date().toLocaleString()}`;
    
    header.appendChild(title);
    header.appendChild(lastUpdated);
    
    return header;
  }

  createStressCard(metrics) {
    const card = document.createElement('div');
    card.className = 'metric-card stress-card';
    
    const title = document.createElement('h2');
    title.textContent = '🧠 Stress Scan Insights';
    
    const content = document.createElement('div');
    content.className = 'metric-content';
    
    // Emotion display
    const emotionSection = document.createElement('div');
    emotionSection.className = 'metric-section';
    emotionSection.innerHTML = `
      <div class="metric-row">
        <span class="metric-label">Emotion:</span>
        <span class="metric-value">${this.capitalizeFirst(metrics.emotion || 'neutral')}</span>
        <span class="metric-confidence">${Math.round((metrics.emotion_confidence || 0) * 100)}%</span>
      </div>
    `;
    
    // Stress level gauge
    const stressLevel = metrics.overall_stress || 0;
    const stressGauge = document.createElement('div');
    stressGauge.className = 'gauge-container';
    stressGauge.innerHTML = `
      <div class="gauge-label">Stress Level</div>
      <div class="gauge">
        <div class="gauge-fill" style="width: ${stressLevel * 10}%;"></div>
        <div class="gauge-text">${stressLevel.toFixed(1)}/10</div>
      </div>
    `;
    
    // Posture quality
    const postureQuality = metrics.posture_quality || 'unknown';
    const postureClass = this.getPostureQualityClass(postureQuality);
    const postureSection = document.createElement('div');
    postureSection.className = 'metric-section';
    postureSection.innerHTML = `
      <div class="metric-row">
        <span class="metric-label">Posture Quality:</span>
        <span class="metric-value ${postureClass}">${this.capitalizeFirst(postureQuality)}</span>
      </div>
    `;
    
    content.appendChild(emotionSection);
    content.appendChild(stressGauge);
    content.appendChild(postureSection);
    
    card.appendChild(title);
    card.appendChild(content);
    
    return card;
  }

  createHealthCard(metrics) {
    const card = document.createElement('div');
    card.className = 'metric-card health-card';
    
    const title = document.createElement('h2');
    title.textContent = '❤️ Health Indicators';
    
    const content = document.createElement('div');
    content.className = 'metric-content';
    
    // Blood pressure
    const bp = metrics.blood_pressure || {systolic: 0, diastolic: 0, category: 'unknown'};
    const bpClass = this.getBpCategoryClass(bp.category);
    const bpSection = document.createElement('div');
    bpSection.className = 'metric-section';
    bpSection.innerHTML = `
      <div class="metric-row">
        <span class="metric-label">Blood Pressure:</span>
        <span class="metric-value ${bpClass}">${bp.systolic}/${bp.diastolic} mmHg</span>
        <span class="metric-category">${this.formatBpCategory(bp.category)}</span>
      </div>
    `;
    
    // Heart rate
    const hr = metrics.heart_rate || 0;
    const hrClass = this.getHeartRateClass(hr);
    const hrSection = document.createElement('div');
    hrSection.className = 'metric-section';
    hrSection.innerHTML = `
      <div class="metric-row">
        <span class="metric-label">Heart Rate:</span>
        <span class="metric-value ${hrClass}">${hr} bpm</span>
      </div>
    `;
    
    // Other metrics
    const otherMetrics = document.createElement('div');
    otherMetrics.className = 'metric-grid';
    
    const metricsData = [
      { label: 'Cholesterol', value: metrics.cholesterol, unit: 'mg/dL' },
      { label: 'Glucose', value: metrics.glucose, unit: 'mg/dL' },
      { label: 'Insulin', value: metrics.insulin, unit: 'mIU/L' },
      { label: 'Mental Health', value: metrics.mental_health_score, unit: '/100' }
    ];
    
    metricsData.forEach(metric => {
      const metricEl = document.createElement('div');
      metricEl.className = 'metric-item';
      metricEl.innerHTML = `
        <div class="metric-label">${metric.label}</div>
        <div class="metric-value">${metric.value || '--'} ${metric.unit || ''}</div>
      `;
      otherMetrics.appendChild(metricEl);
    });
    
    content.appendChild(bpSection);
    content.appendChild(hrSection);
    content.appendChild(otherMetrics);
    
    card.appendChild(title);
    card.appendChild(content);
    
    return card;
  }

  createRecommendationsSection(recommendations) {
    const section = document.createElement('div');
    section.className = 'recommendations-section';
    
    const title = document.createElement('h2');
    title.textContent = '🌟 Personalized Recommendations';
    
    const recsContainer = document.createElement('div');
    recsContainer.className = 'recommendations-grid';
    
    recommendations.forEach((rec, index) => {
      const recCard = document.createElement('div');
      recCard.className = `recommendation-card priority-${rec.priority || 'medium'}`;
      
      const icon = this.getRecommendationIcon(rec.type);
      
      recCard.innerHTML = `
        <div class="rec-icon">${icon}</div>
        <div class="rec-content">
          <div class="rec-type">${this.formatRecType(rec.type)}</div>
          <div class="rec-message">${rec.message}</div>
        </div>
      `;
      
      recsContainer.appendChild(recCard);
    });
    
    section.appendChild(title);
    section.appendChild(recsContainer);
    
    return section;
  }

  createTrendsSection(trends) {
    const section = document.createElement('div');
    section.className = 'trends-section';
    
    const title = document.createElement('h2');
    title.textContent = '📈 Trends';
    
    const trendsContainer = document.createElement('div');
    trendsContainer.className = 'trends-container';
    trendsContainer.id = 'trends-chart';
    
    section.appendChild(title);
    section.appendChild(trendsContainer);
    
    return section;
  }

  initializeCharts(data) {
    // This would be implemented with a charting library like Chart.js
    // For now, we'll just log that we would initialize charts here
    console.log('Initializing charts with data:', data);
    
    // Example of how you might initialize a chart:
    /*
    const ctx = document.getElementById('trends-chart').getContext('2d');
    new Chart(ctx, {
      type: 'line',
      data: {
        labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
        datasets: [{
          label: 'Stress Level',
          data: [5, 4, 6, 5, 7, 4, 3],
          borderColor: 'rgb(75, 192, 192)',
          tension: 0.1
        }]
      },
      options: {
        responsive: true,
        scales: {
          y: {
            beginAtZero: true,
            max: 10
          }
        }
      }
    });
    */
  }

  setupEventListeners() {
    // Add any event listeners for interactive elements
    // For example, refresh button, tab switching, etc.
  }

  // Helper methods
  capitalizeFirst(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
  }

  getPostureQualityClass(quality) {
    const classes = {
      'good': 'positive',
      'fair': 'warning',
      'poor': 'negative',
      'unknown': 'neutral'
    };
    return classes[quality.toLowerCase()] || 'neutral';
  }

  getBpCategoryClass(category) {
    const classes = {
      'normal': 'positive',
      'elevated': 'warning',
      'high_bp_stage1': 'warning',
      'high_bp_stage2': 'negative',
      'unknown': 'neutral'
    };
    return classes[category.toLowerCase()] || 'neutral';
  }

  formatBpCategory(category) {
    const formatted = {
      'normal': 'Normal',
      'elevated': 'Elevated',
      'high_bp_stage1': 'High BP (Stage 1)',
      'high_bp_stage2': 'High BP (Stage 2)',
      'unknown': '--'
    };
    return formatted[category.toLowerCase()] || category;
  }

  getHeartRateClass(hr) {
    if (hr < 60) return 'warning';
    if (hr > 100) return 'warning';
    return 'positive';
  }

  getRecommendationIcon(type) {
    const icons = {
      'stress': '🧘',
      'posture': '🧍',
      'diet': '🥗',
      'exercise': '🏃',
      'sleep': '😴',
      'health': '🏥'
    };
    return icons[type.toLowerCase()] || '💡';
  }

  formatRecType(type) {
    return this.capitalizeFirst(type);
  }

  showError(message) {
    const errorDiv = document.createElement('div');
    errorDiv.className = 'error-message';
    errorDiv.textContent = message;
    this.container.innerHTML = '';
    this.container.appendChild(errorDiv);
  }
}

// Initialize the dashboard when the DOM is fully loaded
document.addEventListener('DOMContentLoaded', () => {
  const dashboard = new Dashboard('dashboard-container');
});

