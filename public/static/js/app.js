// SmartLPG Core Frontend Application Logic

let currentCylinder = null;
let currentProfile = null;
let activeBooking = null;
let refillHistoryData = [];
let currentChartMode = 'history'; // 'history' or 'projection'
let simFlame = 'Medium';
let simEfficiency = false;

// Safe DOM Helper Functions
const setTxt = (id, val) => {
  const el = document.getElementById(id);
  if (el && val !== undefined && val !== null) el.textContent = val;
};

const setVal = (id, val) => {
  const el = document.getElementById(id);
  if (el && val !== undefined && val !== null) el.value = val;
};

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
  initTheme();
  loadAllData();
  setupEventListeners();
  setupWhatIfSimulator();
  initWizardInteractions();
  goToWizardStep(1);
  initAuthHandlers();
  checkAuthStatus();
  initUsageCalendar();
  initAssistant();
  initLocator();
  initSafetyChecks();
  
  // Refresh cylinder telemetry every 15 seconds
  setInterval(refreshTelemetry, 15000);
});

// Theme Management
function initTheme() {
  const savedTheme = localStorage.getItem('smartlpg_theme') || 'dark';
  document.documentElement.setAttribute('data-theme', savedTheme);
  const themeBtn = document.getElementById('themeToggleBtn');
  if (themeBtn) {
    themeBtn.setAttribute('aria-label', savedTheme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode');
  }
}

function toggleTheme() {
  const current = document.documentElement.getAttribute('data-theme') || 'dark';
  const newTheme = current === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', newTheme);
  localStorage.setItem('smartlpg_theme', newTheme);
  const themeBtn = document.getElementById('themeToggleBtn');
  if (themeBtn) {
    themeBtn.setAttribute('aria-label', newTheme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode');
  }
  // Redraw chart to reflect theme colors
  renderCurrentChart();
}

// Global Data Fetch
async function loadAllData() {
  await Promise.all([
    fetchProfile(),
    fetchCylinderStatus(),
    fetchActiveBooking(),
    fetchRefillHistory(),
    fetchAlerts(),
    fetchIoTTelemetry(),
    fetchUsageCalendar()
  ]);
}

// Fetch Profile
async function fetchProfile() {
  try {
    const res = await fetch('/api/profile');
    if (!res.ok) return;
    const data = await res.json();
    currentProfile = data;
    
    // Header & Meta Elements
    setTxt('agencyDisplay', data.distributor_name);
    setVal('bookConsumerInput', data.consumer_number);
    setVal('bookProviderSelect', data.lpg_provider);
    
    // Fill Profile Modal (Registered User & Gas Provider Details)
    setTxt('profileSummaryName', data.primary_name);
    setTxt('profileSummaryPhone', data.phone);
    setTxt('profileSummaryConsumer', data.consumer_number);

    setVal('profileFullName', data.primary_name);
    setVal('profileMobile', data.phone);
    setVal('profileEmail', data.email);
    setVal('profileAddress', data.address);
    setVal('profileConnectionType', data.connection_type || '14.2 kg Subsidized Domestic (Single Cylinder)');
    setVal('profileProvider', data.lpg_provider);
    setVal('profileConsumerNo', data.consumer_number);
    setVal('profileDistributor', data.distributor_name);
    setVal('profileDistributorPhone', data.distributor_phone || '+91 80 2520 1199');
    setVal('profileLeadTime', data.lead_time_days || 3);
    
    // Fill 5-Step Details Wizard Fields
    if (data.cylinder_capacity) {
      setVal('wizCylinderCapacity', data.cylinder_capacity);
      let matchedPill = false;
      document.querySelectorAll('#capacityPillGroup .cap-pill').forEach(b => {
        if (parseFloat(b.getAttribute('data-cap')) === parseFloat(data.cylinder_capacity)) {
          b.classList.add('active');
          matchedPill = true;
        } else {
          b.classList.remove('active');
        }
      });
      const customCheck = document.getElementById('wizCustomCapCheck');
      const customBox = document.getElementById('wizCustomCapBox');
      const customInput = document.getElementById('wizCustomCapInput');
      if (!matchedPill && customCheck && customBox && customInput) {
        customCheck.checked = true;
        customBox.style.display = 'block';
        customInput.value = data.cylinder_capacity;
      } else if (customCheck && customBox) {
        customCheck.checked = false;
        customBox.style.display = 'none';
      }
    }
    if (data.date_of_last_refill) setVal('wizLastRefillDate', data.date_of_last_refill);
    if (data.current_refill_price) setVal('wizRefillPrice', data.current_refill_price);

    if (data.household_classification) {
      setVal('wizClassification', data.household_classification);
      document.querySelectorAll('#wizClassificationGroup .class-card-item').forEach(c => {
        if (c.getAttribute('data-class') === data.household_classification) {
          c.classList.add('active');
        } else {
          c.classList.remove('active');
        }
      });
    }
    if (data.adults_count) {
      setVal('wizAdultsCount', data.adults_count);
      setTxt('wizAdultsCountVal', data.adults_count);
    }
    if (data.children_count !== undefined) {
      setVal('wizChildrenCount', data.children_count);
      setTxt('wizChildrenCountVal', data.children_count);
    }
    if (data.cooking_meals_per_day) setVal('wizMealsPerDay', data.cooking_meals_per_day);
    if (data.cooking_days_per_week) setVal('wizCookingDays', data.cooking_days_per_week);
    if (data.avg_time_per_meal) {
      const parsedMins = parseInt(String(data.avg_time_per_meal), 10);
      if (!isNaN(parsedMins)) setVal('wizAvgTimeMeal', String(parsedMins));
    }
    if (data.flame_intensity) {
      setVal('wizFlameIntensity', data.flame_intensity);
      document.querySelectorAll('#wizFlameGroup .cap-pill').forEach(b => {
        if (b.getAttribute('data-flame') === data.flame_intensity) {
          b.classList.add('active');
        } else {
          b.classList.remove('active');
        }
      });
    }
    if (data.frequently_cooked_foods !== undefined) {
      const savedFoods = String(data.frequently_cooked_foods || '')
        .split(',')
        .map(s => s.trim())
        .filter(Boolean);
      document.querySelectorAll('#wizFoodsGrid .food-check-card').forEach(card => {
        const cb = card.querySelector('input[type="checkbox"]');
        if (cb) {
          cb.checked = savedFoods.includes(cb.value);
          card.classList.toggle('checked', cb.checked);
        }
      });
    }
    if (data.extra_appliances !== undefined) {
      const savedApps = String(data.extra_appliances || '')
        .split(',')
        .map(s => s.trim())
        .filter(Boolean);
      document.querySelectorAll('#wizAppliancesGrid .food-check-card').forEach(card => {
        const cb = card.querySelector('input[type="checkbox"]');
        if (cb) {
          cb.checked = savedApps.includes(cb.value);
          card.classList.toggle('checked', cb.checked);
        }
      });
    }
    if (data.extra_weekly_hours !== undefined) setVal('wizExtraHours', data.extra_weekly_hours);
    const setWizChecked = (id, val) => {
      const el = document.getElementById(id);
      if (el) {
        el.checked = Boolean(val);
        const card = el.closest('.toggle-card-large');
        if (card) {
          if (el.checked) card.classList.add('checked');
          else card.classList.remove('checked');
        }
      }
    };
    if (data.use_pressure_cooker !== undefined) setWizChecked('wizUsePressureCooker', data.use_pressure_cooker);
    if (data.use_saving_lids !== undefined) setWizChecked('wizUseSavingLids', data.use_saving_lids);
    if (data.cook_in_batches !== undefined) setWizChecked('wizCookInBatches', data.cook_in_batches);
    if (data.reheat_on_stove !== undefined) setWizChecked('wizReheatOnStove', data.reheat_on_stove);

    // Sync simulator inputs if present
    const simFam = document.getElementById('simFamilySize');
    if (simFam) {
      simFam.value = data.family_size || 4;
      setTxt('simFamilyVal', data.family_size || 4);
    }
    const simM = document.getElementById('simMeals');
    if (simM) {
      simM.value = data.cooking_meals_per_day || 3;
      setTxt('simMealsVal', data.cooking_meals_per_day || 3);
    }
    const simH = document.getElementById('simHours');
    if (simH) {
      simH.value = data.daily_cooking_hours || 2.8;
      setTxt('simHoursVal', `${data.daily_cooking_hours || 2.8} hrs`);
    }
    const simC = document.getElementById('simCylinderCap');
    if (simC && data.cylinder_capacity) {
      simC.value = String(data.cylinder_capacity);
    }
  } catch (err) {
    console.error('Error fetching profile:', err);
  }
}

// Fetch Cylinder Status & ML Analytics
async function fetchCylinderStatus() {
  try {
    const res = await fetch('/api/cylinder/current');
    if (!res.ok) return;
    const data = await res.json();
    currentCylinder = data;
    renderCylinderCard(data);
    renderPredictionCard(data);
    renderAlertBanner(data);
    renderForecastSummary(data);
    if (currentChartMode === 'projection') {
      drawDepletionCountdownChart(data);
    }
  } catch (err) {
    console.error('Error fetching cylinder status:', err);
  }
}

function renderCylinderCard(cyl) {
  const pct = Math.min(100, Math.max(0, cyl.percentage_remaining));
  const gasWeight = cyl.current_gas_kg;
  const tareWeight = cyl.tare_weight;
  const grossWeight = cyl.gross_weight;
  
  // Update Cylinder Visual
  const fluid = document.getElementById('cylinderFluid');
  if (fluid) {
    fluid.style.height = `${pct}%`;
    if (pct <= 20) {
      fluid.style.background = 'linear-gradient(180deg, #f43f5e, #be123c)';
      fluid.style.boxShadow = '0 -4px 20px rgba(244, 63, 94, 0.4)';
    } else if (pct <= 45) {
      fluid.style.background = 'linear-gradient(180deg, #f59e0b, #d97706)';
      fluid.style.boxShadow = '0 -4px 20px rgba(245, 158, 11, 0.4)';
    } else {
      fluid.style.background = 'linear-gradient(180deg, #10b981, #059669)';
      fluid.style.boxShadow = '0 -4px 20px rgba(16, 185, 129, 0.4)';
    }
  }
  
  setTxt('gasPercentageVal', `${pct}%`);
  setTxt('navGasLeft', `${pct}%`);
  setTxt('gasWeightVal', `${gasWeight} kg Net LPG`);
  setTxt('grossWeightVal', `${grossWeight} kg`);
  setTxt('tareWeightVal', `${tareWeight} kg`);
  setTxt('cylSerialVal', cyl.cylinder_serial);
  setTxt('cylInstallDateVal', cyl.installed_date);
  
  const statusBadge = document.getElementById('cylinderStatusBadge');
  if (statusBadge) {
    // Status follows the live computed level (the stored label is only set at install time)
    statusBadge.textContent = cyl.is_leak_detected
      ? cyl.status
      : (pct <= 20 ? `Low Gas · ${pct}%` : (pct >= 98 ? 'Active · Full' : `Active · ${pct}%`));
    if (cyl.is_leak_detected) {
      statusBadge.className = 'status-pill';
      statusBadge.style.color = '#f43f5e';
      statusBadge.style.borderColor = 'rgba(244, 63, 94, 0.4)';
      statusBadge.style.background = 'rgba(244, 63, 94, 0.15)';
    } else if (pct <= 20) {
      statusBadge.className = 'status-pill';
      statusBadge.style.color = '#f59e0b';
      statusBadge.style.borderColor = 'rgba(245, 158, 11, 0.4)';
      statusBadge.style.background = 'rgba(245, 158, 11, 0.15)';
    } else {
      statusBadge.className = 'status-pill';
      statusBadge.style.color = '#10b981';
      statusBadge.style.borderColor = 'rgba(16, 185, 129, 0.4)';
      statusBadge.style.background = 'rgba(16, 185, 129, 0.15)';
    }
  }

  // Check Leak State
  const leakBanner = document.getElementById('emergencyLeakBanner');
  if (leakBanner) {
    if (cyl.is_leak_detected) {
      leakBanner.classList.add('active');
    } else {
      leakBanner.classList.remove('active');
    }
  }
}

function renderPredictionCard(cyl) {
  setTxt('predDaysVal', `${cyl.days_remaining} Days`);
  setTxt('predBurnRateVal', `${cyl.daily_burn_rate_kg} kg / day`);
  setTxt('predDailyCostVal', `₹${cyl.daily_cost_inr || (cyl.daily_burn_rate_kg * 60.42).toFixed(2)} / day`);
  setTxt('predDepletionDateVal', cyl.depletion_date_formatted || cyl.depletion_date);
  setTxt('predRecBookingVal', cyl.recommended_booking_date_formatted || cyl.recommended_booking_date);
  setTxt('predConfidenceVal', `🎯 ${cyl.confidence_score}% Confidence`);
  if (cyl.forecast_range) {
    setTxt('predRangeVal', `Likely empty between ${cyl.forecast_range.label}`);
  }
  
  const bookBtn = document.getElementById('quickBookRefillBtn');
  if (bookBtn) {
    if (cyl.refill_needed) {
      bookBtn.innerHTML = `⚡ Book Refill Now (${cyl.days_remaining}d Left)`;
      bookBtn.classList.add('pulse-glow');
    } else {
      bookBtn.innerHTML = `⚡ Book LPG Refill (${cyl.provider || 'Indane'})`;
      bookBtn.classList.remove('pulse-glow');
    }
  }
}

function renderAlertBanner(cyl) {
  const banner = document.getElementById('alertBannerCard');
  if (!banner) return;
  
  if (cyl.refill_needed && !cyl.is_leak_detected) {
    banner.style.display = 'flex';
    setTxt('alertTitleText', cyl.urgency === 'CRITICAL' ? '⚠️ Critical Gas Shortage Warning' : '🔔 LPG Refill Advisory');
    setTxt('alertDescText', cyl.alert_message);
  } else {
    banner.style.display = 'none';
  }
}

// Fetch Active Booking & Tracking
async function fetchActiveBooking() {
  try {
    const res = await fetch('/api/booking/active');
    if (!res.ok) return;
    const data = await res.json();
    activeBooking = data;
    renderTrackingSection(data);
  } catch (err) {
    console.error('Error fetching active booking:', err);
  }
}

function renderTrackingSection(booking) {
  const noBookingBox = document.getElementById('noActiveBookingState');
  const activeBookingBox = document.getElementById('activeBookingState');
  
  // Handle 25-Day Regulatory Inter-Booking Lock Notice
  const lockNotice = document.getElementById('bookingLockNotice');
  const modalLockNotice = document.getElementById('bookingModalLockNotice');
  const confirmBtn = document.getElementById('confirmBookingBtn');
  const elig = booking ? booking.eligibility : null;

  if (elig && !elig.can_book) {
    if (lockNotice) lockNotice.style.display = 'block';
    if (modalLockNotice) modalLockNotice.style.display = 'block';
    setTxt('lockEligibleDate', elig.eligible_date);
    setTxt('modalLockEligibleDate', elig.eligible_date);
    setTxt('lockDaysLeft', elig.days_remaining);
    setTxt('modalLockDaysLeft', elig.days_remaining);

    if (confirmBtn) {
      confirmBtn.disabled = true;
      confirmBtn.innerHTML = `🔒 Refill Locked (${elig.days_remaining}d remaining)`;
    }
  } else {
    if (lockNotice) lockNotice.style.display = 'none';
    if (modalLockNotice) modalLockNotice.style.display = 'none';
    if (confirmBtn) {
      confirmBtn.disabled = false;
      confirmBtn.innerHTML = `Confirm & Book Refill`;
    }
  }

  if (!booking || !booking.booking_id) {
    if (noBookingBox) noBookingBox.style.display = 'block';
    if (activeBookingBox) activeBookingBox.style.display = 'none';
    return;
  }
  
  if (noBookingBox) noBookingBox.style.display = 'none';
  if (activeBookingBox) activeBookingBox.style.display = 'flex';
  
  setTxt('trackBookingIdVal', booking.booking_id);
  setTxt('trackEstDeliveryVal', booking.estimated_delivery_date);
  setTxt('trackAgentNameVal', booking.delivery_agent_name || 'Assigned Partner');
  setTxt('trackAgentPhoneVal', booking.delivery_agent_phone || '--');
  setTxt('trackOtpVal', booking.delivery_otp || '----');
  
  const currentStep = booking.tracking_step || 1;
  for (let i = 1; i <= 5; i++) {
    const stepEl = document.getElementById(`stepItem${i}`);
    if (!stepEl) continue;
    stepEl.classList.remove('completed', 'active');
    if (i < currentStep) {
      stepEl.classList.add('completed');
    } else if (i === currentStep) {
      stepEl.classList.add('active');
    }
  }
  
  const advanceBtn = document.getElementById('advanceStatusBtn');
  if (advanceBtn) {
    if (currentStep >= 5) {
      advanceBtn.textContent = '✓ Delivered & Installed (Click to Restart)';
      advanceBtn.disabled = false;
    } else {
      const stepNames = ['Confirm Order', 'Dispatch Cylinder', 'Out for Delivery', 'Deliver & Mount Cylinder'];
      const stepIdx = Math.min(stepNames.length - 1, Math.max(0, currentStep - 1));
      advanceBtn.textContent = `▶ Advance to: ${stepNames[stepIdx]}`;
      advanceBtn.disabled = false;
    }
  }
}

// Advance Booking Step (Simulation)
async function advanceTrackingStatus() {
  if (!activeBooking || !activeBooking.booking_id) {
    await fetchActiveBooking();
    if (!activeBooking || !activeBooking.booking_id) {
      showToast('No active booking found to advance.');
      return;
    }
  }
  const advanceBtn = document.getElementById('advanceStatusBtn');
  if (advanceBtn) advanceBtn.disabled = true;
  try {
    const res = await fetch(`/api/booking/advance-step/${activeBooking.booking_id}`, { method: 'POST' });
    const data = await res.json();
    if (!res.ok) {
      showToast(`❌ ${data.error || 'Could not advance delivery status'}`);
      return;
    }
    if (data.reset) {
      showToast('Refill cycle finished! Demo restarted to Step 1.');
    } else {
      showToast(`Order updated to: ${data.status}`);
    }
    await fetchActiveBooking();
    await fetchCylinderStatus();
    await fetchRefillHistory();
    await fetchAlerts();
  } catch (err) {
    console.error('Error advancing tracking:', err);
    showToast('❌ Could not update delivery status. Please check connection.');
  } finally {
    if (advanceBtn) advanceBtn.disabled = false;
  }
}

// Reset Demo Booking & Telemetry
async function resetTrackingDemo() {
  try {
    const res = await fetch('/api/booking/reset-demo', { method: 'POST' });
    const data = await res.json();
    if (data.success) {
      showToast('Demo reset to Step 1 (Order Booked). Reserve fuel: 2.45 kg');
      await fetchActiveBooking();
      await fetchCylinderStatus();
      await fetchRefillHistory();
      await fetchAlerts();
    }
  } catch (err) {
    console.error('Error resetting tracking demo:', err);
  }
}

// Fetch Refill History
async function fetchRefillHistory() {
  try {
    const res = await fetch('/api/refills');
    if (!res.ok) return;
    const data = await res.json();
    refillHistoryData = data.history || [];
    renderRefillHistoryTable(refillHistoryData);
    renderRefillMetrics(data.metrics);
    renderCurrentChart();
  } catch (err) {
    console.error('Error fetching refills:', err);
  }
}

function renderRefillHistoryTable(rows) {
  const tbody = document.getElementById('refillHistoryTbody');
  if (!tbody) return;
  tbody.innerHTML = '';
  
  rows.forEach(r => {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td class="tabular-nums"><strong>${r.booking_id}</strong></td>
      <td class="tabular-nums">${r.booking_date}</td>
      <td class="tabular-nums">${r.delivery_date}</td>
      <td>${r.provider}</td>
      <td class="num-col tabular-nums">₹${r.amount_paid.toFixed(2)}</td>
      <td class="num-col tabular-nums"><strong>${r.days_lasted} Days</strong></td>
      <td class="num-col tabular-nums">${r.avg_daily_consumption.toFixed(3)} kg/d</td>
      <td><span class="badge-status delivered">${r.status}</span></td>
    `;
    tbody.appendChild(tr);
  });
}

function renderRefillMetrics(m) {
  if (!m) return;
  setTxt('metricTotalRefills', m.total_refills);
  setTxt('metricTotalSpent', `₹${m.total_spent_inr.toLocaleString()}`);
  setTxt('metricAvgCycle', `${m.avg_cycle_days} Days`);
  setTxt('metricAvgBurn', `${m.avg_burn_rate_kg} kg/d`);
}

// Chart Rendering Router
function renderCurrentChart() {
  if (currentChartMode === 'projection' && currentCylinder) {
    drawDepletionCountdownChart(currentCylinder);
  } else {
    drawConsumptionChart(refillHistoryData);
  }
}

// Mode 1: Historical Duration Chart
function drawConsumptionChart(history) {
  const canvas = document.getElementById('consumptionChartCanvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  
  const rect = canvas.getBoundingClientRect();
  canvas.width = rect.width * window.devicePixelRatio;
  canvas.height = rect.height * window.devicePixelRatio;
  ctx.scale(window.devicePixelRatio, window.devicePixelRatio);
  
  const w = rect.width;
  const h = rect.height;
  ctx.clearRect(0, 0, w, h);
  
  setTxt('chartCaptionText', '● Durations reflect actual days lasted per 14.2 kg cylinder');
  
  if (!history || history.length === 0) return;
  
  const padding = { top: 25, right: 30, bottom: 40, left: 45 };
  const graphW = w - padding.left - padding.right;
  const graphH = h - padding.top - padding.bottom;
  
  const isLight = document.documentElement.getAttribute('data-theme') === 'light';
  const gridColor = isLight ? 'rgba(15, 23, 42, 0.08)' : 'rgba(255, 255, 255, 0.06)';
  const axisLabelColor = isLight ? '#64748B' : '#94A3B8';
  const valueLabelColor = isLight ? '#0F172A' : '#F8FAFC';
  const pointBorderColor = isLight ? '#FFFFFF' : '#11131A';
  const lineAccent = isLight ? '#0D9488' : '#14B8A6';

  // Grid lines
  ctx.strokeStyle = gridColor;
  ctx.lineWidth = 1;
  const numGridLines = 4;
  for (let i = 0; i <= numGridLines; i++) {
    const y = padding.top + (graphH / numGridLines) * i;
    ctx.beginPath();
    ctx.moveTo(padding.left, y);
    ctx.lineTo(w - padding.right, y);
    ctx.stroke();
    
    ctx.fillStyle = axisLabelColor;
    ctx.font = '10.5px Plus Jakarta Sans';
    ctx.textAlign = 'right';
    const val = Math.round(40 - (40 / numGridLines) * i);
    ctx.fillText(`${val}d`, padding.left - 8, y + 4);
  }
  
  const sorted = [...history].reverse();
  const stepX = graphW / (sorted.length - 1 || 1);
  const maxDays = 40;
  
  // Area gradient
  const grad = ctx.createLinearGradient(0, padding.top, 0, h - padding.bottom);
  grad.addColorStop(0, isLight ? 'rgba(13, 148, 136, 0.24)' : 'rgba(20, 184, 166, 0.26)');
  grad.addColorStop(1, isLight ? 'rgba(13, 148, 136, 0.0)' : 'rgba(20, 184, 166, 0.0)');
  
  ctx.beginPath();
  sorted.forEach((pt, i) => {
    const x = padding.left + i * stepX;
    const y = padding.top + graphH * (1 - pt.days_lasted / maxDays);
    if (i === 0) {
      ctx.moveTo(x, y);
    } else {
      ctx.lineTo(x, y);
    }
  });
  
  ctx.strokeStyle = lineAccent;
  ctx.lineWidth = 2.5;
  ctx.stroke();
  
  ctx.lineTo(padding.left + (sorted.length - 1) * stepX, h - padding.bottom);
  ctx.lineTo(padding.left, h - padding.bottom);
  ctx.closePath();
  ctx.fillStyle = grad;
  ctx.fill();
  
  // Points
  sorted.forEach((pt, i) => {
    const x = padding.left + i * stepX;
    const y = padding.top + graphH * (1 - pt.days_lasted / maxDays);
    
    ctx.beginPath();
    ctx.arc(x, y, 4.5, 0, Math.PI * 2);
    ctx.fillStyle = lineAccent;
    ctx.fill();
    ctx.lineWidth = 2;
    ctx.strokeStyle = pointBorderColor;
    ctx.stroke();
    
    ctx.fillStyle = axisLabelColor;
    ctx.font = '11px Plus Jakarta Sans';
    ctx.textAlign = 'center';
    const dateLabel = pt.booking_date.substring(5);
    ctx.fillText(dateLabel, x, h - padding.bottom + 20);
    
    ctx.fillStyle = valueLabelColor;
    ctx.font = '600 11px Outfit';
    ctx.fillText(`${pt.days_lasted}d`, x, y - 10);
  });
}

// Mode 2: Live Depletion Countdown & Buffer Curve
function drawDepletionCountdownChart(cyl) {
  const canvas = document.getElementById('consumptionChartCanvas');
  if (!canvas) return;
  const ctx = canvas.getContext('2d');
  
  const rect = canvas.getBoundingClientRect();
  canvas.width = rect.width * window.devicePixelRatio;
  canvas.height = rect.height * window.devicePixelRatio;
  ctx.scale(window.devicePixelRatio, window.devicePixelRatio);
  
  const w = rect.width;
  const h = rect.height;
  ctx.clearRect(0, 0, w, h);
  
  setTxt('chartCaptionText', `● Day-by-day forecast from ${cyl.current_gas_kg} kg to 0 kg, including festivals & events. Safe buffer: ≤ ${cyl.lead_time_days} days.`);
  
  const padding = { top: 25, right: 30, bottom: 40, left: 45 };
  const graphW = w - padding.left - padding.right;
  const graphH = h - padding.top - padding.bottom;
  
  const series = Array.isArray(cyl.forecast_series) ? cyl.forecast_series : null;
  const totalDays = series && series.length ? series.length : Math.max(5, Math.ceil(cyl.days_remaining));
  const maxGas = Math.max(3.0, cyl.current_gas_kg * 1.2);
  const burnRate = cyl.daily_burn_rate_kg || 0.42;
  const leadTime = cyl.lead_time_days || 3;
  
  const isLight = document.documentElement.getAttribute('data-theme') === 'light';
  const gridColor = isLight ? 'rgba(15, 23, 42, 0.08)' : 'rgba(255, 255, 255, 0.06)';
  const axisLabelColor = isLight ? '#64748B' : '#94A3B8';
  const valueLabelColor = isLight ? '#0F172A' : '#F8FAFC';
  const pointBorderColor = isLight ? '#FFFFFF' : '#11131A';
  const curveColor = isLight ? '#0D9488' : '#14B8A6';

  // Grid
  ctx.strokeStyle = gridColor;
  ctx.lineWidth = 1;
  for (let i = 0; i <= 4; i++) {
    const y = padding.top + (graphH / 4) * i;
    ctx.beginPath();
    ctx.moveTo(padding.left, y);
    ctx.lineTo(w - padding.right, y);
    ctx.stroke();
    
    const kgVal = (maxGas * (1 - i / 4)).toFixed(1);
    ctx.fillStyle = axisLabelColor;
    ctx.font = '10.5px Plus Jakarta Sans';
    ctx.textAlign = 'right';
    ctx.fillText(`${kgVal}kg`, padding.left - 8, y + 4);
  }
  
  // Safe buffer threshold area (Days <= leadTime)
  const bufferStartX = padding.left + graphW * Math.max(0, (totalDays - leadTime) / totalDays);
  ctx.fillStyle = 'rgba(239, 68, 68, 0.09)';
  ctx.fillRect(bufferStartX, padding.top, w - padding.right - bufferStartX, graphH);
  
  // Buffer Label
  ctx.fillStyle = '#EF4444';
  ctx.font = '700 10px Plus Jakarta Sans';
  ctx.textAlign = 'center';
  ctx.fillText('CRITICAL LEAD BUFFER', (bufferStartX + w - padding.right) / 2, padding.top + 14);
  
  // Draw Countdown Curve
  const points = [];
  for (let d = 0; d <= totalDays; d++) {
    const gasRem = series
      ? (d === 0 ? cyl.current_gas_kg : Math.max(0, series[d - 1].remaining_kg))
      : Math.max(0, cyl.current_gas_kg - d * burnRate);
    const x = padding.left + (d / totalDays) * graphW;
    const y = padding.top + graphH * (1 - gasRem / maxGas);
    points.push({ x, y, day: d, gas: gasRem });
  }
  
  // Gradient fill
  const grad = ctx.createLinearGradient(0, padding.top, 0, h - padding.bottom);
  grad.addColorStop(0, isLight ? 'rgba(13, 148, 136, 0.24)' : 'rgba(20, 184, 166, 0.25)');
  grad.addColorStop(1, isLight ? 'rgba(13, 148, 136, 0.0)' : 'rgba(20, 184, 166, 0.0)');
  
  ctx.beginPath();
  points.forEach((pt, i) => {
    if (i === 0) ctx.moveTo(pt.x, pt.y);
    else ctx.lineTo(pt.x, pt.y);
  });
  ctx.strokeStyle = curveColor;
  ctx.lineWidth = 2.5;
  ctx.stroke();
  
  ctx.lineTo(points[points.length - 1].x, h - padding.bottom);
  ctx.lineTo(padding.left, h - padding.bottom);
  ctx.closePath();
  ctx.fillStyle = grad;
  ctx.fill();
  
  // Plotted points
  points.forEach((pt, i) => {
    ctx.beginPath();
    ctx.arc(pt.x, pt.y, i === 0 ? 5.5 : 3.5, 0, Math.PI * 2);
    ctx.fillStyle = i === 0 ? '#10B981' : (pt.gas <= 0.2 ? '#EF4444' : curveColor);
    ctx.fill();
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = pointBorderColor;
    ctx.stroke();
    
    // Label day (thinned so long forecasts stay readable)
    const labelStep = Math.max(1, Math.ceil(totalDays / 10));
    if (pt.day % labelStep === 0 || i === points.length - 1) {
      ctx.fillStyle = axisLabelColor;
      ctx.font = '10px Plus Jakarta Sans';
      ctx.textAlign = 'center';
      ctx.fillText(`+${pt.day}d`, pt.x, h - padding.bottom + 18);
    }
    
    // Weight value on key points
    if (i === 0 || i === points.length - 1 || pt.day === totalDays - leadTime) {
      ctx.fillStyle = valueLabelColor;
      ctx.font = '600 10px Outfit';
      ctx.fillText(`${pt.gas.toFixed(1)}kg`, pt.x, pt.y - 10);
    }
  });
}

// Enhanced What-If ML Simulator
function setupWhatIfSimulator() {
  const familySlider = document.getElementById('simFamilySize');
  const mealsSlider = document.getElementById('simMeals');
  const hoursSlider = document.getElementById('simHours');
  const capSelect = document.getElementById('simCylinderCap');
  const effToggle = document.getElementById('simEfficiencyMode');
  
  if (!familySlider || !mealsSlider || !hoursSlider) return;
  
  let debounceTimer = null;

  // Real-time dynamic calculation function (instant client-side + debounced ML API confirmation)
  const updateSim = () => {
    const fam = parseInt(familySlider.value) || 4;
    const meals = parseInt(mealsSlider.value) || 3;
    const hrs = parseFloat(hoursSlider.value) || 2.5;
    const cap = parseFloat(capSelect?.value || '14.2');

    // 1. Instant dynamic numerical label updates (changes as slider moves)
    setTxt('simFamilyVal', fam);
    setTxt('simMealsVal', meals);
    setTxt('simHoursVal', `${hrs.toFixed(1)} hrs`);

    // 2. Instant client-side dynamic preview (0ms latency for smooth 60fps sliding)
    const flameMult = simFlame === 'High' ? 1.25 : (simFlame === 'Low' ? 0.78 : 1.0);
    const effMult = simEfficiency ? 0.85 : 1.0;
    const instantBurn = Math.max(0.12, (0.055 * fam + 0.045 * meals + 0.08 * hrs) * flameMult * effMult);
    const instantDays = (cap / instantBurn).toFixed(1);
    const refillPrice = cap === 14.2 ? 858.0 : (cap === 5.0 ? 320.0 : 1650.0);
    const instantDailyCost = (instantBurn * (refillPrice / cap)).toFixed(2);
    const instantMonthly = Math.round(instantDailyCost * 30);

    setTxt('simResultBurnRate', `${instantBurn.toFixed(2)} kg/d`);
    setTxt('simResultLongevity', `~${instantDays} Days`);
    setTxt('simResultDailyCost', `₹${instantDailyCost}/d`);
    setTxt('simResultMonthly', `₹${instantMonthly} / Mo`);

    // 3. Debounced query to server ML model to confirm exact model predictions & confidence
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(async () => {
      try {
        const res = await fetch('/api/predict/what-if', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            family_size: fam,
            meals_per_day: meals,
            cooking_hours: hrs,
            cylinder_capacity: cap,
            flame_intensity: simFlame,
            efficiency_mode: simEfficiency,
            refill_price: refillPrice
          })
        });
        if (!res.ok) return;
        const data = await res.json();
        setTxt('simResultBurnRate', `${data.predicted_burn_rate_kg} kg/d`);
        setTxt('simResultLongevity', `~${data.estimated_cylinder_life_days} Days`);
        setTxt('simResultDailyCost', `₹${data.daily_cost_inr}/d`);
        setTxt('simResultMonthly', `₹${data.monthly_cost_inr} / Mo`);
        setTxt('simConfidenceBadge', `🎯 ${data.confidence_score}% Confidence`);
      } catch (err) {
        console.error('Error querying what-if ML model:', err);
      }
    }, 150);
  };

  // Flame pill buttons
  document.querySelectorAll('#simFlameGroup .flame-pill-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#simFlameGroup .flame-pill-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      simFlame = btn.getAttribute('data-flame') || 'Medium';
      updateSim();
    });
  });

  // Efficiency mode toggle
  effToggle?.addEventListener('change', (e) => {
    simEfficiency = e.target.checked;
    updateSim();
  });

  // Cylinder capacity dropdown
  capSelect?.addEventListener('change', updateSim);

  // Bind both 'input' and 'change' events to sliders for instant reactivity
  ['input', 'change'].forEach(evt => {
    familySlider.addEventListener(evt, updateSim);
    mealsSlider.addEventListener(evt, updateSim);
    hoursSlider.addEventListener(evt, updateSim);
  });

  // Trigger initial calculation
  updateSim();
}

// Fetch Alerts
async function fetchAlerts() {
  try {
    const res = await fetch('/api/alerts');
    if (!res.ok) return;
    const data = await res.json();
    const bellBadge = document.getElementById('unreadAlertsBadge');
    if (bellBadge) {
      bellBadge.textContent = data.unread_count;
      bellBadge.style.display = data.unread_count > 0 ? 'flex' : 'none';
    }
    renderAlertsList(data.alerts);
  } catch (err) {
    console.error('Error fetching alerts:', err);
  }
}

function renderAlertsList(alerts) {
  const container = document.getElementById('alertsListContainer');
  if (!container) return;
  container.innerHTML = '';
  
  if (!alerts || alerts.length === 0) {
    container.innerHTML = '<div style="padding: 20px; text-align: center; color: var(--text-muted);">No new alerts</div>';
    return;
  }
  
  alerts.forEach(a => {
    const item = document.createElement('div');
    item.style.padding = '12px 16px';
    item.style.borderBottom = '1px solid rgba(255,255,255,0.06)';
    item.style.fontSize = '13px';
    
    const icon = a.alert_type === 'critical' ? '🚨' : (a.alert_type === 'warning' ? '⚠️' : 'ℹ️');
    item.innerHTML = `
      <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
        <strong style="color:var(--text-primary);">${icon} ${a.title}</strong>
        <span style="font-size:11px; color:var(--text-muted);">${a.created_at.substring(11, 16)}</span>
      </div>
      <div style="color:var(--text-secondary); font-size:12.5px;">${a.message}</div>
    `;
    container.appendChild(item);
  });
}

// IoT Telemetry & Sandbox Controls
async function fetchIoTTelemetry() {
  try {
    const res = await fetch('/api/iot/telemetry');
    if (!res.ok) return;
    const data = await res.json();
    if (data) {
      setTxt('iotGrossWeightVal', `${data.gross_weight} kg`);
      setTxt('iotNetWeightVal', `${data.net_lpg_weight} kg`);
      setTxt('iotBatteryVal', `${data.battery_level}%`);
    }
  } catch (err) {
    console.error('Error fetching telemetry:', err);
  }
}

async function refreshTelemetry() {
  await fetchCylinderStatus();
  await fetchIoTTelemetry();
}

async function simulateCookingAction() {
  try {
    const res = await fetch('/api/iot/simulate-cooking', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ hours: 1.0, intensity: 'Medium' })
    });
    const data = await res.json();
    showToast(data.message);
    await fetchCylinderStatus();
    await fetchIoTTelemetry();
  } catch (err) {
    console.error('Error simulating cooking:', err);
  }
}

async function simulateLeakAction() {
  const isLeak = currentCylinder && currentCylinder.is_leak_detected;
  try {
    const res = await fetch('/api/iot/simulate-leak', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ active: !isLeak })
    });
    const data = await res.json();
    showToast(data.message);
    await fetchCylinderStatus();
    await fetchAlerts();
  } catch (err) {
    console.error('Error simulating leak:', err);
  }
}

async function resetCylinderAction() {
  if (!confirm('Mount and install a brand new 14.2 kg LPG cylinder?')) return;
  try {
    const res = await fetch('/api/iot/reset-cylinder', { method: 'POST' });
    const data = await res.json();
    showToast(`New cylinder installed (${data.serial})`);
    await fetchCylinderStatus();
    await fetchIoTTelemetry();
    await fetchAlerts();
  } catch (err) {
    console.error('Error resetting cylinder:', err);
  }
}

// Official Audit Report Generator
function populateAndOpenAuditReport() {
  if (!currentProfile || !currentCylinder) {
    showToast('Loading data, please wait...');
    return;
  }
  
  setTxt('reportAuditDate', new Date().toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }));
  setTxt('reportConsumerName', currentProfile.primary_name);
  setTxt('reportConsumerId', currentProfile.consumer_number);
  setTxt('reportAddress', currentProfile.address);
  setTxt('reportProvider', currentProfile.lpg_provider);
  setTxt('reportDistributor', currentProfile.distributor_name);
  
  setTxt('reportGrossWeight', `${currentCylinder.gross_weight || (currentCylinder.tare_weight + currentCylinder.current_gas_kg).toFixed(2)} kg`);
  setTxt('reportNetLpg', `${currentCylinder.current_gas_kg} kg`);
  setTxt('reportDaysRemaining', `${currentCylinder.days_remaining} Days`);
  setTxt('reportDailyBurn', `${currentCylinder.daily_burn_rate_kg} kg/d`);
  
  setTxt('reportConfidence', `${currentCylinder.confidence_score}%`);
  setTxt('reportDepletionDate', currentCylinder.depletion_date_formatted || currentCylinder.depletion_date);
  setTxt('reportBookingDate', currentCylinder.recommended_booking_date_formatted || currentCylinder.recommended_booking_date);
  
  const tbody = document.getElementById('reportHistoryTbody');
  if (tbody && refillHistoryData) {
    tbody.innerHTML = '';
    refillHistoryData.slice(0, 5).forEach(r => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td class="tabular-nums"><strong>${r.booking_id}</strong></td>
        <td class="tabular-nums">${r.booking_date}</td>
        <td class="tabular-nums">${r.delivery_date}</td>
        <td class="num-col tabular-nums">₹${r.amount_paid.toFixed(2)}</td>
        <td class="num-col tabular-nums">${r.days_lasted} Days</td>
        <td class="num-col tabular-nums">${r.avg_daily_consumption.toFixed(3)} kg/d</td>
      `;
      tbody.appendChild(tr);
    });
  }
  
  openModal('auditReportModal');
}

// Modal Handlers & Forms
function setupEventListeners() {
  // Theme Toggle
  document.getElementById('themeToggleBtn')?.addEventListener('click', toggleTheme);
  
  // Modals
  document.getElementById('quickBookRefillBtn')?.addEventListener('click', () => openModal('bookingModal'));
  document.getElementById('openProfileModalBtn')?.addEventListener('click', () => openModal('profileModal'));
  document.getElementById('openFamilyModalBtn')?.addEventListener('click', () => {
    goToWizardStep(1);
    openModal('familyModal');
  });
  document.getElementById('alertsBellBtn')?.addEventListener('click', () => openModal('alertsModal'));
  document.getElementById('openAuditReportBtn')?.addEventListener('click', populateAndOpenAuditReport);

  // Chart Tabs
  document.getElementById('tabChartHistory')?.addEventListener('click', (e) => {
    document.getElementById('tabChartHistory').classList.add('active');
    document.getElementById('tabChartProjection').classList.remove('active');
    currentChartMode = 'history';
    drawConsumptionChart(refillHistoryData);
  });
  
  document.getElementById('tabChartProjection')?.addEventListener('click', (e) => {
    document.getElementById('tabChartProjection').classList.add('active');
    document.getElementById('tabChartHistory').classList.remove('active');
    currentChartMode = 'projection';
    if (currentCylinder) {
      drawDepletionCountdownChart(currentCylinder);
    }
  });

  // Close Modals
  document.querySelectorAll('.close-modal-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
      const modal = e.target.closest('.modal-backdrop');
      if (modal) modal.classList.remove('open');
    });
  });
  
  // Backdrop click to close
  document.querySelectorAll('.modal-backdrop').forEach(modal => {
    modal.addEventListener('click', (e) => {
      if (e.target === modal) modal.classList.remove('open');
    });
  });

  // Escape key closes open modals
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      document.querySelectorAll('.modal-backdrop.open').forEach(m => m.classList.remove('open'));
    }
  });
  
  // One-Click Refill Booking Submit Form
  document.getElementById('bookingForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const provider = document.getElementById('bookProviderSelect').value;
    const payment = document.getElementById('bookPaymentSelect').value;
    
    try {
      const res = await fetch('/api/booking/create', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider, payment_mode: payment })
      });
      const data = await res.json();
      if (!res.ok) {
        showToast(`❌ ${data.error || 'Refill booking locked'}`);
        await fetchActiveBooking();
        return;
      }
      closeModal('bookingModal');
      showToast(`🎉 Refill Booked! ID: ${data.booking.booking_id}`);
      await fetchActiveBooking();
      await fetchCylinderStatus();
      await fetchAlerts();
    } catch (err) {
      console.error('Error creating booking:', err);
      showToast('❌ Could not create booking. Please check connection.');
    }
  });

  // Landing Page Start Prediction CTA
  document.getElementById('heroStartPredictionBtn')?.addEventListener('click', () => {
    goToWizardStep(1);
    openModal('familyModal');
  });

  // Fast forward 25 days demo button
  document.getElementById('fastForwardBookingBtn')?.addEventListener('click', fastForward25DaysDemo);

  // 5-Step Details Wizard Form Submission
  document.getElementById('wizardDetailsForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    await saveWizardDetails();
  });
  
  // Profile Update Form (Registered User & Gas Provider Details)
  document.getElementById('profileForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const payload = {
      primary_name: document.getElementById('profileFullName').value,
      phone: document.getElementById('profileMobile').value,
      email: document.getElementById('profileEmail').value,
      connection_type: document.getElementById('profileConnectionType').value,
      address: document.getElementById('profileAddress').value,
      lpg_provider: document.getElementById('profileProvider').value,
      consumer_number: document.getElementById('profileConsumerNo').value,
      distributor_name: document.getElementById('profileDistributor').value,
      distributor_phone: document.getElementById('profileDistributorPhone').value,
      lead_time_days: parseInt(document.getElementById('profileLeadTime').value || 3, 10)
    };
    
    try {
      const res = await fetch('/api/profile', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok || data.status === 'failed') {
        showToast(`❌ ${data.error || 'Failed to save profile details'}`);
        return;
      }
      closeModal('profileModal');
      showToast('✓ Profile & Gas Provider details updated!');
      await fetchProfile();
      await fetchCylinderStatus();
    } catch (err) {
      console.error('Error updating profile:', err);
      showToast('❌ Failed to update profile. Please check connection.');
    }
  });
  
  // Stepper advance and demo reset buttons
  document.getElementById('advanceStatusBtn')?.addEventListener('click', advanceTrackingStatus);
  document.getElementById('resetTrackingBtn')?.addEventListener('click', resetTrackingDemo);
}

function openModal(id) {
  const m = document.getElementById(id);
  if (m) m.classList.add('open');
}

function closeModal(id) {
  const m = document.getElementById(id);
  if (m) m.classList.remove('open');
}

// Toast Helper
function showToast(message) {
  const container = document.getElementById('toastContainer');
  if (!container) return;
  const toast = document.createElement('div');
  toast.className = 'toast-msg';
  toast.innerHTML = `<span>✨</span><span>${message}</span>`;
  container.appendChild(toast);
  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateY(10px)';
    setTimeout(() => toast.remove(), 300);
  }, 4000);
}

// ==========================================
// 5-STEP DETAILS WIZARD LOGIC (MULTI-FACTOR ML MODEL)
// ==========================================

const wizardStepMeta = {
  1: {
    title: 'Cylinder & Refill Details',
    subtitle: 'Select cylinder capacity, refill cost, and date of last refill.',
    progress: '20%'
  },
  2: {
    title: 'Household Size & Composition',
    subtitle: 'How many adults and children share this gas cylinder?',
    progress: '40%'
  },
  3: {
    title: 'Cooking Habits & Food Types',
    subtitle: 'Frequency, duration, and specific foods cooked routinely.',
    progress: '60%'
  },
  4: {
    title: 'Extra Gas Appliances & Usages',
    subtitle: 'Water heating, commercial cooking, or outdoor gas appliances.',
    progress: '80%'
  },
  5: {
    title: 'Efficiency Habits & Lifestyle',
    subtitle: 'Energy saving practices and meal preparation behaviors.',
    progress: '100%'
  }
};

let currentWizardStep = 1;

function goToWizardStep(step) {
  if (step < 1) step = 1;
  if (step > 5) step = 5;
  currentWizardStep = step;

  const meta = wizardStepMeta[step];
  setTxt('wizardStepNum', step);
  setTxt('wizardStepTitle', meta.title);
  setTxt('wizardStepSubtitle', meta.subtitle);

  const fill = document.getElementById('wizardProgressFill');
  if (fill) fill.style.width = meta.progress;

  for (let s = 1; s <= 5; s++) {
    const pane = document.getElementById(`wizardStepPane${s}`);
    if (pane) pane.style.display = s === step ? 'block' : 'none';
  }

  const backBtn = document.getElementById('wizBackBtn');
  if (backBtn) {
    backBtn.disabled = (step === 1);
  }

  const nextBtn = document.getElementById('wizNextBtn');
  if (nextBtn) {
    if (step === 5) {
      nextBtn.innerHTML = 'Calculate & Save Prediction ➔';
      nextBtn.className = 'wizard-next-btn btn-primary';
    } else {
      nextBtn.innerHTML = 'Next Step &gt;';
      nextBtn.className = 'wizard-next-btn';
    }
  }
}

function adjustWizCounter(type, delta) {
  if (type === 'adults') {
    const input = document.getElementById('wizAdultsCount');
    let val = parseInt(input?.value || 2, 10) + delta;
    if (val < 1) val = 1;
    if (val > 20) val = 20;
    if (input) input.value = val;
    setTxt('wizAdultsCountVal', val);
  } else if (type === 'children') {
    const input = document.getElementById('wizChildrenCount');
    let val = parseInt(input?.value || 0, 10) + delta;
    if (val < 0) val = 0;
    if (val > 20) val = 20;
    if (input) input.value = val;
    setTxt('wizChildrenCountVal', val);
  }
}
window.adjustWizCounter = adjustWizCounter;

function initWizardInteractions() {
  // Step 1: Capacity Pills
  document.querySelectorAll('#capacityPillGroup .cap-pill').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#capacityPillGroup .cap-pill').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const cap = btn.getAttribute('data-cap');
      setVal('wizCylinderCapacity', cap);
      const customCheck = document.getElementById('wizCustomCapCheck');
      if (customCheck) customCheck.checked = false;
      const customBox = document.getElementById('wizCustomCapBox');
      if (customBox) customBox.style.display = 'none';
    });
  });

  // Step 1: Custom Capacity Checkbox
  const customCheck = document.getElementById('wizCustomCapCheck');
  const customBox = document.getElementById('wizCustomCapBox');
  const customInput = document.getElementById('wizCustomCapInput');
  customCheck?.addEventListener('change', (e) => {
    if (e.target.checked) {
      if (customBox) customBox.style.display = 'block';
      document.querySelectorAll('#capacityPillGroup .cap-pill').forEach(b => b.classList.remove('active'));
      if (customInput && customInput.value) {
        setVal('wizCylinderCapacity', customInput.value);
      }
    } else {
      if (customBox) customBox.style.display = 'none';
      const defPill = document.querySelector('#capacityPillGroup .cap-pill[data-cap="14.2"]');
      if (defPill) {
        defPill.classList.add('active');
        setVal('wizCylinderCapacity', '14.2');
      }
    }
  });
  customInput?.addEventListener('input', (e) => {
    if (e.target.value) setVal('wizCylinderCapacity', e.target.value);
  });

  // Step 2: Household Classification Cards
  document.querySelectorAll('#wizClassificationGroup .class-card-item').forEach(card => {
    card.addEventListener('click', () => {
      document.querySelectorAll('#wizClassificationGroup .class-card-item').forEach(c => c.classList.remove('active'));
      card.classList.add('active');
      const cls = card.getAttribute('data-class');
      setVal('wizClassification', cls);
      const adults = card.getAttribute('data-adults');
      const children = card.getAttribute('data-children');
      if (adults) {
        setVal('wizAdultsCount', adults);
        setTxt('wizAdultsCountVal', adults);
      }
      if (children !== null && children !== undefined) {
        setVal('wizChildrenCount', children);
        setTxt('wizChildrenCountVal', children);
      }
    });
  });

  // Step 3: Cooking Flame Intensity
  document.querySelectorAll('#wizFlameGroup .cap-pill').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('#wizFlameGroup .cap-pill').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      const flame = btn.getAttribute('data-flame');
      setVal('wizFlameIntensity', flame);
    });
  });

  // Step 3 & 4: Food & Appliance Checkbox Cards
  document.querySelectorAll('.food-check-card').forEach(label => {
    const check = label.querySelector('input[type="checkbox"]');
    if (check) {
      check.addEventListener('change', () => {
        if (check.checked) label.classList.add('checked');
        else label.classList.remove('checked');
      });
    }
  });

  // Step 5: Large Toggle Cards
  document.querySelectorAll('.toggle-card-large').forEach(label => {
    const check = label.querySelector('input[type="checkbox"]');
    if (check) {
      check.addEventListener('change', () => {
        if (check.checked) label.classList.add('checked');
        else label.classList.remove('checked');
      });
    }
  });

  // Wizard Navigation Buttons
  document.getElementById('wizBackBtn')?.addEventListener('click', () => {
    if (currentWizardStep > 1) {
      goToWizardStep(currentWizardStep - 1);
    }
  });

  document.getElementById('wizNextBtn')?.addEventListener('click', () => {
    if (currentWizardStep < 5) {
      goToWizardStep(currentWizardStep + 1);
    } else {
      saveWizardDetails();
    }
  });
}

// Save Multi-Factor Wizard Details and Calibrate Prediction
async function saveWizardDetails() {
  const cap = parseFloat(document.getElementById('wizCylinderCapacity')?.value || 14.2);
  const lastRefillDate = document.getElementById('wizLastRefillDate')?.value || '';
  const refillPrice = parseFloat(document.getElementById('wizRefillPrice')?.value || 858.0);
  const classification = document.getElementById('wizClassification')?.value || 'Family Household';
  const adults = parseInt(document.getElementById('wizAdultsCount')?.value || 2, 10);
  const children = parseInt(document.getElementById('wizChildrenCount')?.value || 2, 10);
  const familySize = adults + children;
  const mealsPerDay = parseInt(document.getElementById('wizMealsPerDay')?.value || 3, 10);
  const cookingDays = parseInt(document.getElementById('wizCookingDays')?.value || 7, 10);
  const avgTime = parseInt(document.getElementById('wizAvgTimeMeal')?.value || 20, 10);
  const flameIntensity = document.getElementById('wizFlameIntensity')?.value || 'Medium Flame';

  // Frequently cooked foods
  const foods = [];
  document.querySelectorAll('#wizFoodsGrid input[type="checkbox"]:checked').forEach(c => foods.push(c.value));

  // Extra appliances
  const appliances = [];
  document.querySelectorAll('#wizAppliancesGrid input[type="checkbox"]:checked').forEach(c => appliances.push(c.value));
  const extraHours = parseFloat(document.getElementById('wizExtraHours')?.value || 0);

  // Efficiency habits
  const pressureCooker = Boolean(document.getElementById('wizUsePressureCooker')?.checked);
  const savingLids = Boolean(document.getElementById('wizUseSavingLids')?.checked);
  const batchCooking = Boolean(document.getElementById('wizCookInBatches')?.checked);
  const reheatStove = Boolean(document.getElementById('wizReheatOnStove')?.checked);

  // Compute cooking hours per day
  const dailyCookingHours = parseFloat(((mealsPerDay * avgTime) / 60 * (cookingDays / 7)).toFixed(2));

  const payload = {
    cylinder_capacity: cap,
    date_of_last_refill: lastRefillDate,
    current_refill_price: refillPrice,
    household_classification: classification,
    adults_count: adults,
    children_count: children,
    family_size: familySize,
    cooking_meals_per_day: mealsPerDay,
    cooking_days_per_week: cookingDays,
    avg_time_per_meal: avgTime,
    daily_cooking_hours: dailyCookingHours,
    flame_intensity: flameIntensity,
    frequently_cooked_foods: foods,
    extra_appliances: appliances,
    extra_weekly_hours: extraHours,
    use_pressure_cooker: pressureCooker,
    use_saving_lids: savingLids,
    cook_in_batches: batchCooking,
    reheat_on_stove: reheatStove
  };

  const nextBtn = document.getElementById('wizNextBtn');
  if (nextBtn) {
    nextBtn.disabled = true;
    nextBtn.textContent = 'Saving...';
  }

  try {
    const res = await fetch('/api/profile/details-update', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || data.status === 'failed') {
      showToast(`❌ ${data.error || 'Server error saving details'}`);
      return;
    }
    closeModal('familyModal');
    goToWizardStep(1);
    showToast('🎯 Multi-Factor Details Saved! ML model recalibrated.');
    await fetchProfile();
    await fetchCylinderStatus();

    // Trigger simulator slider change to recompute what-if
    const simFam = document.getElementById('simFamilySize');
    if (simFam) {
      simFam.value = familySize;
      simFam.dispatchEvent(new Event('input'));
    }
  } catch (err) {
    console.error('Error saving wizard details:', err);
    showToast('Failed to save details. Please check connection.');
  } finally {
    if (nextBtn) {
      nextBtn.disabled = false;
      if (currentWizardStep === 5) {
        nextBtn.innerHTML = 'Calculate & Save Prediction ➔';
      } else {
        nextBtn.innerHTML = 'Next Step &gt;';
      }
    }
  }
}

// ==========================================
// USER AUTHENTICATION & LOGIN MANAGEMENT
// ==========================================
let authenticatedUser = null;

async function checkAuthStatus() {
  try {
    const res = await fetch('/api/auth/current');
    if (!res.ok) return;
    const data = await res.json();
    if (data.authenticated && data.user) {
      authenticatedUser = data.user;
      updateAuthUI(data.user);
    }
  } catch (err) {
    console.error('Auth check note:', err);
  }
}

function updateAuthUI(user) {
  const userBtnText = document.getElementById('navUserBtnText');
  const loggedInBox = document.getElementById('authLoggedInState');
  const loginForm = document.getElementById('authLoginForm');
  const regForm = document.getElementById('authRegisterForm');
  const tabsGroup = document.getElementById('authTabsGroup');

  if (user && user.full_name) {
    const firstName = user.full_name.split(' ')[0];
    if (userBtnText) userBtnText.textContent = firstName;
    setTxt('loggedInUserName', user.full_name);
    setTxt('loggedInUserConsumer', `Consumer ID: ${user.consumer_number} (${user.lpg_provider || 'Indane'})`);

    if (loggedInBox) loggedInBox.style.display = 'block';
    if (loginForm) loginForm.style.display = 'none';
    if (regForm) regForm.style.display = 'none';
    if (tabsGroup) tabsGroup.style.display = 'none';
    setTxt('authModalTitle', 'Manage Consumer Account');
  } else {
    if (userBtnText) userBtnText.textContent = 'Sign In';
    if (loggedInBox) loggedInBox.style.display = 'none';
    if (loginForm) loginForm.style.display = 'block';
    if (tabsGroup) tabsGroup.style.display = 'flex';
    setTxt('authModalTitle', 'Sign In to SmartLPG');
  }
}

function initAuthHandlers() {
  // Open Login Modal Triggers
  document.getElementById('openLoginModalBtn')?.addEventListener('click', () => openModal('loginModal'));
  document.getElementById('heroLoginBtn')?.addEventListener('click', () => openModal('loginModal'));
  document.getElementById('landingLoginPill')?.addEventListener('click', () => openModal('loginModal'));

  // Switch Tabs in Auth Modal
  const loginTab = document.getElementById('authTabLoginBtn');
  const regTab = document.getElementById('authTabRegisterBtn');
  const loginForm = document.getElementById('authLoginForm');
  const regForm = document.getElementById('authRegisterForm');

  loginTab?.addEventListener('click', () => {
    loginTab.classList.add('active');
    regTab?.classList.remove('active');
    if (loginForm) loginForm.style.display = 'block';
    if (regForm) regForm.style.display = 'none';
    setTxt('authModalTitle', 'Sign In to SmartLPG');
  });

  regTab?.addEventListener('click', () => {
    regTab.classList.add('active');
    loginTab?.classList.remove('active');
    if (loginForm) loginForm.style.display = 'none';
    if (regForm) regForm.style.display = 'block';
    setTxt('authModalTitle', 'Create Consumer Account');
  });

  // Login Form Submit
  loginForm?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const identifier = document.getElementById('loginIdentifier')?.value.trim();
    const password = document.getElementById('loginPassword')?.value.trim();

    try {
      const res = await fetch('/api/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ identifier, password })
      });
      const data = await res.json();
      if (!res.ok || data.status === 'failed') {
        showToast(`❌ ${data.error || 'Login failed'}`);
        return;
      }
      authenticatedUser = data.user;
      updateAuthUI(data.user);
      closeModal('loginModal');
      showToast(`🎉 ${data.message}`);
      await fetchProfile();
      await fetchCylinderStatus();
    } catch (err) {
      console.error('Login error:', err);
      showToast('❌ Login failed. Please check connection.');
    }
  });

  // Register Form Submit
  regForm?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const fullName = document.getElementById('regFullName')?.value.trim();
    const email = document.getElementById('regEmail')?.value.trim();
    const phone = document.getElementById('regPhone')?.value.trim();
    const provider = document.getElementById('regProvider')?.value;
    const password = document.getElementById('regPassword')?.value.trim();

    try {
      const res = await fetch('/api/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ full_name: fullName, email, phone, provider, password })
      });
      const data = await res.json();
      if (!res.ok || data.status === 'failed') {
        showToast(`❌ ${data.error || 'Registration failed'}`);
        return;
      }
      authenticatedUser = data.user;
      updateAuthUI(data.user);
      closeModal('loginModal');
      showToast(`🎉 Welcome to SmartLPG, ${data.user.full_name}! Account created.`);
      await fetchProfile();
      await fetchCylinderStatus();
    } catch (err) {
      console.error('Registration error:', err);
      showToast('❌ Registration failed. Please check connection.');
    }
  });

  // Logout Handler
  document.getElementById('authLogoutBtn')?.addEventListener('click', () => {
    authenticatedUser = null;
    updateAuthUI(null);
    closeModal('loginModal');
    showToast('👋 Signed out of SmartLPG account.');
  });
}

// Fast Forward 25 Days Demo Action
async function fastForward25DaysDemo() {
  try {
    const res = await fetch('/api/booking/fast-forward-25-days', { method: 'POST' });
    const data = await res.json();
    if (data.success) {
      showToast('⏩ Fast-forwarded 26 days! 25-day refill lock is now lifted.');
      await fetchActiveBooking();
      await fetchCylinderStatus();
      await fetchAlerts();
    }
  } catch (err) {
    console.error('Error fast-forwarding 25 days:', err);
  }
}


// ==========================================
// CALENDAR-AWARE USAGE: EVENTS, FESTIVALS, CHECK-INS, LEVEL CHECKS
// ==========================================

let ucCalendarDays = [];
let ucSelectedDate = null;       // date the check-in buttons apply to
let ucEventsMeta = null;         // festivals catalog + preferences
let ucLevelMethod = 'scale';
let ucClothLevel = 'half';

const escapeHtml = (str) => String(str ?? '').replace(/[&<>"']/g, c => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
}[c]));

const todayIso = () => {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
};

const fmtShortDate = (iso) => {
  const d = new Date(`${iso}T00:00:00`);
  return d.toLocaleDateString('en-IN', { day: '2-digit', month: 'short' });
};

async function fetchUsageCalendar() {
  try {
    const res = await fetch('/api/forecast/calendar?back=6&forward=30');
    if (!res.ok) return;
    const data = await res.json();
    ucCalendarDays = data.days || [];
    if (!ucSelectedDate) ucSelectedDate = todayIso();
    renderDayStrip();
    renderCheckinState();
  } catch (err) {
    console.error('Error fetching usage calendar:', err);
  }
}

function ucLevelClass(day) {
  if (day.factor <= 0.05) return 'uc-lvl-off';
  if (day.factor < 0.85) return 'uc-lvl-low';
  if (day.factor <= 1.2) return 'uc-lvl-normal';
  if (day.factor <= 1.45) return 'uc-lvl-high';
  return 'uc-lvl-peak';
}

function renderDayStrip() {
  const strip = document.getElementById('ucDayStrip');
  if (!strip) return;
  // Scale so a normal day sits around mid-height and festivals/guests stand out
  const kgs = ucCalendarDays.map(d => d.expected_kg).filter(k => k > 0).sort((a, b) => a - b);
  const typical = kgs.length ? kgs[Math.floor(kgs.length / 2)] : 0.4;
  const maxKg = Math.max(typical * 1.9, ...ucCalendarDays.map(d => d.expected_kg));
  const checkinIcons = { none: '🚫', less: '🥣', normal: '🍛', more: '🍲' };
  strip.innerHTML = ucCalendarDays.map(d => {
    const pct = Math.max(4, Math.round((d.expected_kg / maxKg) * 100));
    const reasons = d.reasons.length ? d.reasons.join(' · ') : 'Normal day';
    const title = `${d.weekday} ${d.day} ${d.month}: ~${d.expected_kg} kg (${d.factor}×) — ${reasons}`;
    const classes = ['uc-day', ucLevelClass(d)];
    if (d.is_today) classes.push('uc-today');
    if (d.is_past) classes.push('uc-past');
    if (d.date === ucSelectedDate) classes.push('uc-selected');
    const selectable = d.is_past || d.is_today;
    return `<button type="button" class="${classes.join(' ')}" data-date="${d.date}" title="${escapeHtml(title)}" ${selectable ? '' : 'data-future="1"'}>
        <span class="uc-day-wd">${d.weekday}</span>
        <span class="uc-day-num tabular-nums">${d.day}</span>
        <span class="uc-day-bar"><span style="height:${pct}%"></span></span>
        <span class="uc-day-kg tabular-nums">${d.expected_kg.toFixed(2)}</span>
        <span class="uc-day-tag">${d.checkin ? checkinIcons[d.checkin] : (d.reasons.find(r => r !== 'Weekend') ? '●' : '&nbsp;')}</span>
      </button>`;
  }).join('');

  strip.querySelectorAll('.uc-day').forEach(btn => {
    btn.addEventListener('click', () => {
      if (btn.dataset.future) {
        ucOpenAddEventFor(btn.dataset.date);
        return;
      }
      ucSelectedDate = btn.dataset.date;
      renderDayStrip();
      renderCheckinState();
    });
  });

  // Keep "today" in view on first render
  const todayEl = strip.querySelector('.uc-today');
  if (todayEl && !strip.dataset.scrolled) {
    strip.scrollLeft = Math.max(0, todayEl.offsetLeft - 120);
    strip.dataset.scrolled = '1';
  }
}

function renderCheckinState() {
  const day = ucCalendarDays.find(d => d.date === ucSelectedDate);
  setTxt('ucCheckinDateLbl', ucSelectedDate === todayIso() ? 'Today' : fmtShortDate(ucSelectedDate));
  document.querySelectorAll('#ucCheckinGroup .uc-checkin-btn').forEach(b => {
    b.classList.toggle('active', !!day && day.checkin === b.dataset.level);
  });
}

function renderForecastSummary(cyl) {
  if (!cyl) return;
  const r = cyl.forecast_range || {};
  setTxt('ucLikelyEmpty', r.likely ? `${r.likely} (~${r.p50_days} d)` : cyl.depletion_date_formatted);
  setTxt('ucRange', r.label || '—');
  setTxt('ucTodayBurn', `${cyl.today_burn_kg} kg`);
  const cal = cyl.calibration || { correction: 1, count: 0 };
  const learned = cal.count ? `learned from ${cal.count} check${cal.count > 1 ? 's' : ''}` : 'not calibrated yet';
  setTxt('ucCorrection', `${Number(cal.correction).toFixed(2)}× · ${learned}`);

  const conflict = document.getElementById('ucDeliveryConflict');
  if (conflict) {
    conflict.style.display = cyl.delivery_conflict ? 'block' : 'none';
    conflict.textContent = cyl.delivery_conflict ? `⚠️ ${cyl.delivery_conflict}` : '';
  }

  const list = document.getElementById('ucEventList');
  if (list) {
    const evs = cyl.upcoming_events || [];
    if (!evs.length) {
      list.innerHTML = '<li class="uc-empty">No festivals or events before your next refill. Add guests, trips or occasions with “＋ Add Event”.</li>';
    } else {
      list.innerHTML = evs.map(e => {
        const range = e.start_date === e.end_date ? fmtShortDate(e.start_date) : `${fmtShortDate(e.start_date)} – ${fmtShortDate(e.end_date)}`;
        const effect = e.multiplier === 0 ? 'no cooking' : `${e.multiplier}× gas`;
        const tone = e.multiplier < 1 ? 'uc-effect-down' : 'uc-effect-up';
        const del = e.source === 'user' && e.id ? `<button type="button" class="uc-del-btn" data-id="${e.id}" title="Remove event" aria-label="Remove event">✕</button>` : `<span class="uc-src-tag">${e.event_type === 'festival' ? 'Festival' : 'School'}</span>`;
        return `<li class="uc-event-item">
            <div><strong>${escapeHtml(e.title)}</strong><div class="uc-event-dates tabular-nums">${range}</div></div>
            <div class="uc-event-right"><span class="uc-effect ${tone} tabular-nums">${effect}</span>${del}</div>
          </li>`;
      }).join('');
      list.querySelectorAll('.uc-del-btn').forEach(btn => btn.addEventListener('click', () => ucDeleteEvent(btn.dataset.id)));
    }
  }
}

async function ucRefreshAll() {
  await Promise.all([fetchCylinderStatus(), fetchUsageCalendar(), fetchAlerts()]);
}

async function ucPostJson(url, body, method = 'POST') {
  const res = await fetch(url, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok || data.status === 'failed') throw new Error(data.error || 'Request failed');
  return data;
}

async function ucCheckin(level) {
  try {
    const day = ucCalendarDays.find(d => d.date === ucSelectedDate);
    const clearing = day && day.checkin === level;   // tapping the active choice clears it
    await ucPostJson('/api/checkin', { date: ucSelectedDate, level: clearing ? 'clear' : level });
    showToast(clearing ? 'Check-in cleared' : `✓ Check-in saved for ${ucSelectedDate === todayIso() ? 'today' : fmtShortDate(ucSelectedDate)}`);
    await ucRefreshAll();
  } catch (err) {
    showToast(`❌ ${err.message}`);
  }
}

async function ucDeleteEvent(id) {
  try {
    await ucPostJson(`/api/events/${id}`, null, 'DELETE');
    showToast('Event removed from the usage calendar');
    await ucRefreshAll();
  } catch (err) {
    showToast(`❌ ${err.message}`);
  }
}

function ucSyncEventForm() {
  const type = document.getElementById('ucEventType')?.value;
  const peopleField = document.getElementById('ucPeopleField');
  const multField = document.getElementById('ucMultiplierField');
  const peopleInput = document.getElementById('ucEventPeople');
  const defaults = { occasion: 1.5, eating_out: 0.5, fasting: 0.85, custom: 1.0 };
  if (type === 'guests' || type === 'family_away') {
    peopleField.style.display = 'block';
    multField.style.display = 'none';
    setTxt('ucPeopleLbl', type === 'guests' ? 'Number of guests' : 'People away (leave empty = whole family)');
    document.getElementById('ucPeopleHint').style.display = type === 'family_away' ? 'block' : 'none';
    peopleInput.required = type === 'guests';
    if (type === 'family_away') peopleInput.value = '';
    else if (!peopleInput.value) peopleInput.value = 2;
  } else {
    peopleField.style.display = 'none';
    multField.style.display = 'block';
    peopleInput.required = false;
    const slider = document.getElementById('ucEventMultiplier');
    slider.value = defaults[type] ?? 1.0;
    setTxt('ucMultiplierVal', `${Number(slider.value).toFixed(2)}×`);
  }
}

function ucOpenAddEventFor(dateIso) {
  const start = dateIso || todayIso();
  setVal('ucEventStart', start);
  setVal('ucEventEnd', start);
  setVal('ucEventTitle', '');
  ucSyncEventForm();
  openModal('ucAddEventModal');
}

async function ucOpenFestivals() {
  try {
    const res = await fetch('/api/events');
    ucEventsMeta = await res.json();
    const chosen = new Set(ucEventsMeta.celebrated_festivals || []);
    const grid = document.getElementById('ucFestivalChips');
    grid.innerHTML = (ucEventsMeta.festivals || []).map(f => `
      <button type="button" class="uc-chip ${chosen.has(f.key) ? 'active' : ''}" data-key="${escapeHtml(f.key)}">
        ${escapeHtml(f.name)}<small class="tabular-nums">${f.next_date ? fmtShortDate(f.next_date) : '—'} · ${f.multiplier}×</small>
      </button>`).join('');
    grid.querySelectorAll('.uc-chip').forEach(c => c.addEventListener('click', () => c.classList.toggle('active')));
    const toggle = document.getElementById('ucSchoolToggle');
    if (toggle) toggle.checked = !!ucEventsMeta.school_calendar_enabled;
    openModal('ucFestivalsModal');
  } catch (err) {
    showToast('❌ Could not load festival calendar');
  }
}

function ucSetLevelMethod(method) {
  ucLevelMethod = method;
  document.querySelectorAll('.uc-method-tabs .chart-tab-btn').forEach(b => b.classList.toggle('active', b.dataset.method === method));
  document.getElementById('ucMethodScale').style.display = method === 'scale' ? 'block' : 'none';
  document.getElementById('ucMethodCloth').style.display = method === 'wet_cloth' ? 'block' : 'none';
}

function initUsageCalendar() {
  document.getElementById('ucOpenAddEventBtn')?.addEventListener('click', () => ucOpenAddEventFor(todayIso()));
  document.getElementById('ucOpenFestivalsBtn')?.addEventListener('click', ucOpenFestivals);
  document.getElementById('ucOpenLevelCheckBtn')?.addEventListener('click', () => {
    if (currentCylinder) setTxt('ucTareLbl', currentCylinder.tare_weight);
    ucSetLevelMethod('scale');
    openModal('ucLevelCheckModal');
  });

  document.querySelectorAll('#ucCheckinGroup .uc-checkin-btn').forEach(btn => {
    btn.addEventListener('click', () => ucCheckin(btn.dataset.level));
  });

  document.getElementById('ucEventType')?.addEventListener('change', ucSyncEventForm);
  document.getElementById('ucEventMultiplier')?.addEventListener('input', (e) => {
    setTxt('ucMultiplierVal', `${Number(e.target.value).toFixed(2)}×`);
  });
  document.getElementById('ucEventStart')?.addEventListener('change', (e) => {
    const end = document.getElementById('ucEventEnd');
    if (end && (!end.value || end.value < e.target.value)) end.value = e.target.value;
  });

  document.getElementById('ucAddEventForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const type = document.getElementById('ucEventType').value;
    const payload = {
      event_type: type,
      title: document.getElementById('ucEventTitle').value.trim(),
      start_date: document.getElementById('ucEventStart').value,
      end_date: document.getElementById('ucEventEnd').value
    };
    if (type === 'guests' || type === 'family_away') {
      const n = document.getElementById('ucEventPeople').value;
      if (n !== '') payload.people_delta = parseInt(n, 10);
    } else {
      payload.multiplier = parseFloat(document.getElementById('ucEventMultiplier').value);
    }
    try {
      const data = await ucPostJson('/api/events', payload);
      closeModal('ucAddEventModal');
      showToast(`📅 ${data.message}`);
      await ucRefreshAll();
    } catch (err) {
      showToast(`❌ ${err.message}`);
    }
  });

  document.getElementById('ucFestivalsForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const keys = [...document.querySelectorAll('#ucFestivalChips .uc-chip.active')].map(c => c.dataset.key);
    const school = document.getElementById('ucSchoolToggle').checked ? 1 : 0;
    try {
      await ucPostJson('/api/profile', { celebrated_festivals: keys.join(','), school_calendar_enabled: school }, 'PUT');
      closeModal('ucFestivalsModal');
      showToast(`🪔 ${keys.length} festival${keys.length === 1 ? '' : 's'} added to your forecast`);
      await ucRefreshAll();
    } catch (err) {
      showToast(`❌ ${err.message}`);
    }
  });

  document.querySelectorAll('.uc-method-tabs .chart-tab-btn').forEach(b => {
    b.addEventListener('click', () => ucSetLevelMethod(b.dataset.method));
  });
  document.querySelectorAll('#ucClothLevels .uc-chip').forEach(c => {
    c.addEventListener('click', () => {
      ucClothLevel = c.dataset.level;
      document.querySelectorAll('#ucClothLevels .uc-chip').forEach(x => x.classList.toggle('active', x === c));
    });
  });

  document.getElementById('ucLevelCheckForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    let value = ucClothLevel;
    if (ucLevelMethod === 'scale') {
      value = parseFloat(document.getElementById('ucScaleValue').value);
      if (!value) { showToast('❌ Enter the scale reading in kg'); return; }
    }
    try {
      const data = await ucPostJson('/api/cylinder/level-check', { method: ucLevelMethod, value });
      closeModal('ucLevelCheckModal');
      showToast(`⚖️ ${data.message}`);
      await ucRefreshAll();
      await fetchIoTTelemetry();
    } catch (err) {
      showToast(`❌ ${err.message}`);
    }
  });

  document.getElementById('ucRanOutBtn')?.addEventListener('click', async () => {
    if (!confirm('Mark the current cylinder as empty and start tracking the next full cylinder?')) return;
    try {
      const data = await ucPostJson('/api/cylinder/ran-out');
      showToast(`✓ ${data.message}`);
      await Promise.all([ucRefreshAll(), fetchIoTTelemetry(), fetchRefillHistory()]);
    } catch (err) {
      showToast(`❌ ${err.message}`);
    }
  });
}


/* =====================================================================
   MULTILINGUAL ASSISTANT (offline ML backend, no external AI API)
   ===================================================================== */
const chatState = {
  sessionId: sessionStorage.getItem('smartlpg_chat_sid') || null,
  lang: localStorage.getItem('smartlpg_chat_lang') || 'auto',
  replyLang: 'en',
  speak: localStorage.getItem('smartlpg_chat_speak') === '1',
  started: false,
  busy: false,
  recognizer: null,
  listening: false,
  warnedNoVoice: {}
};

function initAssistant() {
  const fab = document.getElementById('chatFab');
  const panel = document.getElementById('chatPanel');
  if (!fab || !panel) return;
  const langSel = document.getElementById('chatLang');
  const speakBtn = document.getElementById('chatSpeakToggle');
  langSel.value = chatState.lang;
  speakBtn.setAttribute('aria-pressed', String(chatState.speak));
  speakBtn.textContent = chatState.speak ? '🔊' : '🔈';

  fab.addEventListener('click', () => toggleChat());
  document.getElementById('chatCloseBtn').addEventListener('click', () => toggleChat(false));
  langSel.addEventListener('change', () => {
    chatState.lang = langSel.value;
    localStorage.setItem('smartlpg_chat_lang', chatState.lang);
    if (chatState.lang !== 'auto') sendChat('', null, true);
  });
  speakBtn.addEventListener('click', () => {
    chatState.speak = !chatState.speak;
    localStorage.setItem('smartlpg_chat_speak', chatState.speak ? '1' : '0');
    speakBtn.setAttribute('aria-pressed', String(chatState.speak));
    speakBtn.textContent = chatState.speak ? '🔊' : '🔈';
    if (!chatState.speak && window.speechSynthesis) speechSynthesis.cancel();
  });
  document.getElementById('chatForm').addEventListener('submit', (e) => {
    e.preventDefault();
    const input = document.getElementById('chatInput');
    const text = input.value.trim();
    if (!text) return;
    input.value = '';
    sendChat(text);
  });
  initVoiceInput();
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && !panel.hidden && document.getElementById('sosOverlay').hidden) toggleChat(false);
  });
}

function toggleChat(force) {
  const panel = document.getElementById('chatPanel');
  const fab = document.getElementById('chatFab');
  const open = force === undefined ? panel.hidden : force;
  panel.hidden = !open;
  fab.setAttribute('aria-expanded', String(open));
  if (open) {
    if (!chatState.started) { chatState.started = true; sendChat('', null, true); }
    setTimeout(() => document.getElementById('chatInput').focus(), 50);
  }
}

function chatAddMessage(role, text, opts = {}) {
  const log = document.getElementById('chatLog');
  const el = document.createElement('div');
  el.className = `chat-msg ${role}` + (opts.cls ? ` ${opts.cls}` : '');
  el.textContent = text;
  if (opts.lang) el.lang = opts.lang;
  if (opts.buttons && opts.buttons.length) {
    const row = document.createElement('div');
    row.className = 'chat-btns';
    opts.buttons.forEach(b => {
      let node;
      if (b.href && /^(tel:|https:\/\/wa\.me\/)/.test(b.href)) {
        node = document.createElement('a');
        node.href = b.href;
        if (b.href.startsWith('https:')) { node.target = '_blank'; node.rel = 'noopener'; }
      } else if (b.action) {
        node = document.createElement('button');
        node.type = 'button';
        node.addEventListener('click', () => {
          row.querySelectorAll('button').forEach(x => { x.disabled = true; });
          sendChat('', b.action);
        });
      } else { return; }
      node.textContent = b.label;
      if (b.style) node.classList.add(b.style);
      row.appendChild(node);
    });
    el.appendChild(row);
  }
  log.appendChild(el);
  log.scrollTop = log.scrollHeight;
  return el;
}

function renderChatChips(chips) {
  const box = document.getElementById('chatChips');
  box.innerHTML = '';
  (chips || []).forEach(label => {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = label;
    b.addEventListener('click', () => sendChat(label));
    box.appendChild(b);
  });
}

async function sendChat(text, action = null, silentUser = false) {
  if (chatState.busy) return;
  chatState.busy = true;
  if (text && !silentUser) chatAddMessage('user', text);
  const typing = chatAddMessage('bot', '…', { cls: 'typing' });
  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id: chatState.sessionId, message: text, lang: chatState.lang, action })
    });
    const data = await res.json();
    typing.remove();
    if (!res.ok) throw new Error(data.error || 'Assistant unavailable');
    chatState.sessionId = data.session_id;
    sessionStorage.setItem('smartlpg_chat_sid', data.session_id);
    chatState.replyLang = data.lang || 'en';
    const cls = data.emergency ? 'emergency' : (data.warning ? 'warning' : '');
    chatAddMessage('bot', data.reply, { cls, buttons: data.buttons, lang: data.speech_lang });
    renderChatChips(data.quick_replies);
    if (chatState.speak && !data.sensitive) speakText(data.reply, data.speech_lang);
    handleChatSideEffects(data);
  } catch (err) {
    typing.remove();
    chatAddMessage('bot', 'Sorry, I could not reach the SmartLPG server. For a gas leak call 1906.', { cls: 'warning' });
  } finally {
    chatState.busy = false;
  }
}

function handleChatSideEffects(data) {
  const ui = data.ui || {};
  if (ui.open === 'leak_sos') openSos(data.lang);
  if (ui.open === 'locator') {
    const sec = document.getElementById('locatorSection');
    if (sec) sec.scrollIntoView({ behavior: 'smooth', block: 'start' });
    ensureLocatorStarted();
    if (ui.brand) {
      document.getElementById('locBrandFilter').value = ui.brand;
      renderLocatorResults();
    }
  }
  const refresh = data.refresh || [];
  const jobs = [];
  if (refresh.includes('cylinder')) jobs.push(fetchCylinderStatus());
  if (refresh.includes('calendar')) jobs.push(fetchUsageCalendar());
  if (refresh.includes('alerts')) jobs.push(fetchAlerts());
  if (refresh.includes('booking')) jobs.push(fetchActiveBooking());
  Promise.allSettled(jobs);
}

function speakText(text, langCode) {
  if (!('speechSynthesis' in window)) return;
  const voices = speechSynthesis.getVoices();
  const prefix = (langCode || 'en-IN').slice(0, 2);
  const voice = voices.find(v => v.lang === langCode) || voices.find(v => v.lang && v.lang.startsWith(prefix));
  if (!voice && prefix !== 'en') {
    if (!chatState.warnedNoVoice[prefix]) {
      chatState.warnedNoVoice[prefix] = true;
      showToast('No read-aloud voice for this language is installed on this device.');
    }
    return;
  }
  speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text.replace(/[⚠️✓]/g, ''));
  u.lang = langCode || 'en-IN';
  if (voice) u.voice = voice;
  u.rate = 0.98;
  speechSynthesis.speak(u);
}

function initVoiceInput() {
  const mic = document.getElementById('chatMicBtn');
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) { mic.hidden = true; return; }
  const codes = { en: 'en-IN', hi: 'hi-IN', kn: 'kn-IN', ta: 'ta-IN', te: 'te-IN' };
  mic.addEventListener('click', () => {
    if (chatState.listening && chatState.recognizer) { chatState.recognizer.stop(); return; }
    const rec = new SR();
    const lang = chatState.lang !== 'auto' ? chatState.lang : chatState.replyLang;
    rec.lang = codes[lang] || 'en-IN';
    rec.interimResults = true;
    rec.maxAlternatives = 1;
    const input = document.getElementById('chatInput');
    rec.onstart = () => { chatState.listening = true; mic.classList.add('listening'); };
    rec.onresult = (ev) => {
      const t = Array.from(ev.results).map(r => r[0].transcript).join(' ');
      input.value = t;
      if (ev.results[ev.results.length - 1].isFinal) {
        input.value = '';
        sendChat(t.trim());
      }
    };
    rec.onerror = (ev) => {
      if (ev.error === 'not-allowed') showToast('Microphone permission was denied.');
      else if (ev.error !== 'no-speech' && ev.error !== 'aborted') showToast('Voice input is unavailable right now.');
    };
    rec.onend = () => { chatState.listening = false; mic.classList.remove('listening'); };
    chatState.recognizer = rec;
    try { rec.start(); } catch (e) { /* already started */ }
  });
}

/* =====================================================================
   LEAK SOS OVERLAY
   ===================================================================== */
const SOS_STEPS = {
  en: ['Turn the regulator OFF.', 'Do NOT switch any lights or fans on or off. Do not light a flame or use a lighter.', 'Open all doors and windows.', 'Get everyone out of the house.', 'From outside, call the LPG emergency helpline 1906.'],
  hi: ['रेगुलेटर बंद करें।', 'कोई भी लाइट या पंखे का स्विच चालू/बंद न करें। आग या लाइटर न जलाएँ।', 'सभी दरवाज़े और खिड़कियाँ खोलें।', 'सबको घर से बाहर निकालें।', 'बाहर से LPG इमरजेंसी हेल्पलाइन 1906 पर कॉल करें।'],
  kn: ['ರೆಗ್ಯುಲೇಟರ್ ಆಫ್ ಮಾಡಿ.', 'ಯಾವುದೇ ಲೈಟ್ ಅಥವಾ ಫ್ಯಾನ್ ಸ್ವಿಚ್ ಆನ್/ಆಫ್ ಮಾಡಬೇಡಿ. ಬೆಂಕಿ ಅಥವಾ ಲೈಟರ್ ಹಚ್ಚಬೇಡಿ.', 'ಎಲ್ಲಾ ಬಾಗಿಲು ಮತ್ತು ಕಿಟಕಿಗಳನ್ನು ತೆರೆಯಿರಿ.', 'ಎಲ್ಲರನ್ನೂ ಮನೆಯಿಂದ ಹೊರಗೆ ಕರೆದೊಯ್ಯಿರಿ.', 'ಹೊರಗಿನಿಂದ LPG ತುರ್ತು ಸಹಾಯವಾಣಿ 1906 ಗೆ ಕರೆ ಮಾಡಿ.'],
  ta: ['ரெகுலேட்டரை அணையுங்கள்.', 'எந்த விளக்கு அல்லது மின்விசிறி சுவிட்சையும் ஆன்/ஆஃப் செய்யாதீர்கள். தீ அல்லது லைட்டர் பற்றவைக்காதீர்கள்.', 'எல்லா கதவுகளையும் ஜன்னல்களையும் திறங்கள்.', 'அனைவரையும் வீட்டை விட்டு வெளியே அழைத்துச் செல்லுங்கள்.', 'வெளியிலிருந்து LPG அவசர உதவி எண் 1906 ஐ அழையுங்கள்.'],
  te: ['రెగ్యులేటర్ ఆఫ్ చేయండి.', 'ఏ లైట్ లేదా ఫ్యాన్ స్విచ్‌నూ ఆన్/ఆఫ్ చేయవద్దు. మంట లేదా లైటర్ వెలిగించవద్దు.', 'అన్ని తలుపులు, కిటికీలు తెరవండి.', 'అందరినీ ఇంటి నుండి బయటకు తీసుకెళ్లండి.', 'బయట నుండి LPG అత్యవసర హెల్ప్‌లైన్ 1906 కి కాల్ చేయండి.']
};
const SOS_LANG_LABELS = { en: 'English', hi: 'हिन्दी', kn: 'ಕನ್ನಡ', ta: 'தமிழ்', te: 'తెలుగు' };
let sosReturnFocus = null;

function renderSos(lang) {
  const steps = SOS_STEPS[lang] || SOS_STEPS.en;
  const ol = document.getElementById('sosSteps');
  ol.innerHTML = '';
  ol.lang = lang;
  steps.forEach(t => { const li = document.createElement('li'); li.textContent = t; ol.appendChild(li); });
  document.querySelectorAll('#sosLangs button').forEach(b => b.classList.toggle('active', b.dataset.lang === lang));
}

function openSos(lang) {
  const ov = document.getElementById('sosOverlay');
  const langs = document.getElementById('sosLangs');
  if (!langs.childElementCount) {
    Object.entries(SOS_LANG_LABELS).forEach(([code, label]) => {
      const b = document.createElement('button');
      b.type = 'button'; b.dataset.lang = code; b.textContent = label;
      b.addEventListener('click', () => renderSos(code));
      langs.appendChild(b);
    });
  }
  renderSos(SOS_STEPS[lang] ? lang : 'en');
  sosReturnFocus = document.activeElement;
  ov.hidden = false;
  document.getElementById('sosCloseBtn').focus();
}

function closeSos() {
  document.getElementById('sosOverlay').hidden = true;
  if (sosReturnFocus && sosReturnFocus.focus) sosReturnFocus.focus();
}

/* =====================================================================
   NEAREST AGENCY LOCATOR (Leaflet + OpenStreetMap, loaded on demand)
   ===================================================================== */
const locState = { started: false, map: null, home: null, homeMarker: null, markers: {}, agencies: [], info: null, reqId: 0 };

function loadLeaflet() {
  if (window.L) return Promise.resolve(window.L);
  if (locState.leafletPromise) return locState.leafletPromise;
  locState.leafletPromise = new Promise((resolve, reject) => {
    const css = document.createElement('link');
    css.rel = 'stylesheet';
    css.href = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';
    document.head.appendChild(css);
    const js = document.createElement('script');
    js.src = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet.js';
    js.onload = () => resolve(window.L);
    js.onerror = () => reject(new Error('Leaflet failed to load'));
    document.head.appendChild(js);
  });
  return locState.leafletPromise;
}

function initLocator() {
  const sec = document.getElementById('locatorSection');
  if (!sec) return;
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver((entries) => {
      if (entries.some(e => e.isIntersecting)) { io.disconnect(); ensureLocatorStarted(); }
    }, { rootMargin: '300px' });
    io.observe(sec);
  } else {
    ensureLocatorStarted();
  }
  document.getElementById('locUseMyLocationBtn').addEventListener('click', locUseMyLocation);
  document.getElementById('locBrandFilter').addEventListener('change', renderLocatorResults);
  document.getElementById('locSearchForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const q = document.getElementById('locSearchInput').value.trim();
    if (q.length < 3) { showToast('Type at least 3 characters of an area.'); return; }
    setLocStatus('Searching area…');
    try {
      const res = await fetch(`/api/locator/geocode?q=${encodeURIComponent(q)}`);
      const data = await res.json();
      if (!res.ok || !data.results || !data.results.length) throw new Error(data.error || 'Area not found');
      const r = data.results[0];
      locLoad(r.lat, r.lon, r.label.split(',').slice(0, 3).join(','));
    } catch (err) {
      setLocStatus('');
      showToast(err.message || 'Area search failed');
    }
  });
}

function setLocStatus(text) { const el = document.getElementById('locStatus'); if (el) el.textContent = text; }

async function ensureLocatorStarted() {
  if (locState.started) return;
  locState.started = true;
  try {
    locState.info = await (await fetch('/api/locator/info')).json();
    renderChannels();
  } catch (e) { locState.info = { default_home: { lat: 12.9732913, lon: 77.6404672, label: 'Indiranagar, Bengaluru' } }; }
  try {
    const L = await loadLeaflet();
    const h = locState.info.default_home;
    locState.map = L.map('locMap', { scrollWheelZoom: false }).setView([h.lat, h.lon], 14);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(locState.map);
  } catch (e) {
    document.getElementById('locMap').innerHTML = '<div class="loc-empty" style="padding:16px">Map could not load (offline?). The agency list still works.</div>';
  }
  const h = locState.info.default_home;
  locLoad(h.lat, h.lon, h.label);
}

function locUseMyLocation() {
  if (!navigator.geolocation) { showToast('Location is not available in this browser.'); return; }
  setLocStatus('Getting your location…');
  navigator.geolocation.getCurrentPosition(
    pos => locLoad(pos.coords.latitude, pos.coords.longitude, 'your current location'),
    () => { setLocStatus(''); showToast('Location permission denied. Showing the default area.'); },
    { enableHighAccuracy: false, timeout: 10000, maximumAge: 300000 }
  );
}

async function locLoad(lat, lon, label) {
  ensureLocatorStarted();
  const req = ++locState.reqId;
  locState.home = { lat, lon, label };
  document.getElementById('locOrigin').textContent = `Showing agencies within 5 km of ${label}`;
  if (locState.map && window.L) {
    locState.map.setView([lat, lon], 14);
    if (locState.homeMarker) locState.homeMarker.remove();
    locState.homeMarker = L.marker([lat, lon], { icon: L.divIcon({ className: '', html: '<div class="loc-pin home"></div>', iconSize: [18, 18] }), title: 'Home' })
      .addTo(locState.map).bindPopup('Home / search point');
  }
  const base = `/api/locator/nearby?lat=${lat.toFixed(5)}&lon=${lon.toFixed(5)}&radius_km=5`;
  // 1) verified list instantly, 2) add live OpenStreetMap results when they arrive
  try {
    const quick = await (await fetch(base + '&osm=0')).json();
    if (req !== locState.reqId) return;
    locState.agencies = quick.agencies || [];
    renderLocatorResults();
    setLocStatus('Searching OpenStreetMap for more…');
    const full = await (await fetch(base)).json();
    if (req !== locState.reqId) return;
    if (full.osm && full.osm.used) {
      locState.agencies = full.agencies || [];
      renderLocatorResults();
      const extra = locState.agencies.filter(a => String(a.id).startsWith('osm-')).length;
      setLocStatus(extra ? `${extra} more from OpenStreetMap` : 'No extra LPG shops mapped on OpenStreetMap here');
    } else {
      setLocStatus((full.osm && full.osm.error) || 'Showing verified list');
    }
    setTimeout(() => { if (req === locState.reqId) setLocStatus(''); }, 6000);
  } catch (e) {
    setLocStatus('Could not load agencies.');
  }
}

function renderLocatorResults() {
  const brand = document.getElementById('locBrandFilter').value;
  const list = document.getElementById('locList');
  const items = locState.agencies.filter(a => brand === 'all' || a.brand === brand);
  Object.values(locState.markers).forEach(m => m.remove());
  locState.markers = {};
  list.innerHTML = '';
  if (!items.length) {
    const p = ((locState.info && locState.info.providers) || {})[brand];
    list.innerHTML = `<li class="loc-empty">No ${p ? escapeHtml(p.name) : 'LPG'} agency is listed near this area yet.${p && p.locator_url ? ` <a href="${escapeHtml(p.locator_url)}" target="_blank" rel="noopener">Search on the official ${escapeHtml(p.name)} site ↗</a>` : ''}</li>`;
    return;
  }
  const brandNames = { indane: 'Indane', hp: 'HP Gas', bharat: 'Bharatgas', other: 'LPG' };
  items.forEach(a => {
    const li = document.createElement('li');
    li.className = 'loc-item';
    li.tabIndex = 0;
    li.innerHTML = `
      <div class="loc-item-top"><span class="loc-item-name">${escapeHtml(a.name)}</span><span class="loc-item-dist">${a.distance_km} km</span></div>
      ${a.address ? `<div class="loc-item-addr">${escapeHtml(a.address)}${a.approx ? ' (pin approximate)' : ''}</div>` : ''}
      <div class="loc-item-meta">
        <span class="loc-badge brand-${escapeHtml(a.brand)}">${brandNames[a.brand] || 'LPG'}</span>
        ${a.verified ? '<span class="loc-badge verified">✓ Verified</span>' : `<span class="loc-badge" title="Source: ${escapeHtml(a.source || '')}">${a.source === 'OpenStreetMap' ? 'OpenStreetMap' : 'Directory listing, call first'}</span>`}
        ${a.outside_radius ? '<span class="loc-badge">Outside 5 km</span>' : ''}
        ${a.phone ? `<a href="tel:${escapeHtml(a.phone.replace(/\s/g, ''))}">${escapeHtml(a.phone)}</a>` : ''}
        <a href="${escapeHtml(a.directions_url)}" target="_blank" rel="noopener">Directions</a>
        ${a.locator_url ? `<a href="${escapeHtml(a.locator_url)}" target="_blank" rel="noopener">Official page</a>` : ''}
      </div>`;
    const focus = () => {
      list.querySelectorAll('.loc-item').forEach(x => x.classList.remove('active'));
      li.classList.add('active');
      const m = locState.markers[a.id];
      if (m && locState.map) { locState.map.setView(m.getLatLng(), 16); m.openPopup(); }
    };
    li.addEventListener('click', (e) => { if (e.target.tagName !== 'A') focus(); });
    li.addEventListener('keydown', (e) => { if (e.key === 'Enter') focus(); });
    list.appendChild(li);
    if (locState.map && window.L) {
      const m = L.marker([a.lat, a.lon], { icon: L.divIcon({ className: '', html: `<div class="loc-pin ${escapeHtml(a.brand)}"></div>`, iconSize: [14, 14] }), title: a.name })
        .addTo(locState.map)
        .bindPopup(`<strong>${escapeHtml(a.name)}</strong><br>${a.distance_km} km${a.address ? '<br>' + escapeHtml(a.address) : ''}`);
      locState.markers[a.id] = m;
    }
  });
  // Keep every listed agency in view, so choosing a company never leaves an empty map
  const pins = Object.values(locState.markers).map(m => m.getLatLng());
  if (pins.length && locState.map) {
    if (locState.home) pins.push(L.latLng(locState.home.lat, locState.home.lon));
    locState.map.invalidateSize({ animate: false });
    locState.map.fitBounds(L.latLngBounds(pins), { padding: [30, 30], maxZoom: 15, animate: false });
  }
}

function renderChannels() {
  const box = document.getElementById('locChannels');
  const info = locState.info;
  if (!box || !info || !info.your_provider) return;
  const p = info.your_provider;
  const row = c => `<li><span>${escapeHtml(c.label)}</span><a href="${escapeHtml(c.href)}" ${c.href.startsWith('http') ? 'target="_blank" rel="noopener"' : ''}>${escapeHtml(c.value)}</a></li>`;
  const dist = info.your_distributor && info.your_distributor.name
    ? `<li><span>Your distributor: ${escapeHtml(info.your_distributor.name)}</span>${info.your_distributor.phone ? `<a href="tel:${escapeHtml(info.your_distributor.phone.replace(/\s/g, ''))}">${escapeHtml(info.your_distributor.phone)}</a>` : ''}</li>` : '';
  box.innerHTML = `
    <h4>Book with ${escapeHtml(p.name)}</h4>
    <ul>${dist}${p.channels.map(row).join('')}</ul>
    <h4>Emergency</h4>
    <ul>${(info.emergency || []).map(row).join('')}</ul>
    ${p.locator_url ? `<a href="${escapeHtml(p.locator_url)}" target="_blank" rel="noopener">Official ${escapeHtml(p.name)} distributor locator ↗</a>` : ''}`;
}

/* =====================================================================
   CYLINDER SAFETY CHECKS
   ===================================================================== */
function initSafetyChecks() {
  const sos = document.getElementById('sfOpenSosBtn');
  if (sos) sos.addEventListener('click', () => openSos(chatState.lang !== 'auto' ? chatState.lang : 'en'));
  const closeBtn = document.getElementById('sosCloseBtn');
  if (closeBtn) closeBtn.addEventListener('click', closeSos);
  document.addEventListener('keydown', (e) => {
    const ov = document.getElementById('sosOverlay');
    if (e.key === 'Escape' && ov && !ov.hidden) closeSos();
  });

  const quarters = { A: 'Jan–Mar', B: 'Apr–Jun', C: 'Jul–Sep', D: 'Oct–Dec' };
  const tcForm = document.getElementById('sfTestCodeForm');
  if (tcForm) tcForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const out = document.getElementById('sfTestCodeResult');
    try {
      const d = await ucPostJson('/api/safety/test-code', { code: document.getElementById('sfTestCodeInput').value });
      const period = `${quarters[d.letter]} ${d.year}`;
      const msg = {
        ok: `✓ ${d.code}: next safety test due ${period}. This cylinder is within its test period.`,
        soon: `${d.code}: safety test due soon (${period}). Safe to use; mention it to your distributor at the next refill.`,
        overdue: `⚠️ ${d.code}: test was due ${period}, so it's overdue. Don't accept this cylinder at delivery; ask for another or report it to your distributor.`
      }[d.status];
      out.className = 'sf-result ' + ({ ok: 'ok', soon: 'warn', overdue: 'bad' }[d.status]);
      out.textContent = msg + (d.plausible ? '' : ' (This year looks unusually far ahead; please re-check the code.)');
    } catch (err) {
      out.className = 'sf-result warn';
      out.textContent = err.message;
    }
  });

  const wForm = document.getElementById('sfWeightForm');
  if (wForm) wForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const out = document.getElementById('sfWeightResult');
    try {
      const d = await ucPostJson('/api/safety/weight-check', {
        tare_kg: parseFloat(document.getElementById('sfTareInput').value),
        gross_kg: parseFloat(document.getElementById('sfGrossInput').value)
      });
      if (d.within_tolerance) {
        out.className = 'sf-result ok';
        out.textContent = `✓ Net gas ${d.net_kg} kg (expected ${d.expected_kg} kg). Within tolerance.`;
      } else {
        out.className = 'sf-result bad';
        out.textContent = `⚠️ Net gas ${d.net_kg} kg: ${d.short_g} g short of ${d.expected_kg} kg (commonly cited tolerance: ${d.tolerance_g} g). Ask for a re-weigh in front of you, note the weight, date and time, and request a replacement or complain to your distributor.`;
      }
    } catch (err) {
      out.className = 'sf-result warn';
      out.textContent = err.message;
    }
  });
}
