document.querySelectorAll('input[type="password"]').forEach((input) => {
  const field = document.createElement('span');
  field.className = 'password-field';
  input.before(field);
  field.append(input);
  const button = document.createElement('button');
  button.type = 'button'; button.className = 'password-toggle';
  const eye = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  eye.setAttribute('viewBox', '0 0 24 24');
  eye.setAttribute('class', 'icon'); eye.setAttribute('aria-hidden', 'true');
  eye.innerHTML = '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/><path class="eye-slash" d="m3 3 18 18" hidden/>';
  button.append(eye); button.setAttribute('aria-pressed', 'false');
  button.setAttribute('aria-label', 'Dit wachtwoord tonen');
  button.title = 'Wachtwoord tonen';
  button.addEventListener('click', () => {
    const show = input.type === 'password'; input.type = show ? 'text' : 'password';
    eye.querySelector('.eye-slash').toggleAttribute('hidden', !show);
    button.setAttribute('aria-pressed', String(show));
    button.setAttribute('aria-label', show ? 'Dit wachtwoord verbergen' : 'Dit wachtwoord tonen');
    button.title = show ? 'Wachtwoord verbergen' : 'Wachtwoord tonen';
  });
  field.append(button);
});
