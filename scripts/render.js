const { chromium } = require('playwright');
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1456, height: 816 } });
  await p.goto('file://' + process.argv[2]); await p.waitForTimeout(400);
  await p.pdf({ path: process.argv[3], width: '1456px', height: '816px', printBackground: true });
  const over = await p.evaluate(() => [...document.querySelectorAll('.sl')].map(s => { const f = s.querySelector('.ft').getBoundingClientRect().top - s.getBoundingClientRect().top; const last = [...s.querySelectorAll('.bd > *')].pop().getBoundingClientRect().bottom - s.getBoundingClientRect().top; return {footerTop: Math.round(f), contentBottom: Math.round(last)}; }));
  console.log(JSON.stringify(over)); await b.close();
})();
