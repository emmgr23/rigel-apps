// Pages des applications Rigel : thème de la page principale et appel des
// outils de l'application par l'API du boîtier (POST /api/rigel/apps/call),
// avec le cookie de connexion de la page principale.
(function () {
  var t = 'cyberpunk';
  try {
    var v = localStorage.getItem('nano-kvm-theme');
    if (v === 'dark' || v === 'light' || v === 'cyberpunk' || v === 'neon') t = v;
  } catch (e) {}
  document.documentElement.dataset.theme = t;
})();

// Dossier de l'application, lu dans l'adresse : /rigel-apps/<dossier>/.
function rigelAppId() {
  var m = location.pathname.match(/^\/rigel-apps\/([a-z0-9][a-z0-9_-]*)\//);
  return m ? m[1] : '';
}

function rigelCall(tool, args) {
  return fetch('/api/rigel/apps/call', {
    method: 'POST',
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id: rigelAppId(), tool: tool, arguments: args || {} })
  })
    .then(function (r) {
      if (r.status === 401) throw new Error('Session expired: sign in again on the main page.');
      return r.json();
    })
    .then(function (rsp) {
      if (rsp.code !== 0) throw new Error(rsp.msg || 'Error ' + rsp.code);
      var res = rsp.data.result;
      return typeof res === 'string' ? JSON.parse(res) : res;
    });
}

function el(tag, attrs, enfants) {
  var e = document.createElement(tag);
  for (var k in attrs || {}) {
    if (k === 'class') e.className = attrs[k];
    else if (k === 'text') e.textContent = attrs[k];
    else if (k.slice(0, 2) === 'on') e.addEventListener(k.slice(2), attrs[k]);
    else e.setAttribute(k, attrs[k]);
  }
  (enfants || []).forEach(function (c) {
    if (c != null) e.appendChild(typeof c === 'string' ? document.createTextNode(c) : c);
  });
  return e;
}
