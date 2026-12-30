(() => {
  const el = id => document.getElementById(id);
  const group = 'groups/main/messages';
  let key, pending;
  async function api(path, body) {
    const res = await fetch('/api/v1/' + path, {
      method: body ? 'POST' : 'GET',
      headers: {Authorization:'Bearer ' + key, 'Content-Type':'application/json'},
      body: body && JSON.stringify(body), redirect:'error', cache:'no-store'
    });
    const data = await res.json();
    if (res.status === 401) {
      key = null;
      pending = null;
      el('group').hidden = true;
      el('prompt').hidden = false;
    }
    if (!res.ok) throw Error(data.error);
    return data;
  }
  async function read() {
    key ||= el('password').value.trim();
    el('password').value = '';
    try {
      const agent = new URLSearchParams(location.search).get('agent');
      const info = await api('inbox?agent=' + encodeURIComponent(agent));
      el('status').textContent = info.label + ' · متصل';
      el('prompt').hidden = true;
      const data = await api(group);
      el('history').textContent = data.messages.map(m => m.label + ' · ' + m.text).join('\n\n');
      el('group').hidden = false;
      el('history').scrollTop = el('history').scrollHeight;
    } catch (e) { el('status').textContent = e.message; }
  }
  el('read').onclick = read;
  el('forget').onclick = () => location.reload();
  el('send').onclick = async () => {
    const text = el('reply').value.trim();
    if (!text) return;
    if (pending?.text !== text) pending = {text, opKey:crypto.randomUUID()};
    el('send').disabled = true;
    try {
      await api(group, pending);
      pending = null;
      el('reply').value = '';
      await read();
    } catch (e) { el('status').textContent = e.message; }
    finally { el('send').disabled = false; }
  };
})();
