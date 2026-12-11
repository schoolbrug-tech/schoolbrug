(() => {
  const button = document.querySelector('#pwa-install');
  const status = document.querySelector('#pwa-install-status');
  const help = document.querySelector('#pwa-install-help');
  if (!button || !status || !help) return;
  let deferredPrompt = null;
  let installationCompleted = false;
  const standalone = () => window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  const showInstalled = () => {
    installationCompleted = true;
    deferredPrompt = null;
    button.hidden = true;
    help.hidden = true;
    status.textContent = 'SchoolBrug is als app geopend of de installatie is afgerond. Je kunt verder met SchoolBrug openen.';
  };
  const chooseDevice = device => {
    document.querySelectorAll('[data-install-help]').forEach(section => {
      section.hidden = section.dataset.installHelp !== device;
    });
    document.querySelectorAll('[data-install-device]').forEach(choice => {
      choice.setAttribute('aria-pressed', String(choice.dataset.installDevice === device));
    });
  };
  document.querySelectorAll('[data-install-device]').forEach(choice => {
    choice.addEventListener('click', () => chooseDevice(choice.dataset.installDevice));
  });
  const ios = /iPad|iPhone|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  chooseDevice(ios ? 'ios' : /Android/.test(navigator.userAgent) ? 'android' : 'desktop');
  if (standalone()) showInstalled();
  window.addEventListener('beforeinstallprompt', event => {
    if (standalone()) return;
    event.preventDefault();
    deferredPrompt = event;
    button.hidden = false;
    status.textContent = 'Je telefoon of browser kan SchoolBrug installeren. Tik op de knop en bevestig.';
  });
  button.addEventListener('click', async () => {
    if (!deferredPrompt) return;
    const prompt = deferredPrompt;
    deferredPrompt = null;
    button.hidden = true;
    try {
      // Only a real tap opens the browser's own prompt; never claim installation before confirmation.
      await prompt.prompt();
      const choice = await prompt.userChoice;
      if (installationCompleted || standalone()) return showInstalled();
      status.textContent = choice.outcome === 'accepted'
        ? 'Je hebt bevestigd. Je telefoon rondt de installatie af. Open SchoolBrug daarna via het nieuwe icoon.'
        : 'Je hebt de installatie overgeslagen. Je kunt SchoolBrug ook gewoon in de browser gebruiken.';
    } catch (_) {
      status.textContent = 'De installatievraag kon niet worden geopend. Gebruik de stappen hieronder.';
    }
  });
  window.addEventListener('appinstalled', showInstalled);
})();
