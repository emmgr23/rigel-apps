var courant = '~';

function taille(o) {
  var u = ['B', 'KB', 'MB', 'GB', 'TB'], i = 0;
  while (o >= 1000 && i < u.length - 1) { o /= 1000; i++; }
  return (i ? o.toFixed(1) : o) + ' ' + u[i];
}

function erreur(e) {
  var p = document.getElementById('erreur');
  p.textContent = e ? e.message || String(e) : '';
  p.hidden = !e;
}

function joindre(dossier, nom) {
  return dossier.replace(/\/$/, '') + '/' + nom;
}

function ouvrir(chemin) {
  erreur(null);
  document.getElementById('liste').replaceChildren(el('div', { class: 'note', text: 'Loading…' }));
  rigelCall('lister', { path: chemin })
    .then(function (r) {
      courant = r.path;
      document.getElementById('chemin').textContent = r.path;
      document.getElementById('titre-liste').textContent = r.entries.length + ' items';
      var lignes = r.entries.map(function (e) {
        var dossier = e.type === 'dir';
        return el('div', {}, [
          el('button', {
            class: 'lien nom',
            text: (dossier ? '📁 ' : '') + e.name,
            onclick: function () { dossier ? ouvrir(joindre(r.path, e.name)) : lire(joindre(r.path, e.name)); }
          }),
          el('span', { class: 'meta', text: dossier ? '' : taille(e.size) }),
          el('span', { class: 'meta', text: new Date(e.modified * 1000).toLocaleDateString() })
        ]);
      });
      document.getElementById('liste').replaceChildren.apply(document.getElementById('liste'), lignes);
    })
    .catch(erreur);
}

function lire(chemin) {
  erreur(null);
  rigelCall('lire', { path: chemin })
    .then(function (r) {
      var t = document.getElementById('titre-fichier'), pre = document.getElementById('fichier');
      t.textContent = chemin + ' · ' + taille(r.size) + (r.truncated ? ' (first 256 KB)' : '');
      pre.textContent = r.binary ? 'Binary file, not shown.' : r.text;
      t.hidden = pre.hidden = false;
      pre.scrollIntoView({ behavior: 'smooth', block: 'start' });
    })
    .catch(erreur);
}

document.getElementById('haut').onclick = function () {
  ouvrir(courant.replace(/\/[^/]+\/?$/, '') || '/');
};
document.getElementById('maison').onclick = function () { ouvrir('~'); };
document.getElementById('bureau').onclick = function () { ouvrir('~/Desktop'); };
document.getElementById('recherche').onsubmit = function (ev) {
  ev.preventDefault();
  var nom = document.getElementById('nom').value.trim();
  if (!nom) return;
  erreur(null);
  rigelCall('chercher', { name: nom, folder: courant })
    .then(function (r) {
      document.getElementById('titre-liste').textContent = r.results.length + ' found for “' + nom + '”';
      var lignes = r.results.map(function (p) {
        return el('div', {}, [el('button', { class: 'lien nom', text: p, onclick: function () { lire(p); } })]);
      });
      document.getElementById('liste').replaceChildren.apply(document.getElementById('liste'), lignes);
    })
    .catch(erreur);
};

ouvrir('~');
