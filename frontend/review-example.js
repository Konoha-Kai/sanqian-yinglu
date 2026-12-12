// A report made from shared measurements has no replay or screenshot dependencies.
(() => {
  const round = rounds[0];
  if (!round.example) return;
  const demo = round.example, tracks = round.tracks;
  const el = id => document.getElementById(id);
  const panel = el('samples');
  video.remove();
  panel.hidden = false;
  el('intro').textContent = '本例仅含脱敏读数与复核记录。点击事件、曲线或博弈树，检查原片对应时刻。';
  document.querySelector('a[href="#replay"]').textContent = '读数和重点出招';
  document.querySelector('#timeline p').textContent = '横条覆盖需要连看的动作过程，短刻度定位复核时刻。点击标记可查看判定依据。';
  el('show-colors').checked = false;
  el('health-help').textContent =
    '纵轴为可见填充比例。抖动可能来自遮挡和震屏。点击曲线可定位到原始读数。';
  el('raw-results').textContent = '逐帧读数 CSV';
  document.body.classList.add('example');
  const heading = append(panel, 'strong', '', 'time');
  const slider = append(panel, 'input', '');
  slider.type = 'range';
  slider.min = 0;
  slider.max = tracks.times.length - 1;
  slider.setAttribute('aria-label', '原片采样点');
  const hp = append(panel, 'p', '');
  const digit = append(panel, 'p', '');
  append(panel, 'small', '九格图标的彩色像素占比 · 颜色变化仅提供线索');
  const meters = append(panel, 'div', '', 'meters');
  const cells = demo.slots.map(name => {
    const cell = append(meters, 'div', '');
    append(cell, 'small', name);
    return append(cell, 'strong', '');
  });
  const links = append(panel, 'nav', '');
  for (const [label, url] of [['提词页', 'reader.html'], ['字幕', 'captions.srt'], ['推演明细', 'decision.json'], ['自检', 'mask-check.json']]) {
    append(links, 'a', label).href = url;
  }
  function display(i) {
    slider.value = i;
    heading.textContent = '原片 ' + tracks.times[i].toFixed(3) + ' s';
    const row = demo.rows[i];
    hp.textContent = '可见血条　红方 ' + row[0] + ' / 337　蓝方 ' + row[1] + ' / 331 列';
    digit.textContent = '蓝方一技能 · ' + (row[2] ? '匹配到 ' + row[2] : '未匹配 12、15、17');
    cells.forEach((cell, j) => {cell.textContent = (row[3 + j] * 100).toFixed(1) + '%';});
    detail.hidden = true;
  }
  slider.oninput = () => display(Number(slider.value));
  window.showSample = time => {
    const index = tracks.times.reduce((best, t, i) =>
      Math.abs(t - time) < Math.abs(tracks.times[best] - time) ? i : best, 0);
    display(index);
  };
  const tree = el('game-tree');
  const decision = demo.decision;
  const box = append(tree, 'section', '', 'calculation');
  append(box, 'h2', '如果只算第一次接触');
  for (const choice of decision.choices) {
    append(box, 'p', choice.move + '　' + choice.responses.map(x => x.reply + ' ' + x.utility).join(' ／ ') + '　→ 最低 ' + choice.floor);
  }
  append(box, 'strong', '按最坏结果选　' + decision.recommendation);
  append(box, 'p', decision.note, 'muted');

})();
