import re

with open('frontend/templates/index.html', 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update <head> with Geist font and Lucide script
old_head_tags = '''  <link rel="icon" type="image/png" href="/static/images/logo.png">
  <link rel="stylesheet" href="/static/css/style.css">'''

new_head_tags = '''  <link rel="icon" type="image/png" href="/static/images/logo.png">
  <!-- Geist Sans Official Font CDN -->
  <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/geist@1.3.0/dist/fonts/geist-sans/style.css">
  <link rel="stylesheet" href="/static/css/style.css">
  <!-- Lucide Icons Official Library -->
  <script src="https://unpkg.com/lucide@latest"></script>'''

assert old_head_tags in content, "Could not find old head tags"
content = content.replace(old_head_tags, new_head_tags)

# 2. Update Top Navigation Header
old_header = '''    <!-- Top Navigation Header -->
    <header class="top-header glass-panel">
      <div class="brand-section">
        <img src="/static/images/logo.png" alt="SmartLPG Cylinder Mascot" class="brand-mascot-logo" id="navBrandLogo">
        <div>
          <h1 class="brand-title">
            SmartLPG
            <span class="project-tag" style="background: rgba(255, 119, 0, 0.15); color: #ff7700; border-color: rgba(255, 119, 0, 0.3); font-size: 10px; margin-left: 6px;">✨ AI Model</span>
          </h1>
        </div>
      </div>

      <div class="header-actions">
        <!-- Quick Indicators (Inspired by Landing Reference) -->
        <div class="status-pill" style="font-size: 12px; gap: 6px;" title="Current Cylinder Level">
          <span style="color: #10b981;">●</span> Gas Left: <strong id="navGasLeft" style="color: #ff7700;">17.3%</strong>
        </div>
        <div class="status-pill" style="font-size: 12px; font-weight: 700;">₹ INR</div>

        <!-- 5-Step Details Wizard Trigger -->
        <button class="btn-secondary" id="openFamilyModalBtn" style="display: flex; align-items: center; gap: 8px;" title="5-Step Multi-Factor LPG Details Wizard">
          <span>📋</span>
          <span>Details</span>
        </button>

        <!-- Quick Dashboard Jump -->
        <a href="#dashboardSection" class="btn-secondary" style="display: flex; align-items: center; gap: 6px; text-decoration: none; font-size: 13px;" title="Jump to Live Dashboard">
          <span>📊</span>
          <span>Dashboard</span>
        </a>

        <!-- Audit Report Modal Trigger -->
        <button class="btn-secondary" id="openAuditReportBtn" style="display: flex; align-items: center; gap: 8px;" title="Print/Export LPG Consumption &amp; Refill Audit Report">
          <span>📄</span>
          <span>Audit Report</span>
        </button>

        <!-- Alert Bell -->
        <button class="action-btn-circle" id="alertsBellBtn" title="Alerts &amp; Notifications">
          🔔
          <span class="badge-count" id="unreadAlertsBadge" style="display: none;">0</span>
        </button>

        <!-- Theme Toggle -->
        <button class="action-btn-circle" id="themeToggleBtn" title="Toggle Dark/Light Mode">
          ☀️
        </button>

        <!-- User Authentication & Account Trigger -->
        <button class="btn-secondary" id="openLoginModalBtn" style="display: flex; align-items: center; gap: 6px; padding: 6px 14px; font-size: 12.5px; border-color: rgba(255, 119, 0, 0.35); color: #ff7700; font-weight: 700;" title="User Login &amp; Account Settings">
          <span>🔐</span>
          <span id="navUserBtnText">Sign In</span>
        </button>

        <!-- Profile Settings Trigger (Icon Only) -->
        <button class="action-btn-circle" id="openProfileModalBtn" title="Registered User &amp; Gas Provider Details" aria-label="Profile">
          <span>👤</span>
        </button>
      </div>
    </header>'''

new_header = '''    <!-- Top Navigation Header -->
    <header class="top-header">
      <div class="brand-section">
        <img src="/static/images/logo.png" alt="SmartLPG Cylinder Mascot" class="brand-mascot-logo" id="navBrandLogo">
        <div>
          <h1 class="brand-title">
            SmartLPG
            <span class="project-tag"><i data-lucide="sparkles"></i> AI Model</span>
          </h1>
        </div>
      </div>

      <div class="header-actions">
        <!-- Quick Indicators -->
        <div class="status-pill" title="Current Cylinder Level">
          <span class="status-indicator-dot"></span> Gas Left: <strong id="navGasLeft">17.3%</strong>
        </div>
        <div class="status-pill" style="font-weight: 700;">₹ INR</div>

        <!-- 5-Step Details Wizard Trigger -->
        <button class="btn-secondary" id="openFamilyModalBtn" title="Open 5-Step Multi-Factor LPG Details Wizard">
          <i data-lucide="clipboard-list"></i>
          <span>Details</span>
        </button>

        <!-- Quick Dashboard Jump -->
        <a href="#dashboardSection" class="btn-secondary" title="View Live Telemetry Dashboard">
          <i data-lucide="layout-dashboard"></i>
          <span>Dashboard</span>
        </a>

        <!-- Audit Report Modal Trigger -->
        <button class="btn-secondary" id="openAuditReportBtn" title="Export LPG Telemetry and Audit Report">
          <i data-lucide="file-text"></i>
          <span>Audit Report</span>
        </button>

        <!-- Alert Bell -->
        <button class="action-btn-circle" id="alertsBellBtn" title="View Alerts and Notifications">
          <i data-lucide="bell"></i>
          <span class="badge-count" id="unreadAlertsBadge" style="display: none;">0</span>
        </button>

        <!-- Theme Toggle -->
        <button class="action-btn-circle" id="themeToggleBtn" title="Toggle Dark or Light Mode">
          <i data-lucide="sun" id="themeIcon"></i>
        </button>

        <!-- User Authentication & Account Trigger -->
        <button class="btn-secondary btn-nav-auth" id="openLoginModalBtn" title="User Sign In and Account Settings">
          <i data-lucide="lock"></i>
          <span id="navUserBtnText">Sign In</span>
        </button>

        <!-- Profile Settings Trigger -->
        <button class="action-btn-circle" id="openProfileModalBtn" title="View Profile and Consumer Settings" aria-label="Profile">
          <i data-lucide="user"></i>
        </button>
      </div>
    </header>'''

assert old_header in content, "Could not find old header"
content = content.replace(old_header, new_header)

# 3. Replace old landing hero section with pure Bento Grid
old_landing = '''    <!-- LANDING HERO SECTION (AI Multi-Factor LPG Depletion Forecaster) -->
    <section class="landing-hero-card" id="landingHeroSection">
      <div class="landing-hero-content-wrap">
        <div class="landing-hero-text">
          <div class="landing-badge-pill">
            <span>✨ Multi-Factor LPG Gas Consumption Modeling</span>
          </div>

          <h1 class="landing-hero-headline">
            Know When Your Gas Will Finish<br>
            <span class="headline-gradient">— Before It Does.</span>
          </h1>

          <p class="landing-hero-subtext">
            Smart AI-powered prediction based on your cooking habits, household size, food intensity, and extra gas usage. 100% data-driven software with zero hardware required.
          </p>

          <div class="landing-cta-group">
            <button type="button" class="btn-primary landing-cta-btn" id="heroStartPredictionBtn">
              <span>🔥 Start Prediction</span>
              <span style="font-size: 16px;">➔</span>
            </button>
            <a href="#dashboardSection" class="btn-secondary landing-cta-secondary" id="heroGoToDashboardBtn">
              <span>📊 Open Live Dashboard</span>
            </a>
            <button type="button" class="btn-secondary landing-cta-secondary" id="heroLoginBtn" style="border-color: rgba(255, 119, 0, 0.4);">
              <span>🔐 Sign In</span>
            </button>
          </div>
        </div>

        <div class="landing-hero-mascot">
          <img src="/static/images/logo.png" alt="SmartLPG Cylinder Mascot" class="mascot-hero-img" title="SmartLPG Assistant">
        </div>
      </div>

      <!-- 4 Value Proposition Pillars -->
      <div class="landing-value-props">
        <div class="value-prop-pill">
          <span class="prop-icon">🟢</span>
          <span>No Hardware Needed</span>
        </div>
        <div class="value-prop-pill">
          <span class="prop-icon">🎯</span>
          <span>Realistic Confidence Score</span>
        </div>
        <div class="value-prop-pill" id="landingLoginPill" style="cursor: pointer;" title="Click to Sign In">
          <span class="prop-icon">🔐</span>
          <span>Secure User Login</span>
        </div>
        <div class="value-prop-pill">
          <span class="prop-icon">📄</span>
          <span>PDF &amp; Audit Export</span>
        </div>
      </div>
    </section>'''

new_landing = '''    <!-- BENTO GRID LANDING SECTION (STRICT BENTO STYLE) -->
    <section class="bento-section" id="landingHeroSection">
      <div class="bento-grid">
        
        <!-- Tile 1: Large Hero Tile (2x2: 6 cols, 2 rows) -->
        <div class="bento-tile bento-tile-hero" id="bentoTile1">
          <div class="bento-tile-content">
            <div class="bento-tag">
              <i data-lucide="sparkles"></i>
              <span>Software-Only Prediction</span>
            </div>
            <h2 class="bento-hero-title">Predict LPG runout before cooking stops.</h2>
            <p class="bento-body">
              Zero-hardware multi-factor prediction based on family size, meal routines, flame levels, and appliance habits.
            </p>
            <div class="bento-cta-row">
              <button type="button" class="bento-btn-primary" id="heroStartPredictionBtn">
                <i data-lucide="flame"></i>
                <span>Start Gas Prediction</span>
              </button>
              <a href="#dashboardSection" class="bento-btn-secondary" id="heroGoToDashboardBtn">
                <i data-lucide="layout-dashboard"></i>
                <span>View Live Dashboard</span>
              </a>
            </div>
          </div>
        </div>

        <!-- Tile 2: Dark Tile (#111111) (1x1: 3 cols, 1 row) -->
        <div class="bento-tile bento-tile-dark" id="bentoTile2">
          <div class="bento-tile-content">
            <div class="bento-stat">14.2 kg</div>
            <h3 class="bento-title">Standard Domestic Weight</h3>
            <p class="bento-body">Calibrated for Indian PSU domestic cylinders with tare and net volume models.</p>
          </div>
        </div>

        <!-- Tile 3: Accent Tile (#EA580C) (1x1: 3 cols, 1 row) -->
        <div class="bento-tile bento-tile-accent" id="bentoTile3">
          <div class="bento-tile-content">
            <div class="bento-stat">4.6 Days</div>
            <h3 class="bento-title">Depletion Forecast</h3>
            <p class="bento-body">Early alert window triggers before critical reserve depletion occurs.</p>
          </div>
        </div>

        <!-- Tile 4: 25-Day Regulatory Tile (1x1: 3 cols, 1 row) -->
        <div class="bento-tile" id="bentoTile4">
          <div class="bento-tile-content">
            <div class="bento-stat">25 Days</div>
            <h3 class="bento-title">Refill Booking Interval</h3>
            <p class="bento-body">Enforces Indian PSU distributor quota rules to eliminate duplicate or early bookings.</p>
          </div>
        </div>

        <!-- Tile 5: Distributor Networks (1x1: 3 cols, 1 row) -->
        <div class="bento-tile" id="bentoTile5">
          <div class="bento-tile-content">
            <div class="bento-stat">3 Networks</div>
            <h3 class="bento-title">Distributor Coverage</h3>
            <p class="bento-body">Integrated dispatch routing for Indane, Bharat Gas, and HP Gas consumers nationwide.</p>
          </div>
        </div>

        <!-- Tile 6: Live Demo Tile (2x1: 6 cols, 1 row) -->
        <div class="bento-tile bento-tile-wide bento-tile-demo" id="bentoTile6">
          <div class="bento-tile-content">
            <div class="bento-demo-header">
              <i data-lucide="sliders" class="bento-icon"></i>
              <h3 class="bento-title">Live Burn Rate Estimator</h3>
            </div>
            <div class="bento-demo-slider-wrap">
              <div class="bento-demo-slider-labels">
                <span>Simulated Daily Burn Load</span>
                <span id="bentoSimBurnVal" class="bento-val-highlight">0.38 kg/day</span>
              </div>
              <input type="range" id="bentoSimSlider" min="0.20" max="0.90" step="0.02" value="0.38" class="bento-slider" aria-label="Burn rate in kilograms per day">
              <div class="bento-demo-output">
                <span>Estimated Days Remaining:</span>
                <span id="bentoSimDaysVal" class="bento-val-days">5.5 Days</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Tile 7: Mascot Image Tile (1x1: 3 cols, 1 row) -->
        <div class="bento-tile bento-tile-image" id="bentoTile7">
          <img src="/static/images/logo.png" alt="SmartLPG Cylinder Mascot" class="bento-cover-image">
          <div class="bento-image-caption">
            <h3 class="bento-title">SmartLPG Assistant</h3>
          </div>
        </div>

        <!-- Tile 8: Anomaly Safety Tile (1x1: 3 cols, 1 row) -->
        <div class="bento-tile" id="bentoTile8">
          <div class="bento-tile-content">
            <div class="bento-icon-wrap">
              <i data-lucide="shield-alert" class="bento-icon"></i>
            </div>
            <h3 class="bento-title">Leak &amp; Burst Guard</h3>
            <p class="bento-body">Automated detection flags abnormal drops exceeding 0.40 kg/hour and sounds emergency safety protocols.</p>
          </div>
        </div>

        <!-- Tile 9: 5-Stage Delivery Tracking (2x1: 6 cols, 1 row) -->
        <div class="bento-tile bento-tile-wide" id="bentoTile9">
          <div class="bento-tile-content">
            <div class="bento-icon-wrap">
              <i data-lucide="truck" class="bento-icon"></i>
            </div>
            <h3 class="bento-title">5-Stage Delivery Tracking</h3>
            <p class="bento-body">Full milestone tracking from booking confirmation and bottling plant dispatch to doorstep installation.</p>
          </div>
        </div>

        <!-- Tile 10: System Architecture (2x1: 6 cols, 1 row) -->
        <div class="bento-tile bento-tile-wide" id="bentoTile10">
          <div class="bento-tile-content">
            <div class="bento-icon-wrap">
              <i data-lucide="layers" class="bento-icon"></i>
            </div>
            <h3 class="bento-title">System Architecture</h3>
            <p class="bento-body">Designed by Department of CSE as an intelligent, zero-hardware alternative to mechanical load cells.</p>
          </div>
        </div>

      </div>
    </section>'''

assert old_landing in content, "Could not find old landing section"
content = content.replace(old_landing, new_landing)

# 4. Replace other emojis across index.html with Lucide icons / clean text
replacements = [
    # Emergency banner
    ('<span style="font-size: 32px;">🚨</span>', '<i data-lucide="alert-triangle" class="emergency-icon"></i>'),
    ('✓ Clear Leak Alert', '<i data-lucide="check"></i> Clear Leak Alert'),
    ('<span class="alert-icon">⚠️</span>', '<i data-lucide="alert-circle" class="alert-icon"></i>'),
    # Card 1
    ('<span>⚖️</span> Live Cylinder Telemetry', '<i data-lucide="gauge"></i> Live Cylinder Telemetry'),
    # Card 2
    ('<span>🧠</span> ML Depletion Forecasting', '<i data-lucide="cpu"></i> ML Depletion Forecasting'),
    ('🎯 97% Confidence', '97% Confidence'),
    ('⚡ Book LPG Refill Now', '<i data-lucide="flame"></i> Book LPG Refill Now'),
    # Card 3
    ('<span>🚚</span> Refill Delivery Tracking', '<i data-lucide="truck"></i> Refill Delivery Tracking'),
    ('<div style="font-size: 40px; margin-bottom: 12px;">📦</div>', '<div style="display: flex; justify-content: center; margin-bottom: 12px;"><i data-lucide="package" style="width: 48px; height: 48px; stroke-width: 1.5; color: var(--text-muted);"></i></div>'),
    ('▶ Advance Delivery Status (Demo)', '<i data-lucide="arrow-right-circle"></i> Advance Delivery Status (Demo)'),
    ('🔄 Reset Demo', '<i data-lucide="rotate-ccw"></i> Reset Demo'),
    ('<span style="font-size: 16px;">🔒</span>', '<i data-lucide="lock" style="width: 16px; height: 16px;"></i>'),
    ('⏩ Fast-Forward 25 Days (Demo)', '<i data-lucide="fast-forward"></i> Fast-Forward 25 Days (Demo)'),
    # Analytics
    ('<span>📈</span> Cylinder Lifespan &amp; Depletion Analytics', '<i data-lucide="trending-up"></i> Cylinder Lifespan &amp; Depletion Analytics'),
    ('<span>🔮</span> AI Consumption "What-If" Calculator', '<i data-lucide="sliders"></i> AI Consumption "What-If" Calculator'),
    ('🔥 Low (Simmer)', 'Low (Simmer)'),
    ('🔥🔥 Medium (Standard)', 'Medium (Standard)'),
    ('🔥🔥🔥 High (Intense)', 'High (Intense)'),
    # Advisor
    ('<span>💡</span> LPG Conservation &amp; Household Fuel Efficiency Advisor', '<i data-lucide="lightbulb"></i> LPG Conservation &amp; Household Fuel Efficiency Advisor'),
    ('🌱 Potential Savings:', 'Potential Savings:'),
    ('<span class="tip-icon">🍲</span>', '<i data-lucide="utensils" class="tip-icon"></i>'),
    ('<span class="tip-icon">🔥</span>', '<i data-lucide="flame" class="tip-icon"></i>'),
    ('<span class="tip-icon">💧</span>', '<i data-lucide="droplet" class="tip-icon"></i>'),
    ('<span class="tip-icon">📦</span>', '<i data-lucide="package" class="tip-icon"></i>'),
    # History
    ('<span>📜</span> Cylinder Refill History &amp; Usage Logs', '<i data-lucide="history"></i> Cylinder Refill History &amp; Usage Logs'),
    # Booking modal
    ('<div class="modal-title">⚡ Instant LPG Refill Booking</div>', '<div class="modal-title"><i data-lucide="flame"></i> Instant LPG Refill Booking</div>'),
    ('<span>🔒</span> Refill Booking Locked (25-Day Regulatory Rule)', '<i data-lucide="lock"></i> Refill Booking Locked (25-Day Regulatory Rule)'),
    ('<button class="action-btn-circle close-modal-btn" style="width: 32px; height: 32px;">✕</button>', '<button class="action-btn-circle close-modal-btn" style="width: 32px; height: 32px;" title="Close dialog"><i data-lucide="x"></i></button>'),
    # Profile modal
    ('<div class="modal-title">👤 Registered User &amp; Gas Provider Profile</div>', '<div class="modal-title"><i data-lucide="user"></i> Registered User &amp; Gas Provider Profile</div>'),
    ('<div class="profile-avatar-circle">👤</div>', '<div class="profile-avatar-circle"><i data-lucide="user" style="width: 24px; height: 24px;"></i></div>'),
    ('<span class="badge-status delivered" style="font-size: 11px;">✓ Registered Active</span>', '<span class="badge-status delivered" style="font-size: 11px;">Registered Active</span>'),
    ('<span class="form-section-icon">📋</span>', '<i data-lucide="clipboard-list" class="form-section-icon"></i>'),
    ('<span class="form-section-icon">⛽</span>', '<i data-lucide="fuel" class="form-section-icon"></i>'),
    # Wizard
    ('<span class="wizard-step-badge">✨ Step <span id="wizardStepNum">1</span> of 5</span>', '<span class="wizard-step-badge">Step <span id="wizardStepNum">1</span> of 5</span>'),
    ('<span>📅</span> Date of Last Refill', '<i data-lucide="calendar"></i> Date of Last Refill'),
    ('🔥 Light Flame', 'Light Flame'),
    ('🔥🔥 Medium Flame', 'Medium Flame'),
    ('🔥🔥🔥 Heavy Flame', 'Heavy Flame'),
    ('<span style="font-size: 20px;">🛡️</span>', '<i data-lucide="shield-check" style="width: 20px; height: 20px; color: #38bdf8;"></i>'),
    ('&lt; Back', 'Previous Step'),
    ('Next Step &gt;', 'Next Step'),
    # Alerts modal
    ('<div class="modal-title">🔔 Alerts &amp; Notification History</div>', '<div class="modal-title"><i data-lucide="bell"></i> Alerts &amp; Notification History</div>'),
    # Audit report
    ('<div class="modal-title">📄 Official LPG Refill &amp; Telemetry Audit Report</div>', '<div class="modal-title"><i data-lucide="file-text"></i> Official LPG Refill &amp; Telemetry Audit Report</div>'),
    ('🖨️ Print / Save PDF', 'Print / Save PDF'),
    ('Print Audit Report', 'Print Audit Report'),
    ('🧠 Random Forest Model Depletion &amp; Refill Recommendations', 'Random Forest Model Depletion &amp; Refill Recommendations'),
    # Login modal
    ('<div style="font-weight: 700; color: #ff7700; margin-bottom: 4px;">⚡ Demo Quick-Fill Credentials:</div>', '<div style="font-weight: 700; color: #ff7700; margin-bottom: 4px;">Demo Quick-Fill Credentials:</div>'),
    ('Sign In to Dashboard ➔', 'Sign In to Dashboard'),
    ('Create Account &amp; Access System ➔', 'Create Account &amp; Access System'),
    ('<div style="font-size: 40px; margin-bottom: 8px;">👤</div>', '<div style="display: flex; justify-content: center; margin-bottom: 8px;"><i data-lucide="user" style="width: 48px; height: 48px; stroke-width: 1.5; color: var(--text-muted);"></i></div>')
]

for old, new in replacements:
    content = content.replace(old, new)

with open('frontend/templates/index.html', 'w', encoding='utf-8') as f:
    f.write(content)

print("Updated frontend/templates/index.html successfully!")
