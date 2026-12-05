'use strict';
// Same longest-match algorithm and Russian starter rules as the desktop app.
function transliterate(text, rules) {
  const maxLength = Math.max(...Object.keys(rules).map(key => key.length));
  let result = '', offset = 0;
  while (offset < text.length) {
    let matched = false;
    for (let length = Math.min(maxLength, text.length - offset); length > 0; length--) {
      const source = text.slice(offset, offset + length);
      let target = rules[source.toLowerCase()];
      if (target === undefined) continue;
      if (source !== source.toLowerCase() && source === source.toUpperCase()) target = target.toUpperCase();
      else if (source[0] !== source[0].toLowerCase()) target = target[0].toUpperCase() + target.slice(1);
      result += target;
      offset += length;
      matched = true;
      break;
    }
    if (!matched) result += text[offset++];
  }
  return result;
}
const input = document.getElementById('latin');
const output = document.getElementById('cyrillic');
const update = () => { output.textContent = transliterate(input.value, window.LETTERX_RULES); };
input.addEventListener('input', update);
document.querySelectorAll('[data-example]').forEach(button => {
  button.addEventListener('click', () => { input.value = button.dataset.example; update(); input.focus(); });
});
update();
