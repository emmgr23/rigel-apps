// Relue toutes les 5 s, comme l'écran du boîtier.
var PERIODE_MS = 5000;

function duree(s) {
  if (s == null) return '-';
  var j = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60);
  return j ? j + 'd ' + h + 'h' : h + 'h ' + (m < 10 ? '0' : '') + m + 'm';
}

function carte(lib, val, unite, point) {
  return el('div', { class: 'carte' }, [
    el('div', { class: 'lib' }, [point ? el('span', { class: 'point ' + point }) : null, lib]),
    el('div', { class: 'val' }, [val == null ? '-' : String(val), unite && val != null ? el('small', { text: unite }) : null])
  ]);
}

function seuil(v, orange, rouge) {
  if (v == null) return '';
  return v >= rouge ? 'ko' : v >= orange ? '' : 'ok';
}

function charger() {
  rigelCall('etat')
    .then(function (e) {
      var c = document.getElementById('cartes');
      c.replaceChildren(
        carte('Temperature', e.temperature_c, '°C', seuil(e.temperature_c, 70, 85)),
        carte('Processor', e.cpu_percent, '%', seuil(e.cpu_percent, 70, 90)),
        carte('Memory', e.memory_used_mb, '/ ' + e.memory_total_mb + ' MB'),
        carte('Storage free', e.storage_free_gb, '/ ' + e.storage_total_gb + ' GB'),
        carte('Address', e.ip || 'offline', '', e.ip ? 'ok' : 'ko'),
        carte('Uptime', duree(e.uptime_s))
      );
      document.getElementById('erreur').hidden = true;
      document.getElementById('maj').textContent = 'Updated ' + new Date().toLocaleTimeString();
    })
    .catch(function (err) {
      var p = document.getElementById('erreur');
      p.textContent = err.message;
      p.hidden = false;
    });
}

charger();
setInterval(charger, PERIODE_MS);
