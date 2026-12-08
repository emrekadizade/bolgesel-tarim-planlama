/* =========================================================
   Demo veri seti — Bölgesel Tarımsal Üretim Planlama Sistemi
   (Gerçek sistemde bu veriler FastAPI + PostgreSQL'den gelir)
   Su değerleri m³, alanlar dekar (da) cinsindendir.
   ========================================================= */

const WATER_CRITICAL = 0.85; // Su bütçesi kritik eşiği (%85)
const QUOTA_WARNING = 0.70;  // Sarı bölge başlangıcı (%70 üzeri)

const CATEGORY_LABELS = {
  meyve: 'Meyve',
  sebze: 'Sebze',
  tarla: 'Tarla',
  endustri: 'Endüstri / Nakit',
  yem: 'Kaba Yem',
};

const INFRA_LABELS = {
  sera: 'Sera / Örtüaltı',
  bahce: 'Bahçe / Çok yıllık',
  tarla: 'Açık tarla',
  yem: 'Yem tarlası',
};

/* products tablosu */
const PRODUCTS = {
  muz:        { name: 'Muz',             icon: '🍌', category: 'meyve',    infra: 'sera',  water: 1400, drought: false, minT: 15, maxT: 35 },
  avokado:    { name: 'Avokado',         icon: '🥑', category: 'meyve',    infra: 'sera',  water: 900,  drought: false, minT: 10, maxT: 33 },
  domates:    { name: 'Domates (Sera)',  icon: '🍅', category: 'sebze',    infra: 'sera',  water: 600,  drought: false, minT: 12, maxT: 32 },
  biber:      { name: 'Biber (Sera)',    icon: '🫑', category: 'sebze',    infra: 'sera',  water: 550,  drought: false, minT: 12, maxT: 32 },
  cilek:      { name: 'Çilek',           icon: '🍓', category: 'meyve',    infra: 'sera',  water: 480,  drought: false, minT: 8,  maxT: 28 },
  findik:     { name: 'Fındık',          icon: '🌰', category: 'meyve',    infra: 'bahce', water: 350,  drought: false, minT: -8, maxT: 30 },
  cay:        { name: 'Çay',             icon: '🍵', category: 'endustri', infra: 'bahce', water: 420,  drought: false, minT: -5, maxT: 30 },
  kivi:       { name: 'Kivi',            icon: '🥝', category: 'meyve',    infra: 'bahce', water: 700,  drought: false, minT: -5, maxT: 32 },
  zeytin:     { name: 'Zeytin',          icon: '🫒', category: 'meyve',    infra: 'bahce', water: 280,  drought: true,  minT: -7, maxT: 40 },
  uzum:       { name: 'Üzüm (Bağ)',      icon: '🍇', category: 'meyve',    infra: 'bahce', water: 350,  drought: true,  minT: -15, maxT: 38 },
  fistik:     { name: 'Antep Fıstığı',   icon: '🥜', category: 'meyve',    infra: 'bahce', water: 250,  drought: true,  minT: -10, maxT: 42 },
  bugday:     { name: 'Buğday',          icon: '🌾', category: 'tarla',    infra: 'tarla', water: 150,  drought: true,  minT: -20, maxT: 32 },
  arpa:       { name: 'Arpa',            icon: '🌾', category: 'tarla',    infra: 'tarla', water: 120,  drought: true,  minT: -20, maxT: 32 },
  nohut:      { name: 'Nohut',           icon: '🫘', category: 'tarla',    infra: 'tarla', water: 90,   drought: true,  minT: -5, maxT: 35 },
  mercimek:   { name: 'Mercimek',        icon: '🫘', category: 'tarla',    infra: 'tarla', water: 80,   drought: true,  minT: -8, maxT: 35 },
  misir:      { name: 'Mısır (Dane)',    icon: '🌽', category: 'tarla',    infra: 'tarla', water: 650,  drought: false, minT: 10, maxT: 35 },
  celtik:     { name: 'Çeltik (Pirinç)', icon: '🍚', category: 'tarla',    infra: 'tarla', water: 1800, drought: false, minT: 12, maxT: 35 },
  pancar:     { name: 'Şeker Pancarı',   icon: '🟣', category: 'endustri', infra: 'tarla', water: 850,  drought: false, minT: -5, maxT: 30 },
  aycicegi:   { name: 'Ayçiçeği',        icon: '🌻', category: 'endustri', infra: 'tarla', water: 380,  drought: false, minT: 5,  maxT: 35 },
  pamuk:      { name: 'Pamuk',           icon: '☁️', category: 'endustri', infra: 'tarla', water: 900,  drought: false, minT: 15, maxT: 40 },
  yonca:      { name: 'Yonca',           icon: '☘️', category: 'yem',      infra: 'yem',   water: 950,  drought: false, minT: -15, maxT: 35 },
  korunga:    { name: 'Korunga',         icon: '🌿', category: 'yem',      infra: 'yem',   water: 180,  drought: true,  minT: -25, maxT: 32 },
  fig:        { name: 'Fiğ',             icon: '🌱', category: 'yem',      infra: 'yem',   water: 140,  drought: true,  minT: -15, maxT: 30 },
  silaj:      { name: 'Silajlık Mısır',  icon: '🌽', category: 'yem',      infra: 'yem',   water: 600,  drought: false, minT: 10, maxT: 35 },
};

/* regions tablosu — budget / used: m³ (pilot planlama bütçesi) */
const REGIONS = [
  {
    id: 'akdeniz', name: 'Akdeniz – Anamur Havzası', short: 'Anamur',
    climate: 'Akdeniz (sıcak-nemli kıyı)', altitude: 45,
    budget: 60e6, used: 37.8e6, lon: 32.85, lat: 36.55,
    focus: 'Tropik meyve ve örtüaltı',
  },
  {
    id: 'ege', name: 'Ege – Menderes Havzası', short: 'Ege',
    climate: 'Akdeniz (ılıman)', altitude: 180,
    budget: 90e6, used: 61e6, lon: 28.05, lat: 38.15,
    focus: 'Zeytin, bağ ve pamuk',
  },
  {
    id: 'marmara', name: 'Marmara – Trakya Havzası', short: 'Trakya',
    climate: 'Geçiş (ılıman-karasal)', altitude: 150,
    budget: 95e6, used: 49e6, lon: 27.2, lat: 41.3,
    focus: 'Ayçiçeği, buğday ve çeltik',
  },
  {
    id: 'karadeniz', name: 'Karadeniz Sahil Kuşağı', short: 'Karadeniz',
    climate: 'Ilıman-yağışlı okyanusal', altitude: 120,
    budget: 140e6, used: 52e6, lon: 38.6, lat: 40.75,
    focus: 'Fındık ve çay',
  },
  {
    id: 'icanadolu', name: 'İç Anadolu – Konya Kapalı Havzası', short: 'İç Anadolu',
    climate: 'Yarı kurak karasal', altitude: 1020,
    budget: 120e6, used: 100.5e6, lon: 33.2, lat: 38.7,
    focus: 'Hububat ve baklagil (kuru tarım)',
  },
  {
    id: 'dogu', name: 'Doğu Anadolu Yaylaları', short: 'Doğu Anadolu',
    climate: 'Sert karasal', altitude: 1850,
    budget: 80e6, used: 36e6, lon: 41.7, lat: 39.45,
    focus: 'Hayvancılık ve kaba yem',
    livestock: 2850000, cashRestricted: true,
  },
  {
    id: 'gap', name: 'Güneydoğu – GAP / Harran', short: 'GAP',
    climate: 'Sıcak yarı kurak', altitude: 450,
    budget: 150e6, used: 114e6, lon: 39.4, lat: 37.3,
    focus: 'Pamuk, fıstık ve mercimek',
  },
];

/* region_product_rules tablosu */
const RULES = [
  // Akdeniz – Anamur
  { region: 'akdeniz', product: 'muz',     primary: true,  max: 12000, planned: 8200 },
  { region: 'akdeniz', product: 'domates', primary: true,  max: 9000,  planned: 7100 },
  { region: 'akdeniz', product: 'avokado', primary: true,  max: 3000,  planned: 2850 },
  { region: 'akdeniz', product: 'cilek',   primary: false, max: 4000,  planned: 1500 },
  { region: 'akdeniz', product: 'biber',   primary: false, max: 5000,  planned: 2900 },
  // Ege
  { region: 'ege', product: 'zeytin',  primary: true,  max: 20000, planned: 11800 },
  { region: 'ege', product: 'uzum',    primary: true,  max: 15000, planned: 9000 },
  { region: 'ege', product: 'pamuk',   primary: false, max: 8000,  planned: 7300 },
  { region: 'ege', product: 'muz',     primary: false, max: 2500,  planned: 2350 },
  { region: 'ege', product: 'avokado', primary: false, max: 2000,  planned: 700 },
  { region: 'ege', product: 'domates', primary: false, max: 6000,  planned: 3100 },
  // Marmara – Trakya
  { region: 'marmara', product: 'aycicegi', primary: true,  max: 22000, planned: 14000 },
  { region: 'marmara', product: 'bugday',   primary: true,  max: 25000, planned: 16000 },
  { region: 'marmara', product: 'celtik',   primary: true,  max: 6000,  planned: 4400 },
  { region: 'marmara', product: 'misir',    primary: false, max: 7000,  planned: 3200 },
  // Karadeniz
  { region: 'karadeniz', product: 'findik', primary: true,  max: 30000, planned: 22500 },
  { region: 'karadeniz', product: 'cay',    primary: true,  max: 18000, planned: 12000 },
  { region: 'karadeniz', product: 'kivi',   primary: false, max: 3000,  planned: 900 },
  { region: 'karadeniz', product: 'misir',  primary: false, max: 6000,  planned: 3800 },
  { region: 'karadeniz', product: 'celtik', primary: false, max: 4000,  planned: 4000 },
  // İç Anadolu
  { region: 'icanadolu', product: 'bugday',   primary: true,  max: 40000, planned: 26000 },
  { region: 'icanadolu', product: 'arpa',     primary: true,  max: 20000, planned: 12500 },
  { region: 'icanadolu', product: 'nohut',    primary: false, max: 8000,  planned: 3100 },
  { region: 'icanadolu', product: 'mercimek', primary: false, max: 6000,  planned: 2200 },
  { region: 'icanadolu', product: 'pancar',   primary: false, max: 6000,  planned: 6000 },
  { region: 'icanadolu', product: 'misir',    primary: false, max: 5000,  planned: 3900 },
  { region: 'icanadolu', product: 'aycicegi', primary: false, max: 7000,  planned: 4100 },
  // Doğu Anadolu
  { region: 'dogu', product: 'yonca',   primary: true,  max: 25000, planned: 13000 },
  { region: 'dogu', product: 'korunga', primary: true,  max: 15000, planned: 6200 },
  { region: 'dogu', product: 'fig',     primary: true,  max: 12000, planned: 4100 },
  { region: 'dogu', product: 'silaj',   primary: false, max: 8000,  planned: 5600 },
  { region: 'dogu', product: 'arpa',    primary: false, max: 10000, planned: 6800 },
  { region: 'dogu', product: 'pancar',  primary: false, max: 3000,  planned: 1800 },
  // GAP
  { region: 'gap', product: 'pamuk',    primary: true,  max: 25000, planned: 19500 },
  { region: 'gap', product: 'fistik',   primary: true,  max: 15000, planned: 8800 },
  { region: 'gap', product: 'mercimek', primary: true,  max: 12000, planned: 7000 },
  { region: 'gap', product: 'bugday',   primary: false, max: 18000, planned: 9800 },
  { region: 'gap', product: 'misir',    primary: false, max: 9000,  planned: 6900 },
  { region: 'gap', product: 'muz',      primary: false, max: 1500,  planned: 1200 },
];

/* Basitleştirilmiş Türkiye silueti (boylam, enlem) */
const TR_OUTLINE = [
  // Trakya
  [
    [26.05, 40.72], [26.35, 41.25], [26.62, 41.65], [26.35, 41.8], [27.0, 42.05], [28.0, 41.98],
    [29.05, 41.22], [29.0, 41.02], [28.4, 40.98], [27.5, 40.97], [27.1, 40.62], [26.68, 40.42],
    [26.2, 40.05], [26.5, 40.42], [26.75, 40.56], [26.3, 40.62],
  ],
  // Anadolu
  [
    [29.12, 41.18], [30.0, 41.15], [31.4, 41.3], [32.4, 41.75], [33.4, 42.0], [34.8, 41.98],
    [35.2, 42.05], [35.5, 41.65], [36.3, 41.35], [36.9, 41.38], [37.5, 41.1], [38.3, 40.95],
    [39.7, 41.0], [40.5, 41.05], [41.5, 41.5], [42.5, 41.5], [43.45, 41.15], [43.6, 40.6],
    [43.7, 40.15], [44.75, 39.7], [44.3, 39.35], [44.45, 38.4], [44.25, 37.95], [44.8, 37.2],
    [44.2, 37.0], [43.1, 37.35], [42.3, 37.1], [41.0, 37.05], [40.0, 36.85], [38.5, 36.75],
    [37.1, 36.65], [36.65, 36.85], [36.7, 36.25], [36.15, 35.85], [35.85, 35.95], [36.0, 36.55],
    [35.6, 36.6], [34.6, 36.8], [34.0, 36.3], [33.3, 36.15], [32.8, 36.03], [32.0, 36.55],
    [31.2, 36.85], [30.6, 36.75], [30.45, 36.25], [29.6, 36.15], [29.1, 36.65], [28.3, 36.75],
    [27.4, 36.95], [27.3, 37.4], [27.2, 37.95], [26.3, 38.3], [26.8, 38.65], [26.7, 39.3],
    [26.1, 39.5], [26.2, 40.0], [26.7, 40.35], [27.5, 40.35], [28.2, 40.4], [29.0, 40.4],
    [29.9, 40.75], [29.4, 40.8], [29.02, 41.0],
  ],
];
