'use strict';

const DURATION_LIMITS = [[900, '15 phút'], [3600, '1 giờ'], [28800, '8 giờ'], [86400, '24 giờ'], [604800, '7 ngày']];

function durationOptions(selected, noneLabel = '') {
  const current = selected === null || selected === undefined ? '' : String(selected);
  const isPreset = DURATION_LIMITS.some(([value]) => String(value) === current);
  const none = noneLabel ? `<option value=""${current === '' ? ' selected' : ''}>${escapeHTML(noneLabel)}</option>` : '';
  const custom = current && !isPreset ? `<option value="${escapeHTML(current)}" selected>${escapeHTML(current)} giây (đề xuất)</option>` : '';
  const presets = DURATION_LIMITS.map(([value, label]) =>
    `<option value="${value}"${current === String(value) ? ' selected' : ''}>${label}</option>`).join('');
  return none + custom + presets;
}

function durationLabel(seconds, noneLabel = 'Không giới hạn') {
  if (seconds === '' || seconds === null || seconds === undefined || Number(seconds) <= 0) return noneLabel;
  const found = DURATION_LIMITS.find(([value]) => value === Number(seconds));
  return found ? found[1] : `${Number(seconds)} giây`;
}
