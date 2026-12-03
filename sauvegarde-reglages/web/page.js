function erreur(e) {
  var p = document.getElementById('erreur');
  p.textContent = e ? e.message || String(e) : '';
  p.hidden = !e;
}

function apercu() {
  return rigelCall('exporter').then(function (r) {
    document.getElementById('apercu').textContent = JSON.stringify(r, null, 2);
    return r;
  });
}

document.getElementById('sauver').onclick = function () {
  erreur(null);
  apercu()
    .then(function (r) {
      var blob = new Blob([JSON.stringify(r, null, 2)], { type: 'application/json' });
      var a = el('a', { href: URL.createObjectURL(blob), download: 'rigel-settings-' + new Date().toISOString().slice(0, 10) + '.json' });
      document.body.appendChild(a);
      a.click();
      a.remove();
    })
    .catch(erreur);
};

document.getElementById('fichier').onchange = function (ev) {
  var f = ev.target.files[0];
  if (!f) return;
  erreur(null);
  f.text()
    .then(function (t) { return rigelCall('restaurer', { settings: JSON.parse(t) }); })
    .then(function (r) {
      document.getElementById('info').textContent = 'Restored: ' + r.restored.join(', ') + '. ' + r.note;
      return apercu();
    })
    .catch(erreur)
    .finally(function () { ev.target.value = ''; });
};

apercu().catch(erreur);
