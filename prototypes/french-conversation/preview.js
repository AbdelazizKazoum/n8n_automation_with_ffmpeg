/* Reusable still layout and illustrative word-highlighting preview. No audio timing is inferred. */
(() => {
  const {config, script, scene} = window.previewData;
  const design = config.caption_design;
  const $ = id => document.getElementById(id);
  const [x, y, right, bottom] = design.panel_bounds_xyxy;
  Object.assign($('panel').style, {left: `${x}px`, top: `${y}px`, width: `${right-x}px`, height: `${bottom-y}px`});
  const [tx, ty, tr] = design.text_bounds_xyxy;
  Object.assign($('content').style, {left: `${tx-x}px`, top: `${ty-y-8}px`, width: `${tr-tx}px`});
  $('french').style.fontSize = `${design.french_font_px}px`;
  $('english').style.fontSize = `${design.english_font_px}px`;
  $('frame').style.setProperty('--highlight-bg', design.highlight.background);
  $('frame').style.setProperty('--highlight-fg', design.highlight.foreground);
  $('scene').src = scene;
  $('level').textContent = script.level;
  $('topic').textContent = config.topic_label;
  if (new URLSearchParams(location.search).has('export')) document.body.classList.add('export');
  function resize() {
    const scale = $('viewport').clientWidth / config.canvas.width;
    $('frame').style.transform = `scale(${scale})`;
    $('viewport').style.height = `${config.canvas.height * scale}px`;
  }
  new ResizeObserver(resize).observe($('viewport'));
  resize();

  const measure = document.createElement('canvas').getContext('2d');
  function lineCount(text, language) {
    const style = getComputedStyle($(language));
    measure.font = `${style.fontWeight} ${style.fontSize} ${style.fontFamily}`;
    let lines = 1, width = 0;
    const max = tr-tx;
    for (const word of text.trim().split(/\s+/u)) {
      const size = measure.measureText(word).width;
      if (size > max) throw new Error(`Caption word exceeds available width: ${word}`);
      const addition = size + (width ? measure.measureText(' ').width : 0);
      if (width + addition > max) { lines++; width = size; }
      else width += addition;
    }
    return lines;
  }
  // Combine adjacent matched chunks only when BOTH languages remain readable.
  function pagesFor(turn) {
    if (!turn.fr_chunks?.length || turn.fr_chunks.length !== turn.en_chunks?.length) {
      throw new Error(`Turn ${turn.id} needs matching nonempty French/English caption chunks.`);
    }
    const pages = [];
    let current = {fr: '', en: '', chunks: []};
    turn.fr_chunks.forEach((fr, i) => {
      const en = turn.en_chunks[i];
      const candidate = {fr: [current.fr, fr].filter(Boolean).join(' '), en: [current.en, en].filter(Boolean).join(' '), chunks: [...current.chunks, {fr, en}]};
      // Keep the writer's phrase boundaries instead of wrapping across sentences.
      if (candidate.chunks.reduce((sum, chunk) => sum + lineCount(chunk.fr, 'french'), 0) <= design.max_lines_per_language && candidate.chunks.reduce((sum, chunk) => sum + lineCount(chunk.en, 'english'), 0) <= design.max_lines_per_language) {
        current = candidate;
      } else {
        if (current.fr) pages.push(current);
        if (lineCount(fr, 'french') > design.max_lines_per_language || lineCount(en, 'english') > design.max_lines_per_language) {
          throw new Error(`Turn ${turn.id}: split the matched caption chunk; do not shrink the font.`);
        }
        current = {fr, en, chunks: [{fr, en}]};
      }
    });
    if (current.fr) pages.push(current);
    return pages;
  }
  const pages = script.turns.map(pagesFor);
  let turnIndex = script.turns.findIndex(turn => turn.id === design.preview_turn);
  if (turnIndex < 0) turnIndex = 0;
  let pageIndex = 0, timer = null;
  function stop() { clearInterval(timer); timer = null; $('play').textContent = 'Preview word highlighting'; }
  function highlight(index) {
    const words = [...$('french').querySelectorAll('.word')];
    if (!Number.isInteger(index) || index < -1 || index >= words.length) throw new Error('Invalid visible-caption word index.');
    words.forEach((word, i) => word.classList.toggle('active', i === index));
  }
  function draw(wordIndex = -1) {
    const turn = script.turns[turnIndex];
    const caption = pages[turnIndex][pageIndex];
    $('speaker').textContent = config.characters.find(character => character.id === turn.speaker).label_fr;
    $('french').replaceChildren();
    $('english').replaceChildren();
    caption.chunks.forEach(chunk => {
      const phrase = document.createElement('span');
      phrase.className = 'phrase';
      chunk.fr.split(/\s+/u).forEach((word, index) => {
        if (index) phrase.append(document.createTextNode(' '));
        const span = document.createElement('span');
        span.className = 'word'; span.textContent = word;
        phrase.append(span);
      });
      $('french').append(phrase);
      const translation = document.createElement('span');
      translation.className = 'phrase'; translation.textContent = chunk.en;
      $('english').append(translation);
    });
    highlight(wordIndex);
    $('status').textContent = `Turn ${turn.id} · phrase ${pageIndex+1}/${pages[turnIndex].length} · illustrative timing`;
  }
  function selectTurn(index, selectedPage = 0, word = -1) {
    if (!Number.isInteger(index) || !pages[index] || !Number.isInteger(selectedPage) || !pages[index][selectedPage]) throw new Error('Invalid turn or caption page.');
    stop(); turnIndex = index; pageIndex = selectedPage;
    $('turn').value = String(index);
    $('chunk').replaceChildren(...pages[index].map((caption, i) => new Option(caption.fr, String(i))));
    $('chunk').value = String(selectedPage);
    draw(word);
  }
  script.turns.forEach((turn, i) => $('turn').add(new Option(`${turn.id}. ${turn.speaker} — ${turn.fr}`, String(i))));
  $('turn').onchange = () => selectTurn(Number($('turn').value));
  $('chunk').onchange = () => selectTurn(turnIndex, Number($('chunk').value));
  $('play').onclick = () => {
    if (timer !== null) { stop(); return; }
    let index = 0;
    highlight(index);
    $('play').textContent = 'Pause highlighting';
    timer = setInterval(() => {
      const words = [...$('french').querySelectorAll('.word')];
      do { index++; } while (index < words.length && !/[\p{L}\p{N}]/u.test(words[index].textContent));
      if (index >= words.length) { highlight(-1); stop(); return; }
      highlight(index);
    }, 430);
  };
  function reset() { selectTurn(script.turns.findIndex(turn => turn.id === design.preview_turn), 0, design.preview_word_index); }
  $('reset').onclick = reset;
  window.captionPreview = {pages, selectTurn, highlight, reset};
  reset();
})();
