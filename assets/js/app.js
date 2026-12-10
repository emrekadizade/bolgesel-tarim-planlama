/* =========================================================
   HavzaPlan — FastAPI İstemcisi, Leaflet Harita, Fiyat Şoku,
   İklim Stres Testi ve Rol Bazlı Yönetim Arayüzü
   ========================================================= */
(() => {
  'use strict';

  const API_BASE = '/api/v1';
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => [...el.querySelectorAll(s)];
  const nf = new Intl.NumberFormat('tr-TR');
  const nf1 = new Intl.NumberFormat('tr-TR', { maximumFractionDigits: 1 });
  const fmt = (n) => nf.format(Math.round(n || 0));
  const pct = (x) => `%${nf.format(Math.round((x || 0) * 100))}`;
  const mm3 = (m3) => `${nf1.format((m3 || 0) / 1e6)} M m³`;
  const km3 = (m3) => ((m3 || 0) >= 1e6 ? mm3(m3) : `${fmt(m3)} m³`);
  const tl = (v) => {
    const abs = Math.abs(v || 0);
    const sign = (v || 0) < 0 ? '-' : '';
    if (abs >= 1e6) return `${sign}${nf1.format(abs / 1e6)} M ₺`;
    return `${sign}${fmt(abs)} ₺`;
  };
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

  const COLOR_HEX = { red: '#d64545', yellow: '#e0a526', water: '#2f86c9', green: '#2f7d4f' };
  const WATER_CRIT = 0.85;

  const TOKEN_KEY = 'havzaplan_jwt';

  /* ---------------- App State ---------------- */
  const app = {
    token: null,
    user: null,                // { id, username, full_name, email, role } | null
    role: 'guest',             // guest | farmer | planner | admin
    selectedRegion: 'orta_akdeniz',
    selectedDistrict: null,    // { id, province_name, name, region_id, ... }
    tempDelta: 0.0,
    rainDelta: 0.0,
    mapMode: 'street',         // street | satellite | svg
    mapLayer: 'basins',        // basins (30) | districts (973)
    chartTab: 'water',         // water | efficiency | health
    showAllChart: false,
    regions: [],
    provinces: [],
    allDistricts: [],
    products: [],
    regionProducts: {},        // regionId -> { region, products }
    plans: [],
    farmers: [],
    crisis: [],
    dashboard: null,
    lastSim: null,
    swappedFrom: null,
    regDoc: { name: null, data: null },
    leaflet: null,
    leafletMarkers: {},
    clusterGroup: null,
    tileLayers: {},
  };

  /* ---------------- API Helper ---------------- */
  async function api(path, opts = {}) {
    const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) };
    if (app.token) headers.Authorization = `Bearer ${app.token}`;
    const res = await fetch(`${API_BASE}${path}`, { ...opts, headers });
    if (!res.ok) {
      let detail = `Sunucu hatası (${res.status})`;
      try { const err = await res.json(); if (err.detail) detail = err.detail; } catch (_) {}
      throw new Error(detail);
    }
    return res.json();
  }

  function climateQuery() {
    return `?temp_delta=${encodeURIComponent(app.tempDelta)}&rain_delta=${encodeURIComponent(app.rainDelta)}`;
  }

  function toast(msg, icon = '✅') {
    const el = document.createElement('div');
    el.className = 'toast';
    el.innerHTML = `<span class="t-icon">${icon}</span><span>${msg}</span>`;
    $('#toasts').appendChild(el);
    setTimeout(() => { el.classList.add('out'); setTimeout(() => el.remove(), 300); }, 3800);
  }

  const bar = (fill, color, extra = '') =>
    `<div class="bar ${color}"><i style="width:${Math.min(100, Math.max(0, (fill || 0) * 100)).toFixed(1)}%"></i>${extra}</div>`;
  const thresholdMark = `<span class="threshold" style="left:${WATER_CRIT * 100}%"></span>`;
  const fillColor = (f) => (f >= 1 ? 'red' : f > 0.7 ? 'yellow' : 'green');

  /* ---------------- Data Loading ---------------- */
  async function refreshAll(keepForm = true) {
    const q = climateQuery();
    const isReviewer = app.role === 'planner' || app.role === 'admin';
    const [regions, products, plans, crisis, dashboard, detail, farmers, provinces, districts] = await Promise.all([
      api(`/regions${q}`),
      app.products.length ? Promise.resolve(app.products) : api('/products'),
      api('/plans'),
      api('/admin/crisis'),
      api(`/dashboard/water-savings${q}`),
      api(`/regions/${app.selectedRegion}/allowed-products${q}`),
      isReviewer ? api('/farmers/pending').catch(() => []) : Promise.resolve([]),
      app.provinces.length ? Promise.resolve(app.provinces) : api('/provinces'),
      app.allDistricts.length ? Promise.resolve(app.allDistricts) : api('/districts?limit=1000'),
    ]);

    app.regions = regions;
    app.products = products;
    app.plans = plans;
    app.farmers = farmers;
    app.crisis = crisis;
    app.dashboard = dashboard;
    app.provinces = provinces;
    app.allDistricts = districts;
    app.regionProducts[app.selectedRegion] = detail;

    // Simülatör seçili havzası farklıysa onun ürünlerini de çek
    const simReg = $('#simRegion').value || 'orta_akdeniz';
    if (!app.regionProducts[simReg]) {
      app.regionProducts[simReg] = await api(`/regions/${simReg}/allowed-products${q}`);
    }

    renderAll(keepForm);
  }

  async function refreshRegionDetail(regionId) {
    const detail = await api(`/regions/${regionId}/allowed-products${climateQuery()}`);
    app.regionProducts[regionId] = detail;
    return detail;
  }

  /* ---------------- Auth & Role UI ---------------- */
  const ROLE_META = {
    guest: {
      icon: '🔒',
      tag: '👀 Misafir Görünümü',
      short: 'Misafir',
      title: 'Misafir Görünümü',
      desc: 'Haritayı, iklim stres testini ve fiyat şoku simülatörünü serbestçe deneyebilirsiniz. Plan kaydetmek, onaylamak veya kriz modunu yönetmek için giriş yapın.',
      cta: { label: '🔐 Giriş Yap', openAuth: true },
    },
    farmer: {
      icon: '👨‍🌾',
      tag: '👨‍🌾 Çiftçi',
      short: 'Çiftçi',
      title: 'Çiftçi Hesabı',
      desc: 'Ekim planı gönderebilirsiniz. Yığılma uyarısı alan planlar otomatik olarak İl Planlamacısı onay kuyruğuna iletilir.',
      cta: { label: 'Simülatöre Git →', href: '#simulator' },
    },
    planner: {
      icon: '📋',
      tag: '📋 Planlamacı',
      short: 'Planlamacı',
      title: 'İl Planlamacısı Hesabı',
      desc: 'Bekleyen çiftçi ekim başvurularını onaylayabilir veya reddedebilir, havza kota doluluklarını takip edebilirsiniz.',
      cta: { label: 'Onay Kuyruğunu Gör →', href: '#plannerQueueCard' },
    },
    admin: {
      icon: '⚙️',
      tag: '⚙️ Yönetici',
      short: 'Yönetici',
      title: 'Bakanlık Yöneticisi Hesabı',
      desc: 'Tam yetki aktif: ürün bazlı kriz modunu yönetebilir, havza su bütçelerini ve ürün kota tavanlarını güncelleyebilirsiniz.',
      cta: { label: 'Yönetim Paneline Git →', href: '#kriz' },
    },
  };

  function applyAuth(user, token) {
    app.user = user;
    app.token = token;
    app.role = user ? user.role : 'guest';
    document.body.dataset.role = app.role;
    try {
      if (token) localStorage.setItem(TOKEN_KEY, token);
      else localStorage.removeItem(TOKEN_KEY);
    } catch (_) {}
    $('#simUser').value = user ? user.full_name : 'Misafir';
    renderAuthNav();
    renderRoleBanner();
    renderPlannerQueue();
    renderFarmerVerifyList();
    renderExportControls();
    renderCrisis();
    renderAdminEditor();
    renderDetail();
    if (app.lastSim) {
      updateSaveButtonState();
    }
  }

  function isUnverifiedFarmer() {
    return !!(app.user && app.role === 'farmer' && app.user.verification_status !== 'verified');
  }

  function updateSaveButtonState() {
    const saveBtn = $('#savePlanBtn');
    if (!app.lastSim) { saveBtn.disabled = true; return; }
    if (app.lastSim.level === 'rejected') {
      saveBtn.disabled = true;
      saveBtn.textContent = 'Planı Kaydet';
      return;
    }
    if (!app.user) {
      saveBtn.disabled = false;
      saveBtn.textContent = '🔐 Giriş Yap & Kaydet';
    } else if (isUnverifiedFarmer()) {
      saveBtn.disabled = true;
      saveBtn.textContent = '⏳ ÇKS Onayı Bekleniyor';
    } else {
      saveBtn.disabled = false;
      saveBtn.textContent = (app.role === 'farmer' && app.lastSim.level === 'warning') ? 'Onaya Gönder' : 'Planı Kaydet';
    }
  }

  function renderAuthNav() {
    const pendingPlans = app.plans.filter((p) => p.approval_status === 'pending').length;
    const pendingFarmers = (app.dashboard && app.dashboard.pending_farmers) || 0;
    const totalPending = pendingPlans + pendingFarmers;
    if (!app.user) {
      $('#authDesktop').innerHTML = `<button type="button" class="btn btn-sm btn-outline btn-logout" data-open-auth="ÇKS / TÜRKVET bilgilerinizle yeni çiftçi hesabı oluşturun." data-auth-mode="register">📝 Kayıt Ol</button><button type="button" class="btn btn-sm btn-wheat" data-open-auth="Hesabınızla giriş yapın" data-auth-mode="login">🔐 Giriş Yap</button>`;
      $('#authMobile').innerHTML = `<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px"><button type="button" class="btn btn-outline" data-open-auth="Yeni çiftçi hesabı oluşturun" data-auth-mode="register">📝 Kayıt Ol</button><button type="button" class="btn btn-primary" data-open-auth="Hesabınızla giriş yapın" data-auth-mode="login">🔐 Giriş Yap</button></div>`;
      return;
    }
    const meta = ROLE_META[app.role];
    const badge = (app.role === 'planner' || app.role === 'admin') && totalPending > 0
      ? `<span class="role-badge" title="Bekleyen plan ve çiftçi onayları">${totalPending}</span>` : '';
    const vBadge = app.role === 'farmer'
      ? (app.user.verification_status === 'verified' ? ' ✅' : app.user.verification_status === 'rejected' ? ' ⛔' : ' ⏳')
      : '';
    const pill = `<span class="user-pill"><span>${meta.icon} ${esc(app.user.full_name)}${vBadge}</span><span class="up-role">${meta.short}</span>${badge}</span>`;
    $('#authDesktop').innerHTML = `${pill}<button type="button" class="btn btn-sm btn-outline btn-logout" data-open-auth="Farklı bir hesapla giriş yapın" data-auth-mode="login">Değiştir</button><button type="button" class="btn btn-sm btn-outline btn-logout" data-logout>Çıkış</button>`;
    $('#authMobile').innerHTML = `${pill}<div style="display:grid;grid-template-columns:1fr 1fr;gap:8px"><button type="button" class="btn btn-sm btn-outline" data-open-auth="Farklı bir hesapla giriş yapın" data-auth-mode="login">Hesap Değiştir</button><button type="button" class="btn btn-sm btn-danger" data-logout>Çıkış Yap</button></div>`;
  }

  function renderRoleBanner() {
    const meta = ROLE_META[app.role];
    const who = app.user ? `<b>${esc(app.user.full_name)}</b> (${esc(app.user.username)}) · ` : '';
    let desc = meta.desc;
    let tagHtml = `<span class="rb-tag">${meta.tag}</span>`;
    if (app.user && app.role === 'farmer') {
      const cks = app.user.cks_number ? `ÇKS/TÜRKVET: <b>${esc(app.user.cks_number)}</b> · ` : '';
      if (app.user.verification_status === 'pending') {
        tagHtml = `<span class="rb-tag" style="background:var(--yellow-l);color:#855904">⏳ ÇKS Onayı Bekleniyor</span>`;
        desc = `${cks}Kaydınız Planlamacı/Yönetici onayı bekliyor. Simülasyon yapabilirsiniz ancak ekim planı kaydetme yetkisi onay sonrası açılır.`;
      } else if (app.user.verification_status === 'rejected') {
        tagHtml = `<span class="rb-tag" style="background:var(--red-l);color:#8c2323">⛔ ÇKS Reddedildi</span>`;
        desc = `${cks}ÇKS doğrulamanız reddedildi; lütfen bilgilerinizi kontrol edin.`;
      } else {
        desc = `${cks}✅ ÇKS doğrulandı. ${meta.desc}`;
      }
    }
    $('#roleBannerText').innerHTML = `${tagHtml}<span>${who}${desc}</span>`;
    if (meta.cta.openAuth) {
      $('#roleBannerActions').innerHTML = `
        <button type="button" class="btn btn-sm btn-outline" data-open-auth="Yeni çiftçi kaydı oluşturun" data-auth-mode="register">📝 Yeni Çiftçi Kaydı</button>
        <button type="button" class="btn btn-sm btn-primary" data-open-auth="Yetkili işlem yapmak için giriş yapın" data-auth-mode="login">${meta.cta.label}</button>`;
    } else if (app.role === 'planner' || app.role === 'admin') {
      $('#roleBannerActions').innerHTML = `
        <button type="button" class="btn btn-sm btn-outline" data-export-csv="plans">📊 Planlar (CSV)</button>
        <button type="button" class="btn btn-sm btn-outline" data-export-csv="quotas">📊 Kotalar (CSV)</button>
        <a href="${meta.cta.href}" class="btn btn-sm btn-primary">${meta.cta.label}</a>`;
    } else {
      $('#roleBannerActions').innerHTML = `<a href="${meta.cta.href}" class="btn btn-sm btn-outline">${meta.cta.label}</a>`;
    }
  }

  function setAuthTab(mode = 'login') {
    $$('[data-auth-tab]').forEach((b) => {
      const on = b.dataset.authTab === mode;
      b.classList.toggle('active', on);
      b.setAttribute('aria-selected', String(on));
    });
    $$('[data-auth-pane]').forEach((p) => p.classList.toggle('active', p.dataset.authPane === mode));
  }

  function openAuthModal(reason = 'Rolünüze göre yetkileri açmak için kullanıcı adı ve şifrenizle giriş yapın.', mode = 'login') {
    $('#authModalReason').textContent = reason;
    $('#loginError').classList.add('is-hidden');
    $('#regError').classList.add('is-hidden');
    setAuthTab(mode);
    $('#authModal').classList.remove('is-hidden');
    document.body.style.overflow = 'hidden';
    setTimeout(() => (mode === 'register' ? $('#regName') : $('#loginUsername')).focus(), 40);
  }

  function closeAuthModal() {
    $('#authModal').classList.add('is-hidden');
    document.body.style.overflow = '';
  }

  function logout() {
    applyAuth(null, null);
    $('#loginUsername').value = '';
    $('#loginPassword').value = '';
    toast('Oturum kapatıldı (Misafir görünümü).', '👋');
  }

  /* ---------------- Render: Hero ---------------- */
  function renderHero() {
    const d = app.dashboard;
    if (!d) return;
    $('#heroKpis').innerHTML = [
      [d.total_regions, 'Tarım havzası'],
      [fmt(d.total_districts || 973), 'İlçe (81 il)'],
      [d.total_products, 'Ürün & yem bitkisi'],
      [nf1.format(d.saved_water_m3 / 1e6), 'M m³ su kurtarıldı'],
    ].map(([b, s]) => `<div class="hero-kpi"><b>${b}</b><span>${s}</span></div>`).join('');

    let html = d.hero_meters.map((m) => `
      <div class="hc-meter">
        <div class="hc-row"><span class="hc-name">${m.icon} ${esc(m.name)} <small>· ${esc(m.region_short)}</small></span><span class="badge badge-${m.status_color}">${esc(m.status_label)}</span></div>
        ${bar(m.fill, fillColor(m.fill))}
      </div>`).join('');

    const ic = app.regions.find((r) => r.id === 'konya_kapali') || app.regions[0];
    if (ic) {
      html += `<div class="hc-meter">
        <div class="hc-row"><span class="hc-name">💧 Su bütçesi <small>· ${esc(ic.short_name)}</small></span><span class="badge badge-${ic.dry_mode ? 'red' : 'yellow'}">${pct(ic.water_pct)}</span></div>
        ${bar(ic.water_pct, ic.water_color, thresholdMark)}
      </div>`;
    }
    $('#heroMeters').innerHTML = html;

    $('#waterMini').innerHTML = ['konya_kapali', 'tuz_golu', 'gap_harran', 'dogu_karadeniz']
      .map((id) => app.regions.find((r) => r.id === id))
      .filter(Boolean)
      .map((r) => `<div class="wm-row"><span>${esc(r.short_name)}</span>${bar(r.water_pct, r.water_color, thresholdMark)}<span>${pct(r.water_pct)}</span></div>`)
      .join('');
  }

  /* ---------------- Render: Climate Summary ---------------- */
  function renderClimateSummary() {
    $('#tempDeltaVal').textContent = `+${nf1.format(app.tempDelta)} °C`;
    $('#rainDeltaVal').textContent = `%${app.rainDelta}`;
    const dryCount = app.regions.filter((r) => r.dry_mode).length;
    const heatCount = app.regions.reduce((s, r) => s + (r.heat_risk_count || 0), 0);
    const stressed = app.tempDelta > 0 || app.rainDelta < 0;
    const el = $('#climateSummary');
    el.classList.toggle('stressed', stressed && (dryCount >= 2 || heatCount > 0));
    el.innerHTML = `
      <span>☀️ Kuru tarım havzası: <b>${dryCount} / ${app.regions.length}</b></span>
      <span>🔥 Sıcaklık riski taşıyan ürün: <b>${heatCount}</b></span>
      <span>${stressed ? '⚠️ Stres senaryosu aktif' : '✅ Mevcut iklim normali'}</span>`;
  }

  /* ---------------- Render: Leaflet + Fallback SVG Map ---------------- */
  const TR_BOUNDS = [[35.6, 26.0], [42.1, 44.5]];

  function fitTurkeyMap() {
    if (!app.leaflet) return;
    app.leaflet.invalidateSize();
    app.leaflet.fitBounds(TR_BOUNDS, { padding: [18, 18] });
  }

  function initLeaflet() {
    if (typeof L === 'undefined' || app.leaflet) return;
    try {
      const map = L.map('leafletMap', {
        center: [39.0, 35.2],
        zoom: 5.5,
        zoomSnap: 0.25,
        minZoom: 4,
        maxZoom: 10,
        scrollWheelZoom: false,
      });
      app.tileLayers.street = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '&copy; OpenStreetMap',
      });
      app.tileLayers.satellite = L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {
        attribution: '&copy; Esri',
      });
      app.tileLayers.street.addTo(map);
      app.leaflet = map;
      setTimeout(fitTurkeyMap, 80);
    } catch (_) {
      setMapMode('svg');
    }
  }

  function setMapMode(mode) {
    app.mapMode = mode;
    $$('[data-map-mode]').forEach((b) => b.classList.toggle('active', b.dataset.mapMode === mode));
    const useSvg = mode === 'svg' || typeof L === 'undefined';
    $('#leafletMap').classList.toggle('is-hidden', useSvg);
    $('#mapWrap').classList.toggle('is-hidden', !useSvg);

    if (!useSvg) {
      initLeaflet();
      if (app.leaflet) {
        if (mode === 'satellite') {
          if (app.leaflet.hasLayer(app.tileLayers.street)) app.leaflet.removeLayer(app.tileLayers.street);
          app.tileLayers.satellite.addTo(app.leaflet);
        } else {
          if (app.leaflet.hasLayer(app.tileLayers.satellite)) app.leaflet.removeLayer(app.tileLayers.satellite);
          app.tileLayers.street.addTo(app.leaflet);
        }
        setTimeout(() => app.leaflet.invalidateSize(), 60);
      }
    }
    renderMap();
  }

  const PROJ = { lon0: 25.6, lat0: 42.25, kx: 60, ky: 76 };
  const proj = ([lon, lat]) => [(lon - PROJ.lon0) * PROJ.kx, (PROJ.lat0 - lat) * PROJ.ky];

  function renderMap() {
    // Leaflet markers (30 Havza veya 973 İlçe MarkerCluster)
    if (app.leaflet && app.mapMode !== 'svg') {
      Object.values(app.leafletMarkers).forEach((m) => m.remove());
      app.leafletMarkers = {};
      if (app.clusterGroup) {
        app.leaflet.removeLayer(app.clusterGroup);
        app.clusterGroup = null;
      }

      if (app.mapLayer === 'districts' && app.allDistricts.length && typeof L.markerClusterGroup === 'function') {
        const regMap = Object.fromEntries(app.regions.map((r) => [r.id, r]));
        const cluster = L.markerClusterGroup({ maxClusterRadius: 48, showCoverageOnHover: false });
        app.allDistricts.forEach((dist) => {
          const r = regMap[dist.region_id];
          const hex = COLOR_HEX[(r && r.water_color) || 'water'] || '#2f86c9';
          const isSel = app.selectedDistrict && app.selectedDistrict.id === dist.id;
          const sz = isSel ? 18 : 12;
          const icon = L.divIcon({
            className: '',
            iconSize: [sz, sz],
            iconAnchor: [sz / 2, sz / 2],
            html: `<div style="width:${sz}px;height:${sz}px;border-radius:50%;background:${hex};border:2px solid ${isSel ? '#17251b' : '#fff'};box-shadow:0 2px 6px rgba(0,0,0,.3)"></div>`,
          });
          const m = L.marker([dist.lat, dist.lon], { icon, title: `${dist.province_name} / ${dist.name}` })
            .bindTooltip(`<b>${esc(dist.province_name)} / ${esc(dist.name)}</b><br/>${esc(dist.region_short)}`, { direction: 'top' })
            .on('click', () => selectDistrict(dist, true));
          cluster.addLayer(m);
        });
        app.clusterGroup = cluster;
        app.leaflet.addLayer(cluster);
      } else {
        app.regions.forEach((r) => {
          const hex = COLOR_HEX[r.water_color] || '#2f86c9';
          const narrow = window.innerWidth < 680;
          const isSel = r.id === app.selectedRegion;
          const size = isSel ? (narrow ? 38 : 44) : (narrow ? 28 : 34);
          const icon = L.divIcon({
            className: '',
            iconSize: [size, size],
            iconAnchor: [size / 2, size / 2],
            html: `<div class="basin-pin ${isSel ? 'active' : ''}" style="width:${size}px;height:${size}px;background:${hex}">
              <span style="font-size:${narrow ? 9 : 10}px">${pct(r.water_pct)}</span></div>`,
          });
          const marker = L.marker([r.lat, r.lon], { icon })
            .bindTooltip(`<b>${esc(r.name)}</b><br/>Su: ${pct(r.water_pct)} · ${r.district_count} ilçe`, { direction: 'top' })
            .addTo(app.leaflet)
            .on('click', () => { app.selectedDistrict = null; selectRegion(r.id, true); });
          app.leafletMarkers[r.id] = marker;
        });
      }
    }

    // SVG schematic map (fallback / Şematik)
    if (typeof TR_OUTLINE !== 'undefined') {
      const W = (45.0 - PROJ.lon0) * PROJ.kx;
      const H = (PROJ.lat0 - 35.6) * PROJ.ky;
      const land = TR_OUTLINE.map((poly) => `<polygon class="map-land" points="${poly.map((pt) => proj(pt).map((v) => v.toFixed(1)).join(',')).join(' ')}"/>`).join('');
      let grid = '<g class="map-grid">';
      for (let lon = 26; lon <= 45; lon += 2) { const [x] = proj([lon, 0]); grid += `<line x1="${x}" y1="0" x2="${x}" y2="${H}"/>`; }
      for (let lat = 36; lat <= 42; lat += 1) { const [, y] = proj([0, lat]); grid += `<line x1="0" y1="${y}" x2="${W}" y2="${y}"/>`; }
      grid += '</g>';

      const markers = app.regions.map((r) => {
        const [x, y] = proj([r.lon, r.lat]);
        const c = COLOR_HEX[r.water_color] || '#2f86c9';
        const rad = app.selectedRegion === r.id ? 26 : 19;
        return `<g class="marker ${app.selectedRegion === r.id ? 'active' : ''}" data-region="${r.id}" tabindex="0" role="button" aria-label="${esc(r.name)}, su ${pct(r.water_pct)}">
          <circle class="ring" cx="${x}" cy="${y}" r="${rad + 6}"/>
          <circle class="core" cx="${x}" cy="${y}" r="${rad}" fill="${c}"/>
          <text class="m-pct" x="${x}" y="${y + 5}" text-anchor="middle" style="font-size:13px">${pct(r.water_pct)}</text>
        </g>`;
      }).join('');
      $('#mapWrap').innerHTML = `<svg viewBox="0 0 ${W.toFixed(0)} ${H.toFixed(0)}" role="img" aria-label="Türkiye 30 tarım havzası haritası">${grid}${land}${markers}</svg>`;
    }
  }

  /* ---------------- Render: Chips, Detail & Charts ---------------- */
  function renderChips() {
    $('#regionChips').innerHTML = app.regions.map((r) => `
      <button class="chip ${app.selectedRegion === r.id ? 'active' : ''}" role="tab" aria-selected="${app.selectedRegion === r.id}" data-region="${r.id}">
        <i class="dot dot-${r.water_color}"></i>${esc(r.short_name)}
      </button>`).join('');
  }

  function ringGauge(value, color, label) {
    const R = 40, C = 2 * Math.PI * R;
    return `<div class="ring-gauge">
      <svg viewBox="0 0 100 100"><circle class="rg-bg" cx="50" cy="50" r="${R}"/>
      <circle class="rg-fg" cx="50" cy="50" r="${R}" stroke="${COLOR_HEX[color]}" stroke-dasharray="${C.toFixed(1)}" stroke-dashoffset="${(C * (1 - Math.min(1, value))).toFixed(1)}"/></svg>
      <div class="rg-text"><div><b>${pct(value)}</b><small>${label}</small></div></div>
    </div>`;
  }

  function renderDetail() {
    const payload = app.regionProducts[app.selectedRegion];
    if (!payload) return;
    const r = payload.region;
    const items = payload.products;

    let alerts = '';
    if (r.dry_mode) alerts += `<div class="alert alert-red">⚠️ <span><b>Kuru tarım modu aktif.</b> Etkin su bütçesi kritik eşiği (%85) aştı; yalnızca kuraklığa dayanıklı ürünlere izin veriliyor.</span></div>`;
    else if (r.water_pct >= 0.7) alerts += `<div class="alert alert-yellow">💧 <span><b>Su stresi.</b> Kritik eşiğe ${pct(WATER_CRIT - r.water_pct)} kaldı; yüksek su tüketen ürünler yakında kilitlenebilir.</span></div>`;
    if (r.heat_risk_count > 0) alerts += `<div class="alert alert-yellow">🌡️ <span><b>Sıcaklık stresi (${r.effective_summer_temp} °C):</b> Bu havzada ${r.heat_risk_count} ürün üst sıcaklık sınırını aşıyor.</span></div>`;

    let livestock = '';
    if (r.livestock) {
      const feed = items.filter((x) => x.category === 'yem');
      const fp = feed.reduce((s, x) => s + x.current_planned_decare, 0);
      const fm = feed.reduce((s, x) => s + x.max_quota_decare, 0);
      livestock = `<div class="livestock-box">
        <div><b>${nf1.format(r.livestock / 1e6)} M</b><span>Büyükbaş hayvan varlığı (BBHB)</span></div>
        <div><b>${pct(fm ? fp / fm : 0)}</b><span>Kaba yem doluluğu (${fmt(fp)} / ${fmt(fm)} dönüm)</span></div>
      </div>`;
    }

    const list = items.map((it) => {
      const tags = [
        it.is_primary_hub ? '<span class="badge badge-hub">★ Anavatan</span>' : '<span class="badge" style="background:#f0f0ea;color:#66736a">İkincil</span>',
        r.livestock && it.category === 'yem' ? '<span class="badge badge-feed">Öncelikli destek</span>' : '',
        it.drought_tolerant ? '<span class="badge badge-dry">Kuru tarım</span>' : '',
        it.price_shock_pct > 0 ? `<span class="badge badge-red">Fiyat şoku -%${Math.round(it.price_shock_pct)}</span>` : '',
      ].join('');

      const adminQuotaEdit = app.role === 'admin'
        ? `<div class="rule-bottom" style="margin-top:8px;padding-top:6px;border-top:1px dashed var(--line)">
             <span>Yönetici kota tavanı:</span>
             <span style="display:inline-flex;gap:6px;align-items:center">
               <input type="number" min="100" step="500" value="${Math.round(it.max_quota_decare)}" data-quota-input="${it.rule_id}" style="width:92px;padding:4px 8px;border:1px solid var(--line);border-radius:8px;font-size:.8rem" />
               <button type="button" class="btn btn-sm btn-outline" data-quota-save="${it.rule_id}" style="min-height:30px;padding:3px 10px">Kaydet</button>
             </span>
           </div>`
        : '';

      return `<li class="rule ${it.status}">
        <div class="rule-top">
          <span class="rule-icon">${it.icon}</span>
          <div class="rule-name"><b>${esc(it.name)}</b><div class="rule-tags">${tags}</div></div>
          <span class="badge badge-${it.status_color}">${esc(it.status_label)}</span>
        </div>
        ${bar(it.fill, it.status === 'locked' ? 'red' : fillColor(it.fill))}
        <div class="rule-bottom">
          <span><b style="color:var(--ink)">${fmt(it.current_planned_decare)}</b> / ${fmt(it.max_quota_decare)} dönüm · ${pct(it.fill)} · ${fmt(it.water_need_per_decare_m3)} m³/dönüm</span>
          <button type="button" class="rule-sim" data-sim-region="${r.id}" data-sim-product="${it.product_id}">Simüle et →</button>
        </div>
        ${it.status !== 'active' ? `<div class="rule-bottom" style="margin-top:4px"><span>↳ ${esc(it.status_reason)}</span></div>` : ''}
        ${adminQuotaEdit}
      </li>`;
    }).join('');

    let districtBanner = '';
    if (app.selectedDistrict && app.selectedDistrict.region_id === r.id) {
      const d = app.selectedDistrict;
      const prodMap = Object.fromEntries(app.products.map((p) => [p.id, p]));
      const cropBadges = (d.primary_crops || []).map((pid) => {
        const pr = prodMap[pid];
        return pr ? `<span class="badge badge-green">${pr.icon} ${esc(pr.name)}</span>` : '';
      }).join('');
      const firstCrop = (d.primary_crops && d.primary_crops[0]) || (items[0] && items[0].product_id) || 'bugday';
      districtBanner = `<div class="district-profile">
        <div class="dp-head">
          <b>📍 Seçili İlçe: ${esc(d.province_name)} / ${esc(d.name)}</b>
          <button type="button" class="btn btn-sm btn-primary" data-sim-region="${r.id}" data-sim-product="${firstCrop}" style="min-height:30px;padding:4px 12px">Bu ilçede simüle et →</button>
        </div>
        <div class="dp-meta">Yüzölçümü: ${fmt(d.area_km2)} km² · Nüfus: ${fmt(d.population)} · Rakım: ${fmt(d.altitude)} m ${d.is_coastal ? '· Kıyı' : '· İç kesim'}</div>
        <div class="dp-crops">${cropBadges}</div>
      </div>`;
    }

    $('#regionDetail').innerHTML = `
      ${districtBanner}
      <div class="rd-head">
        <div>
          <span class="eyebrow">Seçili havza · ${r.district_count || 0} ilçe</span>
          <h3>${esc(r.name)}</h3>
          <p class="rd-meta">${esc(r.climate_type)} · Rakım ${fmt(r.avg_altitude)} m · Yaz ${r.effective_summer_temp} °C</p>
        </div>
        ${ringGauge(r.water_pct, r.water_color, 'Su')}
      </div>
      <div class="rd-badges">
        <span class="badge badge-water">🎯 ${esc(r.focus)}</span>
        <span class="badge badge-green">₺ ${nf1.format(r.water_efficiency_tl_per_m3)} ₺/m³ verimlilik</span>
        ${r.livestock ? '<span class="badge badge-feed">🐄 Hayvancılık havzası</span>' : ''}
        ${r.dry_mode ? '<span class="badge badge-red">Kuru tarım modu</span>' : ''}
      </div>
      <div class="water-meter">
        <div class="wmeter-top"><b>Etkin yıllık su bütçesi</b><span>${mm3(r.used_water_m3)} / ${mm3(r.effective_water_budget_m3)}</span></div>
        ${bar(r.water_pct, r.water_color, thresholdMark)}
      </div>
      ${alerts}
      ${livestock}
      <h4 class="list-head"><span>Ürün kotaları (${items.length})</span><code class="api-tag">GET /regions/${r.id}/allowed-products</code></h4>
      <ul class="rule-list">${list}</ul>`;
  }

  function renderWaterChart() {
    const tab = app.chartTab;
    const hint = $('#chartHint');
    if (tab === 'water') {
      hint.textContent = 'Kesikli çizgi: %85 kritik eşik → yalnızca kuru tarım (en stresli havzalar üstte)';
      const sorted = [...app.regions].sort((a, b) => b.water_pct - a.water_pct);
      const visible = app.showAllChart ? sorted : sorted.slice(0, 10);
      const toggleBtn = sorted.length > 10
        ? `<div style="text-align:center;margin-top:8px"><button type="button" class="btn btn-sm btn-outline" data-toggle-chart>${app.showAllChart ? 'İlk 10 havzayı göster' : `Tüm ${sorted.length} havzayı göster`}</button></div>`
        : '';
      $('#waterChart').innerHTML = visible.map((r) => `
        <div class="wc-row ${app.selectedRegion === r.id ? 'active' : ''}" data-region="${r.id}" role="button" tabindex="0">
          <span class="wc-name">${esc(r.short_name)}</span>
          ${bar(r.water_pct, r.water_color, thresholdMark)}
          <span class="wc-val"><b>${pct(r.water_pct)}</b> · ${mm3(r.used_water_m3)}</span>
        </div>`).join('') + toggleBtn;
      return;
    }

    if (tab === 'efficiency') {
      hint.textContent = 'Her 1 m³ sulama suyuna karşılık tahmini net tarımsal gelir (₺/m³)';
      const list = (app.dashboard && app.dashboard.basin_efficiency) || [];
      const visible = app.showAllChart ? list : list.slice(0, 10);
      const maxEff = Math.max(1, ...list.map((x) => x.tl_per_m3));
      const toggleBtn = list.length > 10
        ? `<div style="text-align:center;margin-top:8px"><button type="button" class="btn btn-sm btn-outline" data-toggle-chart>${app.showAllChart ? 'İlk 10 havzayı göster' : `Tüm ${list.length} havzayı göster`}</button></div>`
        : '';
      $('#waterChart').innerHTML = visible.map((b) => `
        <div class="wc-row ${app.selectedRegion === b.id ? 'active' : ''}" data-region="${b.id}" role="button" tabindex="0">
          <span class="wc-name">${esc(b.short_name)}</span>
          ${bar(b.tl_per_m3 / maxEff, 'green')}
          <span class="wc-val"><b>${nf1.format(b.tl_per_m3)} ₺/m³</b></span>
        </div>`).join('') + toggleBtn;
      return;
    }

    // Kota sağlık dağılımı
    const d = app.dashboard;
    if (!d) return;
    hint.textContent = `Toplam ${d.total_rules} havza-ürün kuralının canlı sağlık dağılımı`;
    const tot = Math.max(1, d.total_rules);
    const gp = (d.active_rules / tot) * 100;
    const yp = (d.warning_rules / tot) * 100;
    const rp = (d.locked_rules / tot) * 100;
    $('#waterChart').innerHTML = `
      <div class="health-stack">
        <span style="width:${gp}%;background:var(--green)">${d.active_rules}</span>
        <span style="width:${yp}%;background:var(--yellow)">${d.warning_rules}</span>
        <span style="width:${rp}%;background:var(--red)">${d.locked_rules}</span>
      </div>
      <div class="health-legend">
        <div class="hl-card"><b style="color:var(--green)">${d.active_rules} kural</b><span>Yeşil · Arz dengeli, fiyat istikrarlı</span></div>
        <div class="hl-card"><b style="color:var(--yellow)">${d.warning_rules} kural</b><span>Sarı · Yığılma uyarısı &amp; fiyat şoku riski</span></div>
        <div class="hl-card"><b style="color:var(--red)">${d.locked_rules} kural</b><span>Kırmızı · Kota / su / kriz kilidi</span></div>
      </div>`;
  }

  async function selectDistrict(dist, scroll = false) {
    app.selectedDistrict = dist;
    $('#provinceSelect').value = String(dist.province_id);
    populateDistrictSelect(dist.province_id, dist.id);
    $('#districtSearchDropdown').classList.add('is-hidden');
    await selectRegion(dist.region_id, scroll);
    if (app.leaflet && app.mapMode !== 'svg') {
      app.leaflet.setView([dist.lat, dist.lon], Math.max(app.leaflet.getZoom(), 8), { animate: true });
    }
  }

  function populateProvinceSelect() {
    const sel = $('#provinceSelect');
    if (!sel || !app.provinces.length) return;
    const cur = sel.value;
    sel.innerHTML = '<option value="">Tüm İller (81)</option>' +
      app.provinces.map((p) => `<option value="${p.id}">${String(p.id).padStart(2, '0')} · ${esc(p.name)} (${p.district_count})</option>`).join('');
    if (cur) sel.value = cur;
  }

  function populateDistrictSelect(provinceId, selectId = '') {
    const sel = $('#districtSelect');
    if (!sel) return;
    if (!provinceId) {
      sel.innerHTML = '<option value="">Önce il seçin veya arayın</option>';
      return;
    }
    const list = app.allDistricts.filter((d) => String(d.province_id) === String(provinceId));
    sel.innerHTML = `<option value="">İlçe seçin (${list.length} ilçe)</option>` +
      list.map((d) => `<option value="${d.id}">${esc(d.name)} · ${esc(d.region_short)}</option>`).join('');
    if (selectId) sel.value = selectId;
  }

  async function selectRegion(id, scroll = false) {
    app.selectedRegion = id;
    await refreshRegionDetail(id);
    renderChips();
    renderMap();
    renderDetail();
    renderWaterChart();
    if (scroll && window.innerWidth < 960) $('#regionDetail').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  /* ---------------- Simulator + Price Shock Comparison ---------------- */
  const simRegion = $('#simRegion');
  const simProduct = $('#simProduct');
  const simPrevProduct = $('#simPrevProduct');
  const simArea = $('#simArea');

  function fillRegionSelect() {
    const opts = app.regions.map((r) => `<option value="${r.id}">${esc(r.name)}</option>`).join('');
    for (const sel of [simRegion, $('#regRegion')]) {
      if (!sel) continue;
      const cur = sel.value || 'orta_akdeniz';
      sel.innerHTML = opts;
      if ([...sel.options].some((o) => o.value === cur)) sel.value = cur;
    }
  }

  function fillPrevProductSelect() {
    const cur = simPrevProduct.value;
    const opts = ['<option value="">Seçilmedi (İsteğe bağlı)</option>']
      .concat(app.products.map((p) => `<option value="${p.id}">${p.icon} ${esc(p.name)} (${esc(p.family_label)})</option>`));
    simPrevProduct.innerHTML = opts.join('');
    if (cur) simPrevProduct.value = cur;
  }

  async function fillProductSelect(keep) {
    const regId = simRegion.value || 'orta_akdeniz';
    const detail = app.regionProducts[regId] || await refreshRegionDetail(regId);
    const allowed = detail.products || [];
    const allowedIds = new Set(allowed.map((x) => x.product_id));
    const allowedHtml = allowed.map((x) => {
      const tag = x.status === 'locked' ? '🔒 ' : x.price_shock_pct > 0 ? '⚠️ ' : '';
      return `<option value="${x.product_id}">${x.icon} ${esc(x.name)} — ${tag}${pct(x.fill)}</option>`;
    }).join('');
    const others = app.products
      .filter((p) => !allowedIds.has(p.id))
      .map((p) => `<option value="${p.id}">${p.icon} ${esc(p.name)}</option>`)
      .join('');
    simProduct.innerHTML = `<optgroup label="Bu havzada tanımlı ürünler">${allowedHtml}</optgroup><optgroup label="Tanımsız (izin yok)">${others}</optgroup>`;
    if (keep && [...simProduct.options].some((o) => o.value === keep)) simProduct.value = keep;
  }

  function renderPreview() {
    const prod = app.products.find((p) => p.id === simProduct.value);
    if (!prod) return;
    const area = Math.max(0, +simArea.value || 0);
    const detail = app.regionProducts[simRegion.value];
    const rule = detail && detail.products.find((x) => x.product_id === prod.id);
    $('#simPreview').innerHTML = `
      <div class="sp-item"><span>Su ihtiyacı</span><b>${km3(area * prod.water_need_per_decare_m3)}</b></div>
      <div class="sp-item"><span>m³ / dönüm</span><b>${fmt(prod.water_need_per_decare_m3)}</b></div>
      <div class="sp-item"><span>Kalan kota</span><b>${rule ? `${fmt(rule.remaining_decare)} dönüm` : '—'}</b></div>`;
    $$('#quickArea button').forEach((b) => b.classList.toggle('active', +b.dataset.v === area));
  }

  function invalidateSim() {
    app.lastSim = null;
    $('#savePlanBtn').disabled = true;
  }

  function cobwebSvg(ps) {
    const pts = ps.cobweb_curve || [];
    if (!pts.length) return '';
    // Map fill 50..110 -> x 18..362, price_idx 45..105 -> y 62..14
    const mx = (f) => 18 + ((Math.min(110, Math.max(50, f)) - 50) / 60) * 344;
    const my = (p) => 62 - ((Math.min(105, Math.max(45, p)) - 45) / 60) * 48;
    const poly = pts.map((pt) => `${mx(pt.fill).toFixed(1)},${my(pt.price_idx).toFixed(1)}`).join(' ');
    const cx = mx(ps.current_fill_pct).toFixed(1);
    const cy = my(ps.current_price_idx).toFixed(1);
    const x70 = mx(70).toFixed(1);
    return `<div class="cobweb-mini">
      <svg viewBox="0 0 380 82" aria-label="Arz doluluğu - fiyat şoku eğrisi">
        <rect x="${x70}" y="10" width="${(366 - x70).toFixed(1)}" height="54" fill="#d64545" opacity=".07"/>
        <line x1="${x70}" y1="10" x2="${x70}" y2="64" stroke="#e0a526" stroke-width="1.4" stroke-dasharray="3 3"/>
        <polyline points="${poly}" fill="none" stroke="#14432a" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="${cx}" cy="${cy}" r="5.5" fill="#d64545" stroke="#fff" stroke-width="2"/>
        <text x="16" y="76" font-size="9.5" fill="#66736a">%50 Dengeli</text>
        <text x="${x70}" y="76" font-size="9.5" fill="#9a6a06" font-weight="700" text-anchor="middle">%70 Eşik</text>
        <text x="364" y="76" font-size="9.5" fill="#d64545" font-weight="700" text-anchor="end">Fiyat Endeksi: ${ps.current_price_idx}</text>
      </svg>
    </div>`;
  }

  function renderPriceShockCard(res) {
    const ps = res.price_shock;
    if (!ps || !ps.active) {
      const e = res.economics;
      return `<div class="econ-strip">
        <div><span>Tahmini hasat fiyatı</span><b>${nf1.format(e.expected_price_tl)} ₺/kg (İstikrarlı)</b></div>
        <div><span>Havza desteği</span><b>+${tl(e.subsidy_total_tl)} (${fmt(e.subsidy_per_decare_tl)} ₺/dönüm)</b></div>
        <div><span>Tahmini net kazanç</span><b>${tl(e.net_expected_tl)}</b></div>
      </div>`;
    }

    const sel = ps.selected;
    const alt = ps.alternative;
    const altE = alt ? alt.economics : null;
    const adv = ps.net_advantage_tl;

    const rightCol = alt ? `
      <div class="sc-col sc-good">
        <span class="sc-tag">✅ Alternatif · İstikrarlı Fiyat + Havza Desteği</span>
        <div class="sc-prod">${alt.icon} ${esc(alt.name)}</div>
        <div class="sc-big">İstikrarlı + Destek</div>
        <ul class="sc-rows">
          <li><span>Hasat fiyatı</span><b>${nf1.format(altE.expected_price_tl)} ₺/kg (%0 şok)</b></li>
          <li><span>Havza + Geçiş desteği</span><b>+${fmt(altE.subsidy_per_decare_tl)} ₺/dönüm</b></li>
          <li><span>Tahmini net kazanç</span><b>${tl(altE.net_expected_tl)}</b></li>
          <li><span>Su tüketimi</span><b>${ps.water_saving_m3 > 0 ? `💧 ${km3(ps.water_saving_m3)} tasarruf` : `${fmt(alt.water_need_per_decare_m3)} m³/dönüm`}</b></li>
        </ul>
      </div>` : `
      <div class="sc-col sc-good">
        <span class="sc-tag">💡 Öneri</span>
        <div class="sc-prod">Daha düşük alan veya farklı havza</div>
        <p class="small muted">Bu havzada şu an aynı altyapıda açık alternatif bulunamadı; ekim alanını azaltabilir veya anavatan havzasını değerlendirebilirsiniz.</p>
      </div>`;

    const foot = alt ? `
      <div class="shock-foot">
        <div class="shock-adv">
          ${adv > 0
            ? `Alternatif ürüne geçerseniz tahmini <b>+${tl(adv)} daha yüksek net kazanç</b>`
            : `Alternatif ürüne geçerek <b>${tl(sel.shock_loss_tl)} fiyat şoku riskinden</b> korunursunuz`}
          ${ps.water_saving_m3 > 0 ? ` · <b>💧 ${km3(ps.water_saving_m3)} su tasarrufu</b>` : ''}
        </div>
        <button type="button" class="btn btn-sm btn-primary" data-alt-product="${alt.product_id}">
          ${alt.icon} ${esc(alt.name)} Ürününe Geç →
        </button>
      </div>` : '';

    return `<div class="shock-card">
      <div class="shock-banner">
        <span class="sb-ic">📉</span>
        <div>
          <strong>Kârlılık ve "Fiyat Şoku" Karşılaştırması</strong>
          <p>${esc(ps.headline)}</p>
        </div>
      </div>
      <div class="shock-compare">
        <div class="sc-col sc-bad">
          <span class="sc-tag">⚠️ Yığılma Olan Ürün · Fiyat Şoku</span>
          <div class="sc-prod">${sel.product_icon} ${esc(sel.product_name)}</div>
          <div class="sc-big">-%${Math.round(sel.price_shock_pct)} fiyat düşüşü</div>
          <ul class="sc-rows">
            <li><span>Fiyat (Dengeli → Şok)</span><b>${nf1.format(sel.base_price_tl)} → ${nf1.format(sel.expected_price_tl)} ₺/kg</b></li>
            <li><span>Fiyat şoku gelir kaybı</span><b style="color:var(--red)">-${tl(sel.shock_loss_tl)}</b></li>
            <li><span>Tahmini net kazanç</span><b>${tl(sel.net_expected_tl)}</b></li>
            <li><span>Destek durumu</span><b>${fmt(sel.subsidy_per_decare_tl)} ₺/dönüm</b></li>
          </ul>
        </div>
        ${rightCol}
      </div>
      ${cobwebSvg(ps)}
      <details class="calc-details">
        <summary>ℹ️ Hesaplama detayını gör (${fmt(res.area_decare)} dönüm · 1 dönüm = 1.000 m²)</summary>
        <div class="cd-body">
          <span><b>Toplam hasat:</b> ${fmt(res.area_decare)} dönüm × ${fmt(sel.yield_kg_per_decare)} kg/dönüm = <b>${fmt(res.area_decare * sel.yield_kg_per_decare)} kg</b></span>
          <span><b>Fiyat şoku kaybı:</b> ${fmt(res.area_decare * sel.yield_kg_per_decare)} kg × (${nf1.format(sel.base_price_tl)} − ${nf1.format(sel.expected_price_tl)}) ₺/kg = <b>-${tl(sel.shock_loss_tl)}</b></span>
          <span><b>Net kazanç:</b> Şok satışı (${tl(sel.gross_expected_tl)}) − Maliyet (${tl(sel.cost_total_tl)}) + Destek (${tl(sel.subsidy_total_tl)}) = <b>${tl(sel.net_expected_tl)}</b></span>
          <span><b>Destek birimi:</b> Tüm destekler <b>1 dönüm (1.000 m²)</b> başınadır. Yığılma bandında destek caydırıcı olarak azaltılır.</span>
        </div>
      </details>
      ${foot}
    </div>`;
  }

  function renderSimResult(res) {
    const head = {
      approved: { cls: 'res-approved', icon: '✅', t: 'Ekim planı uygun', d: 'Kota, su bütçesi ve piyasa dengesi uygun. Planı doğrudan kaydedebilirsiniz.' },
      warning: {
        cls: 'res-warning', icon: '⚠️', t: 'Yığılma uyarısı · Fiyat şoku riski',
        d: app.role === 'farmer'
          ? 'Çiftçi modunda uyarılı planlar İl Planlamacısı onay kuyruğuna gönderilir. Önce alternatif ürünün kâr farkını inceleyin.'
          : 'Plan kaydedilebilir ancak yığılma / fiyat düşüşü riski bulunuyor.',
      },
      rejected: { cls: 'res-rejected', icon: '⛔', t: 'Ekim izni verilemiyor', d: 'Bir veya daha fazla kural ihlal ediliyor. Aşağıdaki ikame ürünleri veya anavatan havzasını seçin.' },
    }[res.level];

    const checks = res.checks.map((c) => `
      <li class="check ${c.s}">
        <span class="ck">${c.s === 'pass' ? '✓' : c.s === 'warn' ? '!' : '✕'}</span>
        <div><b>${esc(c.t)}</b><span>${esc(c.d)}</span></div>
      </li>`).join('');

    let metrics = '';
    if (res.rule) {
      const before = res.rule.fill_before;
      const after = res.rule.fill_after;
      metrics += `<div class="res-metric">
        <div class="rm-top"><span>Kota doluluğu</span><span>${pct(before)} → ${pct(after)}</span></div>
        <div class="rm-val">${fmt(res.rule.current_planned_decare + res.area_decare)} <small class="muted" style="font-size:.8rem">/ ${fmt(res.rule.max_quota_decare)} dönüm</small></div>
        <div class="bar ${fillColor(after)}"><i style="width:${Math.min(100, before * 100)}%"></i><span class="ghost" style="left:${Math.min(100, before * 100)}%;width:${Math.max(0, Math.min(100, after * 100) - before * 100)}%"></span></div>
      </div>`;
    }
    metrics += `<div class="res-metric">
      <div class="rm-top"><span>Havza su bütçesi</span><span>${pct(res.water_before_pct)} → ${pct(res.water_after_pct)}</span></div>
      <div class="rm-val">${km3(res.water_need_m3)}</div>
      <div class="bar ${res.water_after_pct >= WATER_CRIT ? 'red' : res.water_after_pct >= 0.7 ? 'yellow' : 'water'}">
        <i style="width:${Math.min(100, res.water_before_pct * 100)}%"></i>
        <span class="ghost" style="left:${Math.min(100, res.water_before_pct * 100)}%;width:${Math.max(0, Math.min(100, res.water_after_pct * 100) - res.water_before_pct * 100)}%"></span>${thresholdMark}
      </div>
    </div>`;

    let altsHtml = '';
    if (res.alternatives && res.alternatives.length) {
      altsHtml = `<h4 class="list-head"><span>Diğer alternatif öneriler · ${esc(res.region_short)}</span></h4>
      <div class="alt-list">${res.alternatives.map((a) => `
        <button type="button" class="alt" data-alt-product="${a.product_id}">
          <span class="rule-icon">${a.icon}</span>
          <span>
            <b>${esc(a.name)} ${a.profit_advantage_tl > 0 ? `<span class="badge badge-green" style="margin-left:4px">+${tl(a.profit_advantage_tl)}</span>` : ''}</b>
            <small>${esc(a.infra_label)} · ${fmt(a.water_need_per_decare_m3)} m³/dönüm · kalan ${fmt(a.remaining_decare)} dönüm ${a.same_infra ? '· aynı altyapı' : ''}</small>
          </span>
          <span class="alt-save">${a.water_saving_m3 > 0 ? `💧 ${km3(a.water_saving_m3)} tasarruf` : 'Dengeli arz'}</span>
        </button>`).join('')}</div>`;
    }

    let hubsHtml = '';
    if (res.hubs && res.hubs.length) {
      hubsHtml = `<div class="alert alert-green" style="margin-top:14px">🧭 <span><b>Anavatan havzası önerisi:</b> ${res.hubs.map((h) => `<a href="#simulator" data-hub-region="${h.region_id}" style="text-decoration:underline;font-weight:700">${esc(h.short_name)}</a> (kalan ${fmt(h.remaining_decare)} dönüm)`).join(', ')}</span></div>`;
    }

    $('#simResult').innerHTML = `
      <div class="res-head ${head.cls}">
        <span class="rh-icon">${head.icon}</span>
        <div><h3>${head.t}</h3><p>${res.product_icon} ${esc(res.product_name)} · ${fmt(res.area_decare)} dönüm · ${esc(res.region_short)}</p></div>
      </div>
      <div class="cal-strip">
        <span>🌱 Ekim: <b>${esc(res.calendar.plant_months)}</b></span>
        <span>🧺 Hasat: <b>${esc(res.calendar.harvest_months)}</b></span>
        <span>🧬 Familya: <b>${esc(res.calendar.family_label)}</b></span>
      </div>
      ${renderPriceShockCard(res)}
      <ul class="checks">${checks}</ul>
      <div class="res-metrics">${metrics}</div>
      ${altsHtml}${hubsHtml}
      <p class="small muted" style="margin-top:14px">${head.d}</p>`;
  }

  async function runSimulation(scrollToResult = true) {
    const area = Math.round(+simArea.value);
    if (!area || area < 1) { toast('Lütfen geçerli bir ekim alanı girin.', '⚠️'); simArea.focus(); return; }
    try {
      const res = await api('/plans/simulate', {
        method: 'POST',
        body: JSON.stringify({
          region_id: simRegion.value,
          product_id: simProduct.value,
          area_decare: area,
          prev_product_id: simPrevProduct.value || null,
          temp_delta: app.tempDelta,
          rain_delta: app.rainDelta,
        }),
      });
      app.lastSim = res;
      renderSimResult(res);
      updateSaveButtonState();
      if (scrollToResult && window.innerWidth < 960) $('#simResult').scrollIntoView({ behavior: 'smooth', block: 'start' });
    } catch (err) {
      toast(err.message, '⛔');
    }
  }

  async function savePlan() {
    if (!app.lastSim || app.lastSim.level === 'rejected') return;
    if (!app.user) {
      openAuthModal('Ekim planı kaydetmek için Çiftçi, Planlamacı veya Yönetici hesabıyla giriş yapın.', 'login');
      return;
    }
    if (isUnverifiedFarmer()) {
      toast('ÇKS / TÜRKVET kaydınız henüz onaylanmadı. Onay sonrası plan kaydedebilirsiniz.', '⏳');
      return;
    }
    const s = app.lastSim;
    try {
      const created = await api('/plans', {
        method: 'POST',
        body: JSON.stringify({
          region_id: s.region_id,
          product_id: s.product_id,
          area_decare: s.area_decare,
          season_year: +$('#simSeason').value,
          farmer_name: ($('#simUser').value || 'Çiftçi').trim(),
          role: app.role,
          prev_product_id: simPrevProduct.value || null,
          swapped_from_product_id: app.swappedFrom,
          temp_delta: app.tempDelta,
          rain_delta: app.rainDelta,
        }),
      });
      app.swappedFrom = null;
      app.selectedRegion = s.region_id;
      if (created.needs_review) {
        toast(`${s.product_icon} ${s.product_name} planı İl Planlamacısı onay kuyruğuna gönderildi. Planlamacı rolüne geçip onaylayabilirsiniz.`, '📋');
      } else {
        toast(`${s.product_icon} ${s.product_name} planı kaydedildi: ${fmt(s.area_decare)} dönüm kotadan düşüldü.${created.saved_water_m3 ? ` 💧 ${km3(created.saved_water_m3)} su tasarrufu!` : ''}`);
      }
      invalidateSim();
      await refreshAll(true);
      await runSimulation(false);
      $('#savePlanBtn').disabled = true;
    } catch (err) {
      toast(err.message, '⛔');
    }
  }

  async function deletePlan(id) {
    if (!app.user) {
      openAuthModal('Plan silmek için giriş yapın.');
      return;
    }
    try {
      await api(`/plans/${id}`, { method: 'DELETE' });
      toast('Plan silindi; varsa kota ve su bütçesi iade edildi.', '↩️');
      invalidateSim();
      await refreshAll(true);
    } catch (err) {
      toast(err.message, '⛔');
    }
  }

  /* ---------------- Planner Approval Queue ---------------- */
  function renderPlannerQueue() {
    const pending = app.plans.filter((p) => p.approval_status === 'pending');
    $('#pendingCount').textContent = pending.length;
    if (!pending.length) {
      $('#plannerQueue').innerHTML = `<div class="plans-empty">Onay bekleyen başvuru yok. Çiftçi modunda yığılma uyarısı olan bir ürünü gönderdiğinizde buraya düşer.</div>`;
      return;
    }
    const canDecide = app.role === 'planner' || app.role === 'admin';
    $('#plannerQueue').innerHTML = `<div class="pq-list">${pending.map((pl) => `
      <div class="pq-item">
        <div>
          <b>${pl.product_icon} ${esc(pl.product_name)} · ${fmt(pl.area_decare)} dönüm · ${esc(pl.region_short)}</b>
          <div class="pq-meta">
            <span>👤 ${esc(pl.farmer_name)}</span>
            <span>💧 ${km3(pl.calculated_water_m3)}</span>
            ${pl.price_shock_pct > 0 ? `<span style="color:var(--red);font-weight:700">📉 Fiyat şoku -%${Math.round(pl.price_shock_pct)}</span>` : ''}
            <span>₺ ${tl(pl.estimated_net_profit_tl)} tahmini net</span>
          </div>
          ${pl.reviewer_note ? `<div class="small muted" style="margin-top:4px">↳ ${esc(pl.reviewer_note)}</div>` : ''}
        </div>
        <div class="pq-actions">
          ${canDecide ? `
            <button type="button" class="btn btn-sm btn-primary" data-decide="approve" data-plan-id="${pl.id}">✓ Onayla</button>
            <button type="button" class="btn btn-sm btn-danger" data-decide="reject" data-plan-id="${pl.id}">✕ Reddet</button>
          ` : `
            <button type="button" class="btn btn-sm btn-outline" data-open-auth="Bekleyen başvuruları onaylamak için Planlamacı (planlamaci / plan123) veya Yönetici hesabıyla giriş yapın.">🔐 Planlamacı Girişi →</button>
          `}
        </div>
      </div>`).join('')}</div>`;
  }

  async function decidePlan(planId, decision) {
    try {
      await api(`/planner/plans/${planId}/decision`, {
        method: 'PATCH',
        body: JSON.stringify({ decision }),
      });
      toast(decision === 'approve' ? 'Başvuru onaylandı; kota ve su bütçesinden düşüldü.' : 'Başvuru reddedildi; kota korundu.', decision === 'approve' ? '✅' : '⛔');
      await refreshAll(true);
    } catch (err) {
      toast(err.message, '⛔');
    }
  }

  /* ---------------- 🪪 Onay Bekleyen Çiftçiler (ÇKS / TÜRKVET) ---------------- */
  function renderFarmerVerifyList() {
    const canReview = app.role === 'planner' || app.role === 'admin';
    const pendingCount = canReview
      ? app.farmers.filter((f) => f.verification_status === 'pending').length
      : ((app.dashboard && app.dashboard.pending_farmers) || 0);
    $('#pendingFarmerCount').textContent = pendingCount;

    if (!canReview) {
      $('#farmerVerifyList').innerHTML = `
        <div class="plans-empty">
          ${pendingCount > 0 ? `<b>${pendingCount} çiftçi başvurusu</b> ÇKS / TÜRKVET onayı bekliyor. ` : 'Çiftçi doğrulama listesi yalnızca yetkililere açıktır. '}
          <div style="margin-top:10px;display:flex;gap:8px;justify-content:center;flex-wrap:wrap">
            <button type="button" class="btn btn-sm btn-outline" data-open-auth="Onay bekleyen çiftçileri incelemek için Planlamacı veya Yönetici hesabıyla giriş yapın." data-auth-mode="login">🔐 Planlamacı / Yönetici Girişi</button>
            <button type="button" class="btn btn-sm btn-primary" data-open-auth="Yeni çiftçi kaydı oluşturun" data-auth-mode="register">📝 Yeni Çiftçi Kaydı Oluştur</button>
          </div>
        </div>`;
      return;
    }

    if (!app.farmers.length) {
      $('#farmerVerifyList').innerHTML = `<div class="plans-empty">Henüz kayıtlı çiftçi bulunmuyor.</div>`;
      return;
    }

    const vBadge = {
      pending: ['Onay Bekliyor', 'badge-yellow'],
      verified: ['Onaylandı (ÇKS)', 'badge-green'],
      rejected: ['Reddedildi', 'badge-red'],
    };

    $('#farmerVerifyList').innerHTML = `<div class="pq-list">${app.farmers.map((f) => {
      const [lbl, cls] = vBadge[f.verification_status] || [f.verification_status, 'badge-water'];
      const docBtn = f.cks_document_name
        ? `<button type="button" class="btn btn-sm btn-outline" data-view-doc="${f.id}" title="Yüklenen ÇKS belgesini incele">📎 ${esc(f.cks_document_name)}</button>`
        : `<span class="small muted">Belge yüklenmedi</span>`;
      return `<div class="pq-item">
        <div>
          <b>👨‍🌾 ${esc(f.full_name)} <span class="badge ${cls}" style="margin-left:6px">${lbl}</span></b>
          <div class="pq-meta">
            <span>📧 ${esc(f.email)}</span>
            <span>📍 ${esc(f.region_short || f.region_id || '—')}</span>
            <span>🪪 <b>${esc(f.cks_number || '—')}</b></span>
          </div>
          <div style="margin-top:6px">${docBtn}</div>
        </div>
        <div class="pq-actions">
          ${f.verification_status !== 'verified' ? `<button type="button" class="btn btn-sm btn-primary" data-verify-farmer="approve" data-farmer-id="${f.id}">✓ Onayla</button>` : ''}
          ${f.verification_status !== 'rejected' ? `<button type="button" class="btn btn-sm btn-danger" data-verify-farmer="reject" data-farmer-id="${f.id}">✕ Reddet</button>` : ''}
        </div>
      </div>`;
    }).join('')}</div>`;
  }

  async function verifyFarmer(userId, decision) {
    try {
      const res = await api(`/farmers/${userId}/verify`, {
        method: 'PATCH',
        body: JSON.stringify({ decision }),
      });
      toast(
        decision === 'approve'
          ? `✅ ${res.full_name} onaylandı — artık ekim planı oluşturabilir.`
          : `⛔ ${res.full_name} ÇKS doğrulaması reddedildi.`,
        decision === 'approve' ? '✅' : '⛔'
      );
      await refreshAll(true);
    } catch (err) {
      toast(err.message, '⛔');
    }
  }

  async function viewFarmerDocument(userId) {
    try {
      const doc = await api(`/farmers/${userId}/document`);
      if (doc.document_data) {
        const w = window.open('', '_blank');
        if (w) {
          if (doc.document_data.startsWith('data:image/')) {
            w.document.write(`<title>${esc(doc.document_name || 'ÇKS Belgesi')}</title><body style="margin:0;display:grid;place-items:center;background:#111"><img src="${doc.document_data}" style="max-width:100%;max-height:100vh"/></body>`);
          } else {
            w.document.write(`<title>${esc(doc.document_name || 'ÇKS Belgesi')}</title><iframe src="${doc.document_data}" style="width:100%;height:100vh;border:0"></iframe>`);
          }
          w.document.close();
          return;
        }
      }
      toast(`Belge kaydı: ${doc.document_name || 'Belge'} · ÇKS No: ${doc.cks_number || '—'} (demo örnek dosya)`, '📎');
    } catch (err) {
      toast(err.message, '⛔');
    }
  }

  /* ---------------- 📊 Excel (CSV) Rapor İndirme ---------------- */
  function renderExportControls() {
    const canExport = app.role === 'planner' || app.role === 'admin';
    const box = $('#exportActions');
    if (!box) return;
    box.classList.toggle('is-hidden', !canExport);
  }

  async function downloadCsv(kind) {
    if (app.role !== 'planner' && app.role !== 'admin') {
      openAuthModal('Excel (CSV) rapor indirmek için Planlamacı veya Yönetici hesabıyla giriş yapın.', 'login');
      return;
    }
    const url = kind === 'quotas'
      ? `${API_BASE}/reports/quotas.csv${climateQuery()}`
      : `${API_BASE}/reports/plans.csv`;
    const filename = kind === 'quotas' ? 'havzaplan_kota_ozeti.csv' : 'havzaplan_ekim_planlari.csv';
    try {
      const res = await fetch(url, { headers: { Authorization: `Bearer ${app.token}` } });
      if (!res.ok) throw new Error('Rapor indirilemedi (yetki gerekli).');
      const blob = await res.blob();
      const objUrl = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = objUrl;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(objUrl), 1000);
      toast(`Excel uyumlu CSV indirildi: ${filename}`, '📊');
    } catch (err) {
      toast(err.message, '⛔');
    }
  }

  /* ---------------- 📄 Resmî Ekim İzin & Kota Belgesi (PDF + QR) ---------------- */
  function makeQrSvg(text) {
    if (typeof window.qrcode === 'function') {
      try {
        const qr = window.qrcode(0, 'M');
        qr.addData(text);
        qr.make();
        return qr.createSvgTag({ cellSize: 4, margin: 2, scalable: true });
      } catch (_) {}
    }
    // Çevrimdışı yedek QR görseli
    return `<svg viewBox="0 0 60 60" aria-label="Doğrulama QR"><rect width="60" height="60" fill="#fff"/><rect x="4" y="4" width="16" height="16" fill="#14432a"/><rect x="8" y="8" width="8" height="8" fill="#fff"/><rect x="10" y="10" width="4" height="4" fill="#14432a"/><rect x="40" y="4" width="16" height="16" fill="#14432a"/><rect x="44" y="8" width="8" height="8" fill="#fff"/><rect x="46" y="10" width="4" height="4" fill="#14432a"/><rect x="4" y="40" width="16" height="16" fill="#14432a"/><rect x="8" y="44" width="8" height="8" fill="#fff"/><rect x="10" y="46" width="4" height="4" fill="#14432a"/><rect x="26" y="26" width="8" height="8" fill="#14432a"/><rect x="38" y="38" width="10" height="10" fill="#14432a"/></svg>`;
  }

  async function openCertificate(planId) {
    try {
      const c = await api(`/plans/${planId}/certificate`);
      const qrSvg = makeQrSvg(c.verify_url);
      const dateStr = new Date(c.created_at.replace(' ', 'T')).toLocaleDateString('tr-TR', { year: 'numeric', month: 'long', day: 'numeric' });
      $('#certSheet').innerHTML = `
        <div class="cert-header">
          <div class="cert-emblem">
            <div class="cert-seal">🌾</div>
            <div>
              <span class="eyebrow">Bölgesel Tarımsal Üretim Planlama Sistemi</span>
              <h2 id="certTitle">EKİM İZİN VE SU TAHSİS BELGESİ</h2>
              <p>Havza Bazlı Kota ve Sürdürülebilir Üretim Onayı</p>
            </div>
          </div>
          <div class="cert-doc-no">
            <span>Belge Doğrulama No</span>
            <b>${esc(c.doc_code)}</b>
          </div>
        </div>

        <div class="cert-grid">
          <div class="cert-cell"><span>Üretici / Çiftçi Adı</span><b>${esc(c.farmer_name)}</b></div>
          <div class="cert-cell"><span>ÇKS / TÜRKVET Kayıt No</span><b>${esc(c.cks_number)}</b></div>
          <div class="cert-cell"><span>Tarımsal Havza</span><b>${esc(c.region_name)}</b></div>
          <div class="cert-cell"><span>Onaylı Ürün &amp; Sezon</span><b>${c.product_icon} ${esc(c.product_name)} · ${c.season_year} Sezonu</b></div>
          <div class="cert-cell highlight"><span>Onaylı Ekim Alanı</span><b>${fmt(c.area_decare)} dönüm (${fmt(c.area_decare * 1000)} m²)</b></div>
          <div class="cert-cell highlight"><span>Tahsis Edilen Su Bütçesi</span><b>💧 ${km3(c.allocated_water_m3)}</b></div>
          <div class="cert-cell highlight"><span>Hak Edilen Havza Desteği</span><b>+${tl(c.total_subsidy_tl)} (${fmt(c.subsidy_per_decare_tl)} ₺/dönüm)</b></div>
          <div class="cert-cell"><span>Ekim &amp; Hasat Takvimi</span><b>${esc(c.plant_months)} → ${esc(c.harvest_months)}</b></div>
        </div>

        <div class="cert-footer">
          <div>
            <div class="cert-stamp">✅ ${esc(c.approval_label)}</div>
            <p class="small muted">Düzenleme tarihi: <b>${dateStr}</b> · Bu belge HavzaPlan Kural Motoru tarafından kota, su bütçesi ve piyasa dengesi kontrollerinden geçerek elektronik olarak onaylanmıştır.</p>
            <p class="small muted" style="margin-top:4px;word-break:break-all">Doğrulama: <code>${esc(c.verify_url)}</code></p>
          </div>
          <div class="cert-qr" title="Belgeyi QR ile doğrula">${qrSvg}</div>
        </div>`;
      $('#certModal').classList.remove('is-hidden');
      document.body.style.overflow = 'hidden';
    } catch (err) {
      toast(err.message, '⛔');
    }
  }

  function closeCertModal() {
    $('#certModal').classList.add('is-hidden');
    document.body.style.overflow = '';
  }

  /* ---------------- Plans Table ---------------- */
  const STATUS_MAP = {
    approved: ['Onaylandı', 'badge-green'],
    warning_approved: ['Uyarılı onay', 'badge-yellow'],
    pending: ['Onay bekliyor', 'badge-water'],
    rejected: ['Reddedildi', 'badge-red'],
  };

  function renderPlans() {
    $('#planCount').textContent = app.plans.length;
    if (!app.plans.length) {
      $('#plansTable').innerHTML = `<div class="plans-empty">Henüz kayıtlı plan yok. Simülasyon yapıp <b>Planı Kaydet</b> ile ilk ekim planınızı oluşturun.</div>`;
      return;
    }
    const rows = app.plans.map((pl) => {
      const [label, cls] = STATUS_MAP[pl.approval_status] || [pl.approval_status, 'badge-green'];
      const canCert = pl.approval_status === 'approved' || pl.approval_status === 'warning_approved';
      return `<tr>
        <td class="td-product" data-label="Ürün"><span><b>${pl.product_icon} ${esc(pl.product_name)}</b></span></td>
        <td data-label="Havza">${esc(pl.region_short)}</td>
        <td data-label="Alan">${fmt(pl.area_decare)} dönüm</td>
        <td data-label="Su">${km3(pl.calculated_water_m3)}</td>
        <td data-label="Tahmini Net">${tl(pl.estimated_net_profit_tl)}</td>
        <td data-label="Durum"><span class="badge ${cls}">${label}</span></td>
        <td data-label="Sezon / Kişi">${pl.season_year} · ${esc(pl.farmer_name)}</td>
        <td class="td-action"><span class="plan-row-actions">${canCert ? `<button type="button" class="btn-cert" data-cert="${pl.id}" title="Resmî Ekim İzin Belgesi al">📄 Belge Al</button>` : ''}<button type="button" class="del" data-del="${pl.id}" aria-label="Planı sil" title="Planı sil">✕</button></span></td>
      </tr>`;
    }).join('');
    $('#plansTable').innerHTML = `<table class="table"><thead><tr><th>Ürün</th><th>Havza</th><th>Alan</th><th>Su</th><th>Tahmini Net</th><th>Durum</th><th>Sezon / Kişi</th><th></th></tr></thead><tbody>${rows}</tbody></table>`;
  }

  /* ---------------- Crisis, Dashboard & Admin Editor ---------------- */
  function renderCrisis() {
    const isAdmin = app.role === 'admin';
    const hint = $('#crisisRoleHint');
    if (hint) {
      hint.innerHTML = isAdmin
        ? '⚙️ Yönetici yetkisi aktif: arz fazlası durumunda ikincil havzaları kilitleyebilirsiniz.'
        : '🔒 Salt okunur — kriz modunu yalnızca <b>Bakanlık Yöneticisi</b> değiştirebilir.';
    }
    const lockBar = isAdmin ? '' : `
      <div class="crisis-lock-bar">
        <span>🔒 Kriz anahtarlarını açıp kapatmak için Yönetici girişi gerekir.</span>
        <button type="button" class="btn btn-sm btn-wheat" data-open-auth="Ürün bazlı kriz modunu yönetmek için Yönetici (admin / admin123) hesabıyla giriş yapın.">🔐 Yönetici Girişi</button>
      </div>`;

    $('#crisisList').innerHTML = lockBar + app.crisis.map((c) => `
      <div class="crisis-item ${c.active ? 'on' : ''}">
        <span class="ci-icon">${c.icon}</span>
        <div><b>${esc(c.name)}</b><small>Anavatan: <em>${c.primary_hubs.join(', ') || '—'}</em> · İkincil: ${c.secondary_regions.join(', ') || '—'}</small></div>
        <label class="switch ${isAdmin ? '' : 'locked'}" title="${isAdmin ? 'Kriz modu' : 'Yalnızca Yönetici değiştirebilir'}">
          <input type="checkbox" data-crisis="${c.product_id}" ${c.active ? 'checked' : ''} ${isAdmin ? '' : 'disabled'} aria-label="${esc(c.name)} kriz modu">
          <span class="track"></span>
        </label>
      </div>`).join('');
  }

  function renderDashboard() {
    const d = app.dashboard;
    if (!d) return;
    $('#dashKpis').innerHTML = `
      <div class="kpi kpi-water reveal in"><div class="kpi-icon">💧</div><b>${nf1.format(d.saved_water_m3 / 1e6)} M m³</b><span>Planlı üretimle kurtarılan su</span><code class="api-tag api-tag-dark" style="display:inline-block;margin-top:8px">GET /dashboard/water-savings</code></div>
      <div class="kpi kpi-wheat reveal in"><div class="kpi-icon">🌾</div><b>${fmt(d.total_planned_decare)}</b><span>Toplam planlanan alan (dönüm)</span></div>
      <div class="kpi kpi-red reveal in"><div class="kpi-icon">🔒</div><b>${d.locked_rules} <small style="font-size:.9rem;opacity:.7">/ ${d.total_rules}</small></b><span>Kilitli kural · ${d.active_crises} aktif kriz</span></div>
      <div class="kpi kpi-green reveal in"><div class="kpi-icon">📋</div><b>${d.pending_plans}</b><span>Planlamacı onayı bekleyen plan</span></div>`;
  }

  function renderAdminEditor() {
    const isAdmin = app.role === 'admin';
    $('#adminEditorHint').innerHTML = isAdmin
      ? 'Yönetici oturumu aktif: havza su bütçesini (M m³) doğrudan güncelleyebilirsiniz. Ürün kota tavanlarını ise üstteki Havza Panelinden düzenleyebilirsiniz.'
      : '🔒 Salt okunur önizleme — değişiklik yapmak için <b>Yönetici (admin)</b> hesabıyla giriş yapın.';

    $('#adminEditor').innerHTML = app.regions.map((r) => `
      <div class="ae-box">
        <div>
          <b>${esc(r.short_name)}</b>
          <div class="small muted-light">Kullanılan: ${mm3(r.used_water_m3)} (${pct(r.water_pct)})</div>
        </div>
        <div class="ae-row">
          <input type="number" min="10" max="500" step="5" value="${Math.round(r.annual_water_budget_m3 / 1e6)}" data-water-input="${r.id}" ${isAdmin ? '' : 'disabled'} aria-label="${esc(r.short_name)} su bütçesi (milyon m³)" />
          <span class="small muted-light">M m³</span>
          <button type="button" class="btn btn-sm btn-wheat" data-water-save="${r.id}" ${isAdmin ? '' : 'disabled'}>Güncelle</button>
        </div>
      </div>`).join('');
  }

  async function setCrisis(productId, active) {
    try {
      const res = await api(`/admin/rules/${productId}/crisis-mode`, {
        method: 'PATCH',
        body: JSON.stringify({ active }),
      });
      toast(active
        ? `<b>${esc(res.product_name)}</b> için kriz modu açıldı: ${res.affected_secondary} ikincil havzanın izni askıya alındı.`
        : `<b>${esc(res.product_name)}</b> için kriz modu kapatıldı.`, active ? '🚨' : '✅');
      invalidateSim();
      await refreshAll(true);
    } catch (err) {
      toast(err.message, '⛔');
    }
  }

  async function runScenario(name) {
    if (app.role !== 'admin') {
      openAuthModal('Senaryo testlerini ve veritabanı sıfırlamayı yalnızca Yönetici (admin / admin123) çalıştırabilir.');
      return;
    }
    try {
      const res = await api(`/scenarios/${name}`, { method: 'POST' });
      if (name === 'reset') {
        app.tempDelta = 0; app.rainDelta = 0;
        $('#tempDelta').value = 0; $('#rainDelta').value = 0;
        app.swappedFrom = null;
      }
      if (res.focus_region) app.selectedRegion = res.focus_region;
      await refreshAll(true);
      toast(res.message, name === 'reset' ? '↺' : name === 'banana' ? '🍌' : name === 'drought' ? '☀️' : '📈');

      if (res.focus_region && res.focus_product) {
        simRegion.value = res.focus_region;
        await fillProductSelect(res.focus_product);
        simArea.value = res.focus_area || 500;
        renderPreview();
        await runSimulation(false);
        $('#simulator').scrollIntoView({ behavior: 'smooth' });
      } else if (res.focus_region) {
        $('#panel').scrollIntoView({ behavior: 'smooth' });
      }
    } catch (err) {
      toast(err.message, '⛔');
    }
  }

  /* ---------------- Render All ---------------- */
  function renderAll(keepForm = true) {
    renderAuthNav();
    renderRoleBanner();
    renderHero();
    renderClimateSummary();
    renderChips();
    renderMap();
    renderDetail();
    renderWaterChart();
    renderPlannerQueue();
    renderFarmerVerifyList();
    renderExportControls();
    renderPlans();
    renderCrisis();
    renderDashboard();
    renderAdminEditor();
    if (!keepForm) {
      fillRegionSelect();
      fillPrevProductSelect();
      populateProvinceSelect();
    }
    fillProductSelect(simProduct.value || 'domates').then(renderPreview);
  }

  /* ---------------- Events ---------------- */
  function bindEvents() {
    document.addEventListener('click', async (e) => {
      const authOpen = e.target.closest('[data-open-auth]');
      if (authOpen) {
        openAuthModal(authOpen.dataset.openAuth, authOpen.dataset.authMode || 'login');
        return;
      }

      const authTab = e.target.closest('[data-auth-tab]');
      if (authTab) {
        setAuthTab(authTab.dataset.authTab);
        return;
      }

      const certBtn = e.target.closest('[data-cert]');
      if (certBtn) {
        await openCertificate(+certBtn.dataset.cert);
        return;
      }

      const csvBtn = e.target.closest('[data-export-csv]');
      if (csvBtn) {
        await downloadCsv(csvBtn.dataset.exportCsv);
        return;
      }

      const vfBtn = e.target.closest('[data-verify-farmer]');
      if (vfBtn) {
        await verifyFarmer(+vfBtn.dataset.farmerId, vfBtn.dataset.verifyFarmer);
        return;
      }

      const docBtn = e.target.closest('[data-view-doc]');
      if (docBtn) {
        await viewFarmerDocument(+docBtn.dataset.viewDoc);
        return;
      }

      if (e.target.closest('[data-logout]')) {
        logout();
        return;
      }

      const fillBtn = e.target.closest('[data-fill-cred]');
      if (fillBtn) {
        const [u, p] = fillBtn.dataset.fillCred.split(':');
        $('#loginUsername').value = u;
        $('#loginPassword').value = p;
        $('#loginError').classList.add('is-hidden');
        $('#loginSubmitBtn').focus();
        return;
      }

      const mapModeBtn = e.target.closest('[data-map-mode]');
      if (mapModeBtn) { setMapMode(mapModeBtn.dataset.mapMode); return; }

      const mapLayerBtn = e.target.closest('[data-map-layer]');
      if (mapLayerBtn) {
        app.mapLayer = mapLayerBtn.dataset.mapLayer;
        $$('[data-map-layer]').forEach((b) => b.classList.toggle('active', b === mapLayerBtn));
        if (app.mapMode === 'svg') setMapMode('street');
        else renderMap();
        return;
      }

      if (e.target.closest('[data-toggle-chart]')) {
        app.showAllChart = !app.showAllChart;
        renderWaterChart();
        return;
      }

      const sdItem = e.target.closest('[data-pick-district]');
      if (sdItem) {
        const dist = app.allDistricts.find((d) => d.id === sdItem.dataset.pickDistrict);
        if (dist) {
          $('#districtSearchInput').value = `${dist.province_name} / ${dist.name}`;
          await selectDistrict(dist, true);
        }
        return;
      }

      const chartBtn = e.target.closest('[data-chart-tab]');
      if (chartBtn) {
        app.chartTab = chartBtn.dataset.chartTab;
        $$('[data-chart-tab]').forEach((b) => b.classList.toggle('active', b === chartBtn));
        renderWaterChart();
        return;
      }

      const regEl = e.target.closest('[data-region]');
      if (regEl) { selectRegion(regEl.dataset.region, !!regEl.closest('#mapWrap, #waterChart')); return; }

      const simBtn = e.target.closest('[data-sim-region]');
      if (simBtn) {
        simRegion.value = simBtn.dataset.simRegion;
        await fillProductSelect(simBtn.dataset.simProduct);
        renderPreview(); invalidateSim(); app.swappedFrom = null;
        $('#simulator').scrollIntoView({ behavior: 'smooth' });
        setTimeout(() => runSimulation(false), 350);
        return;
      }

      const quickSim = e.target.closest('[data-quick-sim]');
      if (quickSim) {
        const [rg, pr, ar, prev, distId] = quickSim.dataset.quickSim.split(':');
        simRegion.value = rg;
        await fillProductSelect(pr);
        simPrevProduct.value = prev || '';
        simArea.value = ar;
        if (distId) {
          const dist = app.allDistricts.find((d) => d.id === distId);
          if (dist) { app.selectedDistrict = dist; app.selectedRegion = rg; }
        }
        renderPreview(); app.swappedFrom = null;
        await runSimulation(true);
        return;
      }

      const alt = e.target.closest('[data-alt-product]');
      if (alt && app.lastSim) {
        app.swappedFrom = app.swappedFrom || app.lastSim.product_id;
        await fillProductSelect(alt.dataset.altProduct);
        renderPreview();
        await runSimulation(false);
        toast(`Alternatif ürüne geçildi: ${app.lastSim.product_name} — istikrarlı fiyat + havza desteği!`, '🔁');
        return;
      }

      const hub = e.target.closest('[data-hub-region]');
      if (hub && app.lastSim) {
        e.preventDefault();
        const prod = app.lastSim.product_id;
        simRegion.value = hub.dataset.hubRegion;
        await fillProductSelect(prod);
        renderPreview();
        await runSimulation(false);
        return;
      }

      const decide = e.target.closest('[data-decide]');
      if (decide) { await decidePlan(+decide.dataset.planId, decide.dataset.decide); return; }

      const del = e.target.closest('[data-del]');
      if (del) { await deletePlan(+del.dataset.del); return; }

      const sc = e.target.closest('[data-scenario]');
      if (sc) { await runScenario(sc.dataset.scenario); return; }

      const wSave = e.target.closest('[data-water-save]');
      if (wSave) {
        const rid = wSave.dataset.waterSave;
        const val = +$(`[data-water-input="${rid}"]`).value;
        if (!val || val < 10) return;
        try {
          await api(`/admin/regions/${rid}/water`, {
            method: 'PATCH',
            body: JSON.stringify({ annual_water_budget_m3: val * 1e6 }),
          });
          toast(`Su bütçesi ${val} M m³ olarak güncellendi.`, '💧');
          await refreshAll(true);
        } catch (err) { toast(err.message, '⛔'); }
        return;
      }

      const qSave = e.target.closest('[data-quota-save]');
      if (qSave) {
        const ruleId = +qSave.dataset.quotaSave;
        const val = +$(`[data-quota-input="${ruleId}"]`).value;
        if (!val || val < 100) return;
        try {
          await api(`/admin/rules/${ruleId}`, {
            method: 'PATCH',
            body: JSON.stringify({ max_quota_decare: val }),
          });
          toast(`Kota tavanı ${fmt(val)} dönüm olarak güncellendi.`, '⚙️');
          await refreshAll(true);
        } catch (err) { toast(err.message, '⛔'); }
      }
    });

    document.addEventListener('change', (e) => {
      if (e.target.matches('[data-crisis]')) setCrisis(e.target.dataset.crisis, e.target.checked);
    });

    // İl / İlçe Arama & Seçici olayları
    $('#provinceSelect').addEventListener('change', (e) => {
      populateDistrictSelect(e.target.value);
      const prov = app.provinces.find((p) => String(p.id) === String(e.target.value));
      if (prov && prov.primary_region_id) {
        app.selectedDistrict = null;
        selectRegion(prov.primary_region_id, false);
      }
    });
    $('#districtSelect').addEventListener('change', (e) => {
      const dist = app.allDistricts.find((d) => d.id === e.target.value);
      if (dist) selectDistrict(dist, true);
    });
    const dSearch = $('#districtSearchInput');
    const dDrop = $('#districtSearchDropdown');
    dSearch.addEventListener('input', () => {
      const q = dSearch.value.trim().toLocaleLowerCase('tr-TR');
      if (q.length < 2) { dDrop.classList.add('is-hidden'); return; }
      const matches = app.allDistricts
        .filter((d) =>
          d.name.toLocaleLowerCase('tr-TR').includes(q) ||
          d.province_name.toLocaleLowerCase('tr-TR').includes(q) ||
          d.region_short.toLocaleLowerCase('tr-TR').includes(q))
        .sort((a, b) => {
          const as = a.name.toLocaleLowerCase('tr-TR').startsWith(q) ? 0 : 1;
          const bs = b.name.toLocaleLowerCase('tr-TR').startsWith(q) ? 0 : 1;
          return as - bs;
        })
        .slice(0, 12);
      if (!matches.length) {
        dDrop.innerHTML = '<div class="small muted" style="padding:10px 12px">Eşleşen ilçe bulunamadı.</div>';
      } else {
        dDrop.innerHTML = matches.map((d) => `
          <button type="button" class="sd-item" data-pick-district="${d.id}">
            <span><b>${esc(d.name)}</b> · ${esc(d.province_name)}</span>
            <small>${esc(d.region_short)}</small>
          </button>`).join('');
      }
      dDrop.classList.remove('is-hidden');
    });
    document.addEventListener('click', (e) => {
      if (!e.target.closest('#districtSearchBar')) dDrop.classList.add('is-hidden');
    });

    // İklim stres sliderları
    let climateTimer = null;
    const onClimateChange = () => {
      app.tempDelta = +$('#tempDelta').value;
      app.rainDelta = +$('#rainDelta').value;
      $('#tempDeltaVal').textContent = `+${nf1.format(app.tempDelta)} °C`;
      $('#rainDeltaVal').textContent = `%${app.rainDelta}`;
      clearTimeout(climateTimer);
      climateTimer = setTimeout(async () => {
        app.regionProducts = {};
        await refreshAll(true);
        if (app.lastSim) await runSimulation(false);
      }, 140);
    };
    $('#tempDelta').addEventListener('input', onClimateChange);
    $('#rainDelta').addEventListener('input', onClimateChange);
    $('#climateResetBtn').addEventListener('click', () => {
      $('#tempDelta').value = 0; $('#rainDelta').value = 0;
      onClimateChange();
    });

    simRegion.addEventListener('change', async () => {
      await fillProductSelect(simProduct.value);
      renderPreview(); invalidateSim(); app.swappedFrom = null;
    });
    simProduct.addEventListener('change', () => { renderPreview(); invalidateSim(); app.swappedFrom = null; });
    simPrevProduct.addEventListener('change', () => invalidateSim());
    simArea.addEventListener('input', () => { renderPreview(); invalidateSim(); });
    $('#quickArea').addEventListener('click', (e) => {
      const b = e.target.closest('button'); if (!b) return;
      simArea.value = b.dataset.v; renderPreview(); invalidateSim();
    });
    $('#simForm').addEventListener('submit', (e) => { e.preventDefault(); runSimulation(true); });
    $('#savePlanBtn').addEventListener('click', savePlan);

    // Mimari sekmeleri
    $$('.tab').forEach((t) => t.addEventListener('click', () => {
      $$('.tab').forEach((x) => { x.classList.toggle('active', x === t); x.setAttribute('aria-selected', x === t); });
      $$('.tab-panel').forEach((p) => p.classList.toggle('active', p.dataset.panel === t.dataset.tab));
      t.scrollIntoView({ behavior: 'smooth', inline: 'center', block: 'nearest' });
    }));

    // Giriş Modalı olayları
    $('#authModalClose').addEventListener('click', closeAuthModal);
    $('#authModal').addEventListener('click', (e) => { if (e.target === $('#authModal')) closeAuthModal(); });
    $('#pwToggle').addEventListener('click', () => {
      const inp = $('#loginPassword');
      inp.type = inp.type === 'password' ? 'text' : 'password';
    });
    $('#loginForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const errBox = $('#loginError');
      errBox.classList.add('is-hidden');
      const username = $('#loginUsername').value.trim();
      const password = $('#loginPassword').value;
      if (!username || !password) {
        errBox.textContent = 'Kullanıcı adı ve şifre zorunludur.';
        errBox.classList.remove('is-hidden');
        return;
      }
      try {
        const data = await api('/auth/login', {
          method: 'POST',
          body: JSON.stringify({ username, password }),
        });
        applyAuth(data.user, data.access_token);
        closeAuthModal();
        $('#loginPassword').value = '';
        await refreshAll(true);
        toast(`Hoş geldiniz, ${data.user.full_name} (${ROLE_META[data.user.role].short})!`, ROLE_META[data.user.role].icon);
      } catch (err) {
        errBox.textContent = err.message;
        errBox.classList.remove('is-hidden');
      }
    });

    // Yeni Çiftçi Kaydı (ÇKS + Belge + Simüle e-Devlet)
    $('#regDoc').addEventListener('change', (e) => {
      const file = e.target.files && e.target.files[0];
      app.regDoc = { name: null, data: null };
      if (!file) {
        $('#regDocHint').textContent = 'Seçilen belge Planlamacı / Yönetici onay ekranında görüntülenir (en fazla 1,5 MB).';
        return;
      }
      if (file.size > 1.5 * 1024 * 1024) {
        toast('Dosya 1,5 MB sınırını aşıyor; lütfen daha küçük bir dosya seçin.', '⚠️');
        e.target.value = '';
        return;
      }
      const reader = new FileReader();
      reader.onload = () => {
        app.regDoc = { name: file.name, data: reader.result };
        $('#regDocHint').innerHTML = `✅ Yüklendi: <b>${esc(file.name)}</b> (${Math.round(file.size / 1024)} KB)`;
      };
      reader.readAsDataURL(file);
    });

    $('#registerForm').addEventListener('submit', async (e) => {
      e.preventDefault();
      const errBox = $('#regError');
      errBox.classList.add('is-hidden');
      const payload = {
        full_name: $('#regName').value.trim(),
        email: $('#regEmail').value.trim(),
        password: $('#regPassword').value,
        region_id: $('#regRegion').value,
        cks_number: $('#regCks').value.trim(),
        cks_document_name: app.regDoc.name,
        cks_document_data: app.regDoc.data,
        auto_edevlet: $('#regAutoEdevlet').checked,
      };
      if (!payload.full_name || !payload.email || !payload.password || !payload.cks_number) {
        errBox.textContent = 'Lütfen Ad Soyad, E-posta, Şifre ve ÇKS / TÜRKVET numarasını doldurun.';
        errBox.classList.remove('is-hidden');
        return;
      }
      try {
        const data = await api('/auth/register', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        applyAuth(data.user, data.access_token);
        closeAuthModal();
        $('#registerForm').reset();
        app.regDoc = { name: null, data: null };
        $('#regDocHint').textContent = 'Seçilen belge Planlamacı / Yönetici onay ekranında görüntülenir (en fazla 1,5 MB).';
        await refreshAll(true);
        toast(data.message, data.auto_verified ? '✅' : '⏳');
      } catch (err) {
        errBox.textContent = err.message;
        errBox.classList.remove('is-hidden');
      }
    });

    // Resmî Belge modalı
    $('#certModalClose').addEventListener('click', closeCertModal);
    $('#certModal').addEventListener('click', (e) => { if (e.target === $('#certModal')) closeCertModal(); });
    $('#certPrintBtn').addEventListener('click', () => window.print());

    // Mobil menü
    const burger = $('#burger'), links = $('#navLinks');
    const closeMenu = () => { links.classList.remove('open'); $('#nav').classList.remove('menu-open'); burger.setAttribute('aria-expanded', 'false'); document.body.style.overflow = ''; };
    burger.addEventListener('click', () => {
      const open = !links.classList.contains('open');
      links.classList.toggle('open', open);
      $('#nav').classList.toggle('menu-open', open);
      burger.setAttribute('aria-expanded', String(open));
      document.body.style.overflow = open ? 'hidden' : '';
    });
    links.addEventListener('click', (e) => { if (e.target.closest('a, [data-open-auth], [data-logout]')) closeMenu(); });
    window.addEventListener('resize', () => {
      if (window.innerWidth > 960) closeMenu();
      fitTurkeyMap();
    });
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape') { closeMenu(); closeAuthModal(); closeCertModal(); } });

    // Nav scroll
    const nav = $('#nav');
    const sections = $$('main section[id]');
    const navLinks = $$('.nav-links a:not(.btn)');
    const onScroll = () => {
      nav.classList.toggle('scrolled', window.scrollY > 40);
      let current = '';
      sections.forEach((s) => { if (s.getBoundingClientRect().top < 140) current = s.id; });
      navLinks.forEach((a) => a.classList.toggle('active', a.getAttribute('href') === `#${current}`));
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();

    // Reveal
    if ('IntersectionObserver' in window) {
      const io = new IntersectionObserver((entries) => {
        entries.forEach((en) => { if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); } });
      }, { threshold: 0.05 });
      $$('.reveal').forEach((el) => io.observe(el));
    } else {
      $$('.reveal').forEach((el) => el.classList.add('in'));
    }
  }

  /* ---------------- Init ---------------- */
  async function init() {
    bindEvents();
    // Kayıtlı JWT varsa doğrula
    try {
      const savedToken = localStorage.getItem(TOKEN_KEY);
      if (savedToken) {
        app.token = savedToken;
        try {
          const me = await api('/auth/me');
          app.user = me;
          app.role = me.role;
          document.body.dataset.role = me.role;
          $('#simUser').value = me.full_name;
        } catch (_) {
          app.token = null;
          localStorage.removeItem(TOKEN_KEY);
        }
      }
    } catch (_) {}

    try {
      await refreshAll(false);
      initLeaflet();
      renderMap();
      // İlk açılışta Anamur Domates (26 dönüm) + Mersin/Anamur ilçe profili hazır gelsin
      const anamur = app.allDistricts.find((d) => d.id === 'mersin-anamur');
      if (anamur) {
        app.selectedDistrict = anamur;
        $('#provinceSelect').value = String(anamur.province_id);
        populateDistrictSelect(anamur.province_id, anamur.id);
        renderDetail();
      }
      simRegion.value = 'orta_akdeniz';
      await fillProductSelect('domates');
      simPrevProduct.value = 'domates';
      simArea.value = 26;
      renderPreview();
      await runSimulation(false);
    } catch (err) {
      const pill = $('#apiStatusPill');
      if (pill) { pill.classList.add('offline'); pill.innerHTML = '<i class="api-dot"></i> FastAPI Bağlantı Yok'; }
      toast(`Backend erişilemedi: ${err.message}. Sunucuyu başlatın (uvicorn).`, '⛔');
    }
  }

  init();
})();
