import re

with open('frontend/static/js/app.js', 'r', encoding='utf-8') as f:
    code = f.read()

# 1. Update theme toggle icons
code = code.replace(
    "themeBtn.innerHTML = savedTheme === 'dark' ? '☀️' : '🌙';",
    "themeBtn.innerHTML = savedTheme === 'dark' ? '<i data-lucide=\"sun\"></i>' : '<i data-lucide=\"moon\"></i>'; if (window.lucide) lucide.createIcons();"
)
code = code.replace(
    "themeBtn.innerHTML = newTheme === 'dark' ? '☀️' : '🌙';",
    "themeBtn.innerHTML = newTheme === 'dark' ? '<i data-lucide=\"sun\"></i>' : '<i data-lucide=\"moon\"></i>'; if (window.lucide) lucide.createIcons();"
)

# 2. Update prediction & alerts text
code = code.replace("`🎯 ${cyl.confidence_score || 97}% Confidence`", "`${cyl.confidence_score || 97}% Confidence`")
code = code.replace("`⚡ Book Refill Now (${cyl.days_remaining}d Left)`", "`Book Refill Now (${cyl.days_remaining}d Left)`")
code = code.replace("`⚡ Book LPG Refill (${cyl.provider || 'Indane'})`", "`Book LPG Refill (${cyl.provider || 'Indane'})`")
code = code.replace(
    "setTxt('alertTitleText', cyl.urgency === 'CRITICAL' ? '⚠️ Critical Gas Shortage Warning' : '🔔 LPG Refill Advisory');",
    "setTxt('alertTitleText', cyl.urgency === 'CRITICAL' ? 'Critical Gas Shortage Warning' : 'LPG Refill Advisory');"
)
code = code.replace("`🔒 Refill Locked (${elig.days_remaining}d remaining)`", "`Refill Locked (${elig.days_remaining}d remaining)`")
code = code.replace("advanceBtn.textContent = '✓ Delivered & Installed (Click to Restart)';", "advanceBtn.textContent = 'Delivered & Installed (Click to Restart)';")
code = code.replace("`🎯 ${data.confidence_score || 97}% Confidence`", "`${data.confidence_score || 97}% Confidence`")

# 3. Update alert icon in renderAlerts
code = code.replace(
    "const icon = a.alert_type === 'critical' ? '🚨' : (a.alert_type === 'warning' ? '⚠️' : 'ℹ️');",
    "const icon = a.alert_type === 'critical' ? '<i data-lucide=\"alert-triangle\"></i>' : (a.alert_type === 'warning' ? '<i data-lucide=\"alert-circle\"></i>' : '<i data-lucide=\"info\"></i>');"
)

# 4. Update toasts
code = code.replace("`❌ ${data.error || 'Refill booking locked'}`", "`${data.error || 'Refill booking locked'}`")
code = code.replace("`🎉 Refill Booked! ID: ${data.booking.booking_id}`", "`Refill Booked! ID: ${data.booking.booking_id}`")
code = code.replace("'✓ Profile & Gas Provider details updated!'", "'Profile & Gas Provider details updated!'")
code = code.replace("'✓ Family profile updated & ML prediction recalibrated!'", "'Family details updated & ML prediction recalibrated!'")
code = code.replace("toast.innerHTML = `<span>✨</span><span>${message}</span>`;", "toast.innerHTML = `<span>${message}</span>`;")
code = code.replace("nextBtn.innerHTML = 'Calculate & Save Prediction ➔';", "nextBtn.innerHTML = 'Calculate & Save Prediction';")
code = code.replace("`❌ ${data.error || 'Server error saving details'}`", "`${data.error || 'Server error saving details'}`")
code = code.replace("'🎯 Multi-Factor Details Saved! ML model recalibrated.'", "'Multi-Factor Details Saved! ML model recalibrated.'")
code = code.replace("`❌ ${data.error || 'Login failed'}`", "`${data.error || 'Login failed'}`")
code = code.replace("`🎉 ${data.message}`", "`${data.message}`")
code = code.replace("'❌ Login failed. Please check connection.'", "'Login failed. Please check connection.'")
code = code.replace("`❌ ${data.error || 'Registration failed'}`", "`${data.error || 'Registration failed'}`")
code = code.replace("`🎉 Welcome to SmartLPG, ${data.user.full_name}! Account created.`", "`Welcome to SmartLPG, ${data.user.full_name}! Account created.`")
code = code.replace("'❌ Registration failed. Please check connection.'", "'Registration failed. Please check connection.'")
code = code.replace("'👋 Signed out of SmartLPG account.'", "'Signed out of SmartLPG account.'")

# 5. Add Bento Grid Live Demo Logic & Lucide Icon initialization
bento_logic = """
  // ==========================================
  // BENTO GRID LIVE DEMO & LUCIDE ICONS INIT
  // ==========================================
  if (window.lucide) {
    lucide.createIcons();
  }

  const bentoSlider = document.getElementById('bentoSimSlider');
  const bentoBurnVal = document.getElementById('bentoSimBurnVal');
  const bentoDaysVal = document.getElementById('bentoSimDaysVal');

  if (bentoSlider && bentoBurnVal && bentoDaysVal) {
    const updateBentoLiveDemo = () => {
      const burnRate = parseFloat(bentoSlider.value);
      bentoBurnVal.textContent = burnRate.toFixed(2) + ' kg/day';
      // Reserve domestic gas remaining (approx 2.09 kg)
      const days = (2.09 / burnRate).toFixed(1);
      bentoDaysVal.textContent = days + ' Days';
    };
    bentoSlider.addEventListener('input', updateBentoLiveDemo);
    updateBentoLiveDemo();
  }
"""

# Insert inside DOMContentLoaded
assert "document.addEventListener('DOMContentLoaded', () => {" in code
code = code.replace(
    "document.addEventListener('DOMContentLoaded', () => {",
    "document.addEventListener('DOMContentLoaded', () => {" + bento_logic
)

# Also ensure lucide.createIcons() runs when modals open or dynamic DOM renders
code = code.replace(
    "function openModal(id) {",
    "function openModal(id) {\n  setTimeout(() => { if (window.lucide) lucide.createIcons(); }, 10);"
)

with open('frontend/static/js/app.js', 'w', encoding='utf-8') as f:
    f.write(code)

print("Updated frontend/static/js/app.js successfully!")
