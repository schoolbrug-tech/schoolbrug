document.querySelectorAll('input[type="password"]').forEach((input) => {
  const button = document.createElement('button');
  button.type = 'button'; button.className = 'btn btn-quiet password-toggle';
  button.textContent = 'Tonen'; button.setAttribute('aria-pressed', 'false');
  button.setAttribute('aria-label', 'Dit wachtwoord tonen');
  button.addEventListener('click', () => {
    const show = input.type === 'password'; input.type = show ? 'text' : 'password';
    button.textContent = show ? 'Verbergen' : 'Tonen';
    button.setAttribute('aria-pressed', String(show));
    button.setAttribute('aria-label', show ? 'Dit wachtwoord verbergen' : 'Dit wachtwoord tonen');
  });
  input.after(button);
});
