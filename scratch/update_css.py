with open('frontend/static/css/style.css', 'r', encoding='utf-8') as f:
    css = f.read()

# 1. Update font import and global body font family
bento_tokens_and_styles = """
/* ========================================================
   BENTO GRID DESIGN SYSTEM (STRICT BENTO COMMITMENT)
   ======================================================== */

:root {
  --bento-bg: #F5F5F4;
  --bento-tile-white: #FFFFFF;
  --bento-tile-dark: #111111;
  --bento-tile-accent: #EA580C;
  --bento-border: 1px solid rgba(0, 0, 0, 0.08);
  --bento-radius: 24px;
  --bento-gap: 16px;
  --bento-pad: 24px;
  --bento-text-dark: #111111;
  --bento-text-muted: #4B5563;
  --bento-text-light: #FFFFFF;
}

[data-theme="dark"] {
  --bento-bg: #0F172A;
  --bento-tile-white: #1E293B;
  --bento-tile-dark: #0A0A0A;
  --bento-tile-accent: #EA580C;
  --bento-border: 1px solid rgba(255, 255, 255, 0.08);
  --bento-text-dark: #F8FAFC;
  --bento-text-muted: #94A3B8;
  --bento-text-light: #FFFFFF;
}

/* Force Geist font for all elements */
*, *::before, *::after, body, button, input, select, textarea {
  font-family: 'Geist Sans', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
}

body {
  background-color: var(--bento-bg) !important;
  background-image: none !important;
  color: var(--bento-text-dark) !important;
  margin: 0;
  padding: 0;
}

/* Eliminate gradient text across the entire interface */
.brand-title, [data-theme="light"] .brand-title, .headline-gradient, [data-theme="light"] .headline-gradient {
  background: none !important;
  -webkit-background-clip: unset !important;
  -webkit-text-fill-color: currentColor !important;
  color: var(--bento-text-dark) !important;
}

/* Uniform surfaces: 24px radius, 16px gap, 24px padding, hairline border, no shadows */
.top-header, .glass-panel, .card-header, .modal-dialog, .bento-tile {
  border-radius: var(--bento-radius) !important;
  box-shadow: none !important;
}

.app-container {
  max-width: 1360px;
  margin: 0 auto;
  padding: 24px;
}

.top-header {
  background: var(--bento-tile-white) !important;
  border: var(--bento-border) !important;
  padding: 16px 24px !important;
  margin-bottom: var(--bento-gap) !important;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: var(--bento-gap);
}

.status-pill {
  border-radius: var(--bento-radius) !important;
  border: var(--bento-border) !important;
}

.action-btn-circle {
  border-radius: var(--bento-radius) !important;
  border: var(--bento-border) !important;
}

/* Bento Grid Container */
.bento-section {
  margin-bottom: var(--bento-gap);
}

.bento-grid {
  display: grid;
  grid-template-columns: repeat(12, 1fr);
  gap: var(--bento-gap);
}

/* Bento Tile Surface: 24px radius, 24px padding, hairline border, no shadows */
.bento-tile {
  background: var(--bento-tile-white);
  border: var(--bento-border);
  border-radius: var(--bento-radius);
  padding: var(--bento-pad);
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  position: relative;
  overflow: hidden;
  box-sizing: border-box;
  animation: bentoAppear 0.4s cubic-bezier(0.16, 1, 0.3, 1) both;
  transition: transform 0.2s cubic-bezier(0.16, 1, 0.3, 1);
}

/* Motion: tiles appear in grid order with a 40ms stagger, once */
@keyframes bentoAppear {
  from {
    opacity: 0;
    transform: translateY(14px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.bento-tile:nth-child(1) { animation-delay: 40ms; }
.bento-tile:nth-child(2) { animation-delay: 80ms; }
.bento-tile:nth-child(3) { animation-delay: 120ms; }
.bento-tile:nth-child(4) { animation-delay: 160ms; }
.bento-tile:nth-child(5) { animation-delay: 200ms; }
.bento-tile:nth-child(6) { animation-delay: 240ms; }
.bento-tile:nth-child(7) { animation-delay: 280ms; }
.bento-tile:nth-child(8) { animation-delay: 320ms; }
.bento-tile:nth-child(9) { animation-delay: 360ms; }
.bento-tile:nth-child(10) { animation-delay: 400ms; }

/* Supporting Motion: a tile lifts 2px on hover; nothing else moves */
.bento-tile:hover {
  transform: translateY(-2px);
}

/* Prefers-reduced-motion: skip motion and show final state */
@media (prefers-reduced-motion: reduce) {
  .bento-tile,
  .bento-cover-image {
    animation: none !important;
    transition: none !important;
    transform: none !important;
  }
}

/* Bento Tile Typography */
.bento-title {
  font-size: 22px;
  font-weight: 700;
  line-height: 1.3;
  color: var(--bento-text-dark);
  margin: 0 0 8px 0;
  display: flex;
  align-items: center;
  gap: 8px;
}

.bento-hero-title {
  font-size: 24px;
  font-weight: 800;
  line-height: 1.25;
  color: var(--bento-text-dark);
  margin: 12px 0 10px 0;
}

.bento-stat {
  font-size: 32px;
  font-weight: 800;
  line-height: 1;
  letter-spacing: -0.02em;
  margin-bottom: 12px;
  color: var(--bento-text-dark);
}

.bento-body {
  font-size: 16px;
  line-height: 1.5;
  color: var(--bento-text-muted);
  margin: 0;
}

.bento-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 600;
  color: var(--bento-tile-accent);
  background: rgba(234, 88, 12, 0.1);
  padding: 4px 10px;
  border-radius: var(--bento-radius);
  align-self: flex-start;
  width: fit-content;
}

.bento-tag svg, .bento-tag i {
  width: 14px;
  height: 14px;
}

.bento-icon-wrap {
  width: 44px;
  height: 44px;
  border-radius: var(--bento-radius);
  background: rgba(234, 88, 12, 0.1);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 14px;
}

.bento-icon {
  width: 22px;
  height: 22px;
  stroke: var(--bento-tile-accent);
}

/* Exactly ONE Dark Tile (#111111) */
.bento-tile-dark {
  background: var(--bento-tile-dark) !important;
  color: #FFFFFF !important;
  border: 1px solid rgba(255, 255, 255, 0.1) !important;
}

.bento-tile-dark .bento-title,
.bento-tile-dark .bento-stat {
  color: #FFFFFF !important;
}

.bento-tile-dark .bento-body {
  color: #D1D5DB !important;
}

/* Exactly ONE Accent Tile (#EA580C) */
.bento-tile-accent {
  background: var(--bento-tile-accent) !important;
  color: #FFFFFF !important;
  border: 1px solid rgba(255, 255, 255, 0.2) !important;
}

.bento-tile-accent .bento-title,
.bento-tile-accent .bento-stat {
  color: #FFFFFF !important;
}

.bento-tile-accent .bento-body {
  color: #FFF7ED !important;
}

/* Hero Tile Buttons */
.bento-cta-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 20px;
  flex-wrap: wrap;
}

.bento-btn-primary {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: var(--bento-tile-accent);
  color: #FFFFFF;
  border: none;
  border-radius: var(--bento-radius);
  padding: 14px 22px;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  transition: opacity 0.15s ease;
  text-decoration: none;
}

.bento-btn-primary:hover {
  opacity: 0.92;
}

.bento-btn-primary svg, .bento-btn-primary i {
  width: 18px;
  height: 18px;
}

.bento-btn-secondary {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  background: transparent;
  color: var(--bento-text-dark);
  border: var(--bento-border);
  border-radius: var(--bento-radius);
  padding: 14px 22px;
  font-size: 16px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s ease;
  text-decoration: none;
}

.bento-btn-secondary:hover {
  background: rgba(0, 0, 0, 0.04);
}

.bento-btn-secondary svg, .bento-btn-secondary i {
  width: 18px;
  height: 18px;
}

/* Tile 7: Mascot Image Tile */
.bento-tile-image {
  padding: 0 !important;
  position: relative;
  overflow: hidden;
}

.bento-cover-image {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  transition: transform 0.3s cubic-bezier(0.16, 1, 0.3, 1);
}

.bento-tile:hover .bento-cover-image {
  transform: scale(1.03);
}

.bento-image-caption {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  padding: 16px 24px;
  background: linear-gradient(to top, rgba(0, 0, 0, 0.8) 0%, transparent 100%);
}

.bento-image-caption .bento-title {
  color: #FFFFFF !important;
  font-size: 18px;
  margin: 0;
}

/* Tile 6: Live Demo Tile */
.bento-demo-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}

.bento-demo-slider-wrap {
  background: rgba(0, 0, 0, 0.03);
  border: var(--bento-border);
  border-radius: var(--bento-radius);
  padding: 16px;
}

[data-theme="dark"] .bento-demo-slider-wrap {
  background: rgba(255, 255, 255, 0.03);
}

.bento-demo-slider-labels {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 14px;
  color: var(--bento-text-muted);
  margin-bottom: 8px;
}

.bento-val-highlight {
  font-size: 16px;
  font-weight: 700;
  color: var(--bento-tile-accent);
}

.bento-slider {
  width: 100%;
  height: 6px;
  accent-color: var(--bento-tile-accent);
  cursor: pointer;
  margin: 10px 0;
}

.bento-demo-output {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 10px;
  font-size: 15px;
  color: var(--bento-text-muted);
}

.bento-val-days {
  font-size: 18px;
  font-weight: 800;
  color: var(--bento-text-dark);
}

/* 12-Column Desktop Grid Placements */
#bentoTile1 {
  grid-column: span 6;
  grid-row: span 2;
}

#bentoTile2 {
  grid-column: span 3;
  grid-row: span 1;
}

#bentoTile3 {
  grid-column: span 3;
  grid-row: span 1;
}

#bentoTile4 {
  grid-column: span 3;
  grid-row: span 1;
}

#bentoTile5 {
  grid-column: span 3;
  grid-row: span 1;
}

#bentoTile6 {
  grid-column: span 6;
  grid-row: span 1;
}

#bentoTile7 {
  grid-column: span 3;
  grid-row: span 1;
  min-height: 200px;
}

#bentoTile8 {
  grid-column: span 3;
  grid-row: span 1;
}

#bentoTile9 {
  grid-column: span 6;
  grid-row: span 1;
}

#bentoTile10 {
  grid-column: span 6;
  grid-row: span 1;
}

/* Phone (390px wide / mobile): one column, ordered by importance, 2x1 tiles become full width, hero tile stays first */
@media (max-width: 860px) {
  .bento-grid {
    grid-template-columns: 1fr !important;
    gap: var(--bento-gap) !important;
  }

  .bento-tile {
    grid-column: span 1 !important;
    grid-row: auto !important;
  }

  #bentoTile1 { order: 1; }
  #bentoTile6 { order: 2; }
  #bentoTile3 { order: 3; }
  #bentoTile2 { order: 4; }
  #bentoTile4 { order: 5; }
  #bentoTile9 { order: 6; }
  #bentoTile8 { order: 7; }
  #bentoTile5 { order: 8; }
  #bentoTile7 { order: 9; min-height: 240px; }
  #bentoTile10 { order: 10; }
}

/* Dashboard Cards unified with Bento Surfaces */
.dashboard-grid {
  gap: var(--bento-gap) !important;
}

.secondary-grid {
  gap: var(--bento-gap) !important;
}

.glass-panel {
  background: var(--bento-tile-white) !important;
  border: var(--bento-border) !important;
  border-radius: var(--bento-radius) !important;
  padding: 0 !important;
  overflow: hidden;
}

.card-header {
  padding: 18px 24px 14px !important;
  border-bottom: var(--bento-border) !important;
}

.card-body {
  padding: var(--bento-pad) !important;
}
"""

css_updated = css + "\n" + bento_tokens_and_styles

with open('frontend/static/css/style.css', 'w', encoding='utf-8') as f:
    f.write(css_updated)

print("Updated frontend/static/css/style.css successfully!")
