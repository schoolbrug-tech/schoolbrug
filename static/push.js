(async () => {
  if (!('serviceWorker' in navigator) || !window.isSecureContext) return;
  const registration = await navigator.serviceWorker.register('/service-worker.js');
  const enable = document.querySelector('#push-enable');
  const disable = document.querySelector('#push-disable');
  const test = document.querySelector('#push-test');
  const status = document.querySelector('#push-status');
  if (!enable || !('PushManager' in window)) return;
  const csrf = document.querySelector('[name=csrfmiddlewaretoken]').value;
  const send = async (url, data) => {
    const response = await fetch(url, {method: 'POST', headers: {'Content-Type':'application/json', 'X-CSRFToken':csrf}, body:JSON.stringify(data)});
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.error || 'Registratie mislukt. Schakel eerdere meldingen uit of probeer opnieuw.');
    return result;
  };
  enable.onclick = async () => {
    try {
      // Request permission directly from the tap, before any network await (Safari/iOS).
      if (await Notification.requestPermission() !== 'granted') throw new Error('Meldingen zijn niet toegestaan in deze browser.');
      const config = await (await fetch('/berichten/push/config/')).json();
      if (!config.publicKey) throw new Error('De schoolbeheerder moet pushmeldingen nog instellen.');
      const raw = config.publicKey.replace(/-/g,'+').replace(/_/g,'/');
      const key = Uint8Array.from(atob(raw + '='.repeat((4-raw.length%4)%4)), c=>c.charCodeAt(0));
      const subscription = await registration.pushManager.subscribe({userVisibleOnly:true, applicationServerKey:key});
      await send('/berichten/push/registreren/', subscription.toJSON());
      status.textContent = 'Meldingen zijn ingeschakeld op dit apparaat.';
    } catch (error) {status.textContent = error.message;}
  };
  disable.onclick = async () => {
    try {
      const subscription = await registration.pushManager.getSubscription();
      if (subscription) {await send('/berichten/push/stoppen/', subscription.toJSON()); await subscription.unsubscribe();}
      status.textContent = 'Meldingen zijn uitgeschakeld.';
    } catch(error) {status.textContent = error.message;}
  };
  if (test) test.onclick = async () => {
    test.disabled = true;
    try {
      const subscription = await registration.pushManager.getSubscription();
      if (!subscription) throw new Error('Schakel meldingen eerst in op dit apparaat.');
      const result = await send('/berichten/push/test/', {endpoint: subscription.endpoint});
      status.textContent = result.message;
    } catch (error) {status.textContent = error.message;}
    finally {test.disabled = false;}
  };
})().catch(() => {});
