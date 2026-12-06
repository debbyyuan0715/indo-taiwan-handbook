// Simple IDR -> TWD calculator. The user types the rate; the site never hard-codes an exchange rate.
document.querySelectorAll('.calc[data-calc="idr-twd"]').forEach(function (box) {
  var idr = box.querySelector('[name=idr]'), rate = box.querySelector('[name=rate]'), out = box.querySelector('output');
  function run() {
    var a = parseFloat(String(idr.value).replace(/[,._\s]/g, '')), r = parseFloat(rate.value);
    if (!isFinite(a) || !isFinite(r) || r <= 0) { out.textContent = '請輸入印尼盾金額與匯率'; return; }
    out.textContent = 'Rp ' + a.toLocaleString('en-US') + ' ≈ NT$ ' + Math.round(a * r).toLocaleString('en-US');
  }
  idr.addEventListener('input', run); rate.addEventListener('input', run);
});
