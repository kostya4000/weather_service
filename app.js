(function () {
  'use strict';

  const CONDITION_RU = {
    clear: 'Ясно',
    mainly_clear: 'Преимущественно ясно',
    partly_cloudy: 'Переменная облачность',
    overcast: 'Пасмурно',
    fog: 'Туман',
    drizzle: 'Морось',
    freezing_drizzle: 'Ледяная морось',
    rain: 'Дождь',
    freezing_rain: 'Ледяной дождь',
    snow: 'Снег',
    snow_grains: 'Снежная крупа',
    rain_showers: 'Ливень',
    snow_showers: 'Снегопад',
    thunderstorm: 'Гроза',
    thunderstorm_hail: 'Гроза с градом',
    unknown: 'Нет данных'
  };

  const CONDITION_GROUP = {
    clear: 'sun',
    mainly_clear: 'sun',
    partly_cloudy: 'partly',
    overcast: 'cloud',
    fog: 'fog',
    drizzle: 'rain',
    rain: 'rain',
    rain_showers: 'rain',
    freezing_rain: 'rain',
    freezing_drizzle: 'snow',
    snow: 'snow',
    snow_grains: 'snow',
    snow_showers: 'snow',
    thunderstorm: 'storm',
    thunderstorm_hail: 'storm'
  };

  const ICONS = {
    sun: '<svg viewBox="0 0 64 64" aria-hidden="true"><circle cx="32" cy="32" r="13" fill="#f5b83d"/><g stroke="#f5b83d" stroke-width="4" stroke-linecap="round"><path d="M32 7v7M32 50v7M7 32h7M50 32h7M14.3 14.3l5 5M44.7 44.7l5 5M49.7 14.3l-5 5M19.3 44.7l-5 5"/></g></svg>',
    partly: '<svg viewBox="0 0 64 64" aria-hidden="true"><circle cx="25" cy="24" r="10" fill="#f5b83d"/><g stroke="#f5b83d" stroke-width="3" stroke-linecap="round"><path d="M25 7v4M25 37v4M8 24h4M15 14l3 3M35 14l-3 3"/></g><path d="M23 47h25a8 8 0 0 0 1-15.9A11 11 0 0 0 28 29a9 9 0 0 0-5 18z" fill="#b9c9dc" stroke="#9fb3ca" stroke-width="2" stroke-linejoin="round"/></svg>',
    cloud: '<svg viewBox="0 0 64 64" aria-hidden="true"><path d="M17 49h31a10 10 0 0 0 1-19.9A13 13 0 0 0 24 26a11 11 0 0 0-7 23z" fill="#b9c9dc" stroke="#9fb3ca" stroke-width="2.5" stroke-linejoin="round"/></svg>',
    fog: '<svg viewBox="0 0 64 64" aria-hidden="true"><path d="M17 40h31a9 9 0 0 0 1-17.9A12 12 0 0 0 25 19a10 10 0 0 0-8 21z" fill="#b9c9dc" stroke="#9fb3ca" stroke-width="2.5" stroke-linejoin="round"/><g stroke="#9fb3ca" stroke-width="3" stroke-linecap="round"><path d="M13 46h38M17 53h30"/></g></svg>',
    rain: '<svg viewBox="0 0 64 64" aria-hidden="true"><path d="M17 40h31a9 9 0 0 0 1-17.9A12 12 0 0 0 25 19a10 10 0 0 0-8 21z" fill="#b9c9dc" stroke="#9fb3ca" stroke-width="2.5" stroke-linejoin="round"/><g stroke="#4e9be8" stroke-width="3.5" stroke-linecap="round"><path d="M22 46l-2 7M32 46l-2 7M42 46l-2 7"/></g></svg>',
    snow: '<svg viewBox="0 0 64 64" aria-hidden="true"><path d="M17 39h31a9 9 0 0 0 1-17.9A12 12 0 0 0 25 18a10 10 0 0 0-8 21z" fill="#c8d8ea" stroke="#9fb3ca" stroke-width="2.5" stroke-linejoin="round"/><g fill="#6eaee9"><circle cx="22" cy="47" r="2.7"/><circle cx="32" cy="51" r="2.7"/><circle cx="42" cy="47" r="2.7"/><circle cx="27" cy="57" r="2.2"/><circle cx="38" cy="57" r="2.2"/></g></svg>',
    storm: '<svg viewBox="0 0 64 64" aria-hidden="true"><path d="M17 38h31a9 9 0 0 0 1-17.9A12 12 0 0 0 25 18a10 10 0 0 0-8 20z" fill="#8799af" stroke="#6f8299" stroke-width="2.5" stroke-linejoin="round"/><path d="M33 36l-6 12h6l-3 11 11-15h-6l4-8z" fill="#f5b83d"/></svg>'
  };

  const $ = (id) => document.getElementById(id);
  const state = {
    cities: [],
    selected: null,
    activeIndex: -1,
    filtered: [],
    cache: new Map()
  };

  function normalize(text) {
    return String(text || '').toLocaleLowerCase('ru-RU').replace(/ё/g, 'е');
  }

  function formatTemp(value) {
    if (value === null || value === undefined) return '—';
    const rounded = Math.round(Number(value));
    return (rounded > 0 ? '+' : '') + rounded + '°';
  }

  function formatDateRu(isoDate) {
    if (!isoDate) return '';
    const parts = String(isoDate).split('-');
    if (parts.length !== 3) return String(isoDate);
    return `${parts[2]}.${parts[1]}`;
  }

  function formatUpdated(iso, timeZone) {
    if (!iso) return '';
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return '';
    try {
      return new Intl.DateTimeFormat('ru-RU', {
        timeZone: timeZone || undefined,
        day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit'
      }).format(date);
    } catch (e) {
      return date.toLocaleString('ru-RU');
    }
  }

  function localTime(timeZone) {
    try {
      return new Intl.DateTimeFormat('ru-RU', {
        timeZone: timeZone || undefined,
        hour: '2-digit', minute: '2-digit'
      }).format(new Date());
    } catch (e) {
      return new Date().toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
    }
  }

  function conditionRu(condition) {
    return CONDITION_RU[condition] || CONDITION_RU.unknown;
  }

  function iconHtml(condition) {
    const key = CONDITION_GROUP[condition] || 'cloud';
    return ICONS[key] || ICONS.cloud;
  }

  function setStatus(message, isError) {
    const el = $('status');
    el.textContent = message || '';
    el.classList.toggle('error', !!isError);
  }

  function showSuggestions(list) {
    const box = $('suggestions');
    state.filtered = list;
    state.activeIndex = list.length ? 0 : -1;
    if (!list.length) {
      box.hidden = true;
      $('citySearch').setAttribute('aria-expanded', 'false');
      return;
    }
    box.innerHTML = list.map((city, index) => {
      const meta = [city.region, city.federal_district].filter(Boolean).join(' · ');
      return `<button type="button" class="suggestion${index === 0 ? ' active' : ''}" role="option" data-id="${city.id}" data-index="${index}">
        <strong>${escapeHtml(city.name)}</strong><span>${escapeHtml(meta)}</span>
      </button>`;
    }).join('');
    box.hidden = false;
    $('citySearch').setAttribute('aria-expanded', 'true');
    box.querySelectorAll('.suggestion').forEach((btn) => {
      btn.addEventListener('click', () => selectCity(btn.dataset.id));
    });
  }

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (ch) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[ch]));
  }

  function filterCities(query) {
    const q = normalize(query.trim());
    if (!q) return [];
    const starts = [];
    const contains = [];
    for (const city of state.cities) {
      const name = normalize(city.name);
      const hay = name + ' ' + normalize(city.region) + ' ' + normalize(city.federal_district);
      if (name.startsWith(q)) starts.push(city);
      else if (hay.includes(q)) contains.push(city);
      if (starts.length >= 12) break;
    }
    starts.sort((a, b) => (b.population || 0) - (a.population || 0));
    contains.sort((a, b) => (b.population || 0) - (a.population || 0));
    return starts.concat(contains).slice(0, 12);
  }

  async function selectCity(id, pushUrl = true) {
    const city = state.cities.find((c) => c.id === id) || state.cities.find((c) => c.id === id.toLowerCase());
    if (!city) {
      setStatus('Город не найден в справочнике', true);
      return;
    }
    state.selected = city;
    $('citySearch').value = city.name;
    $('clearSearch').hidden = false;
    $('suggestions').hidden = true;
    $('citySearch').setAttribute('aria-expanded', 'false');
    if (pushUrl && history.replaceState) {
      const url = new URL(window.location.href);
      url.searchParams.set('city', city.id);
      history.replaceState(null, '', url);
    }
    setStatus('Загрузка погоды…', false);
    try {
      let weather = state.cache.get(city.id);
      if (!weather) {
        const response = await fetch(`api/v1/weather/${encodeURIComponent(city.id)}.json`, { cache: 'no-store' });
        if (!response.ok) throw new Error('HTTP ' + response.status);
        weather = await response.json();
        state.cache.set(city.id, weather);
      }
      renderWeather(weather);
      setStatus('', false);
    } catch (err) {
      setStatus('Не удалось загрузить погоду: ' + err.message, true);
    }
  }

  function renderDay(prefix, day) {
    if (!day) {
      $(prefix + 'Date').textContent = '';
      $(prefix + 'Icon').innerHTML = ICONS.cloud;
      $(prefix + 'Max').textContent = '—';
      $(prefix + 'Min').textContent = '—';
      $(prefix + 'Condition').textContent = 'Нет данных';
      $(prefix + 'Precip').textContent = '—';
      return;
    }
    $(prefix + 'Date').textContent = formatDateRu(day.date);
    $(prefix + 'Icon').innerHTML = iconHtml(day.condition);
    $(prefix + 'Max').textContent = formatTemp(day.temperature_max);
    $(prefix + 'Min').textContent = formatTemp(day.temperature_min);
    $(prefix + 'Condition').textContent = conditionRu(day.condition);
    $(prefix + 'Precip').textContent = day.precipitation_probability === null || day.precipitation_probability === undefined
      ? '—'
      : day.precipitation_probability + '%';
  }

  function renderWeather(w) {
    const current = w.current || {};
    $('weather').hidden = false;
    $('cityName').textContent = w.city;
    $('cityRegion').textContent = [w.region, w.federal_district].filter(Boolean).join(' · ');
    $('cityTime').textContent = localTime(w.timezone);
    $('currentIcon').innerHTML = iconHtml(current.condition);
    $('currentTemp').textContent = formatTemp(current.temperature);
    $('currentCondition').textContent = conditionRu(current.condition);
    $('feelsLike').textContent = (current.feels_like === null || current.feels_like === undefined)
      ? 'Ощущается как —'
      : `Ощущается как ${formatTemp(current.feels_like)}`;
    $('humidity').textContent = current.humidity === null || current.humidity === undefined
      ? '—'
      : current.humidity + '%';
    $('wind').textContent = current.wind === null || current.wind === undefined
      ? '—'
      : Number(current.wind).toFixed(1).replace('.', ',') + ' м/с';
    $('coords').textContent = `${Number(w.latitude).toFixed(2)}, ${Number(w.longitude).toFixed(2)}`;
    $('updatedAt').textContent = 'Обновлено: ' + formatUpdated(w.updated, w.timezone);
    const weatherLink = `api/v1/weather/${encodeURIComponent(w.id)}.json`;
    $('weatherApiLink').href = weatherLink;
    $('weatherApiLink').textContent = weatherLink;
    renderDay('today', w.today);
    renderDay('tomorrow', w.tomorrow);
  }

  function updateClock() {
    const w = state.selected;
    if (!w) return;
    // Local time is refreshed from the currently rendered weather timezone.
    const weather = state.cache.get(w.id);
    if (weather) $('cityTime').textContent = localTime(weather.timezone);
  }

  async function init() {
    const input = $('citySearch');
    const clear = $('clearSearch');

    input.addEventListener('input', () => {
      clear.hidden = !input.value;
      showSuggestions(filterCities(input.value));
    });
    input.addEventListener('focus', () => {
      if (input.value.trim()) showSuggestions(filterCities(input.value));
    });
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') {
        $('suggestions').hidden = true;
        input.blur();
        return;
      }
      if (!state.filtered.length) return;
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault();
        const delta = e.key === 'ArrowDown' ? 1 : -1;
        state.activeIndex = (state.activeIndex + delta + state.filtered.length) % state.filtered.length;
        const buttons = $('suggestions').querySelectorAll('.suggestion');
        buttons.forEach((b, i) => b.classList.toggle('active', i === state.activeIndex));
        const active = buttons[state.activeIndex];
        if (active) active.scrollIntoView({ block: 'nearest' });
      } else if (e.key === 'Enter' && state.activeIndex >= 0) {
        e.preventDefault();
        selectCity(state.filtered[state.activeIndex].id);
      }
    });
    clear.addEventListener('click', () => {
      input.value = '';
      clear.hidden = true;
      $('suggestions').hidden = true;
      input.focus();
    });
    document.addEventListener('click', (e) => {
      if (!e.target.closest('.search-wrap')) {
        $('suggestions').hidden = true;
        input.setAttribute('aria-expanded', 'false');
      }
    });

    try {
      const [metaRes, citiesRes] = await Promise.all([
        fetch('api/v1/index.json', { cache: 'no-store' }),
        fetch('api/v1/cities/index.json', { cache: 'no-store' })
      ]);
      if (!citiesRes.ok) throw new Error('HTTP ' + citiesRes.status);
      state.cities = await citiesRes.json();
      let updateInfo = '';
      if (metaRes.ok) {
        const meta = await metaRes.json();
        updateInfo = meta.generated_at
          ? ` · обновлено ${formatUpdated(meta.generated_at)} UTC`
          : '';
      }
      $('subtitle').textContent = `Городов в справочнике: ${state.cities.length}${updateInfo}`;
      const params = new URLSearchParams(window.location.search);
      let initialId = (params.get('city') || 'moskva').toLowerCase();
      if (!state.cities.some((c) => c.id === initialId)) initialId = 'moskva';
      await selectCity(initialId, false);
    } catch (err) {
      $('subtitle').textContent = 'Ошибка загрузки справочника городов';
      setStatus('Не удалось загрузить список городов: ' + err.message, true);
    }

    setInterval(updateClock, 30000);
  }

  document.addEventListener('DOMContentLoaded', init);
})();
