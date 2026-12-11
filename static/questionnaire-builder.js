'use strict';
document.addEventListener('DOMContentLoaded', () => {
  const add = document.getElementById('add-question');
  const total = document.getElementById('id_questions-TOTAL_FORMS');
  const list = document.getElementById('question-list');
  const template = document.getElementById('empty-question');
  if (!add || !total || !list || !template) return;
  const update = () => { add.disabled = Number(total.value) >= 20; };
  add.addEventListener('click', () => {
    const number = Number(total.value);
    if (number >= 20) return;
    const fragment = document.createElement('template');
    fragment.innerHTML = template.innerHTML.replaceAll('__prefix__', String(number));
    const field = fragment.content.querySelector('input[type="text"]');
    list.append(fragment.content);
    total.value = String(number + 1);
    update();
    if (field) field.focus();
  });
  update();
});
