let lastFeedTop = null;

async function tap(uid) {
  await fetch('/api/tap/' + uid, { method: 'POST' });
  await refresh(true);
}

function render(s, animate) {
  document.getElementById('count').textContent = s.count;

  const tiles = document.getElementById('tiles');
  tiles.innerHTML = s.present.length ? '' :
    '<div class="empty">Nobody\'s in. Tap a badge to sign someone in.</div>';
  s.present.forEach(p => {
    const d = document.createElement('div');
    d.className = 'tile on';
    d.innerHTML = '<span class="dot"></span><span class="nm">' + p.name + '</span>' +
                  '<div class="since">since ' + p.since + '</div>';
    tiles.appendChild(d);
  });

  const badges = document.getElementById('badges');
  badges.innerHTML = '';
  s.badges.forEach(b => {
    const el = document.createElement('button');
    el.className = 'badge' + (b.present ? ' in' : '');
    el.innerHTML = '<span class="st"></span>' + b.name;
    el.onclick = () => tap(b.uid);
    badges.appendChild(el);
  });

  const feed = document.getElementById('feed');
  feed.innerHTML = '';
  s.feed.forEach((f, i) => {
    const li = document.createElement('li');
    if (animate && i === 0) {
      const key = f.name + f.direction + f.source + f.time;
      if (key !== lastFeedTop) li.className = 'flash';
    }
    const automatic = f.source === 'AUTO';
    const label = automatic ? 'AUTO OUT' : f.direction;
    const tagClass = automatic ? 'AUTO' : f.direction;
    
    li.innerHTML =
      '<span class="tag ' + tagClass + '">' + label + '</span>' +
      '<span class="who">' + f.name + '</span>' +
      '<span class="t">' + f.time + '</span>';
    feed.appendChild(li);
  });
  if (s.feed[0]) lastFeedTop = s.feed[0].name + s.feed[0].direction + s.feed[0].source + s.feed[0].time;
}

async function refresh(animate) {
  const s = await (await fetch('/api/state')).json();
  render(s, animate);
}

refresh(false);
setInterval(() => refresh(false), 4000);   // keep a projector view in sync
