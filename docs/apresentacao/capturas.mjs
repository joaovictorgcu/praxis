// Capturas reais do Praxis para a apresentacao (motor de prazos e geracao de pecas).
// Mesma tecnica de docs/prototipos/shots.mjs: Chrome headless + DevTools Protocol (Node 22+).
// Uso: chrome --headless=new --remote-debugging-port=9223 ; node shots-minha-parte.mjs <pasta-de-saida>
import { writeFileSync } from 'node:fs';

const CDP = 'http://127.0.0.1:9223';
const BASE = 'http://localhost:8080';
const OUT = process.argv[2] || '.';
const LARGURA = 1280;
const ESCALA = 2;
const PUBLICO = '0001234-56.2026.8.17.0001';
const SIGILOSO = '0007654-32.2026.8.17.0002';

const alvos = await (await fetch(`${CDP}/json`)).json();
const pagina = alvos.find(t => t.type === 'page') || (await (await fetch(`${CDP}/json/new?about:blank`, { method: 'PUT' })).json());
const ws = new WebSocket(pagina.webSocketDebuggerUrl);
await new Promise(r => ws.onopen = r);

let id = 0;
const pendentes = new Map();
ws.onmessage = ev => {
  const m = JSON.parse(ev.data);
  if (m.id && pendentes.has(m.id)) { pendentes.get(m.id)(m); pendentes.delete(m.id); }
};
const enviar = (method, params = {}) => new Promise(res => { const i = ++id; pendentes.set(i, res); ws.send(JSON.stringify({ id: i, method, params })); });
const pausa = ms => new Promise(r => setTimeout(r, ms));
const js = async expr => {
  const r = await enviar('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
  if (r.result?.exceptionDetails) throw new Error('JS: ' + JSON.stringify(r.result.exceptionDetails.exception?.description || r.result.exceptionDetails.text));
  return r.result?.result?.value;
};
const esperarCarga = async () => { for (let i = 0; i < 150; i++) { try { if (await js('document.readyState') === 'complete') return; } catch (e) { /* navegando */ } await pausa(100); } };
const ir = async url => { await enviar('Page.navigate', { url: BASE + url }); await pausa(500); await esperarCarga(); await pausa(350); };
const aposEnvio = async () => { await pausa(900); await esperarCarga(); await pausa(400); };

await enviar('Page.enable');
await enviar('Emulation.setDeviceMetricsOverride', { width: LARGURA, height: 900, deviceScaleFactor: ESCALA, mobile: false });

/** Pagina do topo ate alturaMax (ou recorte entre dois seletores). */
async function foto(nome, { de = null, ate = null, alturaMax = 1500, margem = 14 } = {}) {
  const total = await js('document.documentElement.scrollHeight');
  await enviar('Emulation.setDeviceMetricsOverride', { width: LARGURA, height: total, deviceScaleFactor: ESCALA, mobile: false });
  await pausa(300);
  const topo = s => js(`(() => { const e = document.querySelector(${JSON.stringify(s)}); if (!e) return -1; return e.getBoundingClientRect().top + window.scrollY; })()`);
  const base = s => js(`(() => { const e = document.querySelector(${JSON.stringify(s)}); if (!e) return -1; return e.getBoundingClientRect().bottom + window.scrollY; })()`);
  let y = 0;
  let fim = Math.min(total, alturaMax);
  if (de) { const t = await topo(de); if (t < 0) throw new Error(`${nome}: nao achei ${de}`); y = Math.max(0, t - margem); fim = Math.min(total, y + alturaMax); }
  if (ate) { const b = await base(ate); if (b < 0) throw new Error(`${nome}: nao achei ${ate}`); fim = Math.min(total, b + margem); }
  const altura = Math.round(fim - y);
  const r = await enviar('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true, clip: { x: 0, y: Math.round(y), width: LARGURA, height: altura, scale: 1 } });
  writeFileSync(`${OUT}/${nome}.png`, Buffer.from(r.result.data, 'base64'));
  console.log('ok', nome, `${LARGURA}x${altura} @${ESCALA}x`);
  await enviar('Emulation.setDeviceMetricsOverride', { width: LARGURA, height: 900, deviceScaleFactor: ESCALA, mobile: false });
}

/** Preenche campos (name -> valor) do primeiro form que casa com o seletor; opcionalmente envia. */
async function preencher(seletorForm, campos, { enviarForm = false } = {}) {
  const ok = await js(`(() => {
    const f = document.querySelector(${JSON.stringify(seletorForm)});
    if (!f) return 'form nao encontrado: ' + ${JSON.stringify(seletorForm)};
    const campos = ${JSON.stringify(campos)};
    for (const [nome, valor] of Object.entries(campos)) {
      const el = f.querySelector('[name="' + nome + '"]');
      if (!el) return 'campo nao encontrado: ' + nome;
      if (el.type === 'checkbox') { el.checked = !!valor; } else { el.value = valor; }
      el.dispatchEvent(new Event('input', { bubbles: true }));
      el.dispatchEvent(new Event('change', { bubbles: true }));
    }
    ${enviarForm ? 'f.submit();' : ''}
    return 'ok';
  })()`);
  if (ok !== 'ok') throw new Error(ok);
  if (enviarForm) await aposEnvio();
}

async function entrar(usuario, senha) {
  await ir('/login');
  await preencher('form[action="/login"]', { email: usuario, senha }, { enviarForm: true });
  const onde = await js('location.pathname');
  if (onde === '/login') throw new Error('login recusado: ' + usuario);
}
async function sair() {
  await js(`(() => { const f = document.querySelector('form[action="/sair"]'); if (f) f.submit(); return true; })()`);
  await aposEnvio();
}

// ---------------------------------------------------------------- Ana (advogada, OAB PE12345)
await entrar('ana.souza@praxis.adv.br', 'praxis123');

// 1. Painel do dia
await ir('/painel');
await foto('01-painel-agenda', { alturaMax: 1180 });

// 2. Abrir prazo pela ficha do processo: 15 dias uteis da intimacao de 27/11/2026 (cai no recesso)
await ir('/painel/processos/' + PUBLICO);
const formPrazo = `form[action="/painel/processos/${PUBLICO}/prazos"]`;
await preencher(formPrazo, { descricao: 'Contestação', intimacao: '2026-11-27', quantidadeDias: '15', regime: 'DIAS_UTEIS', fatal: true });
await js(`document.querySelector(${JSON.stringify(formPrazo)}).closest('section').id = 'cartao-abrir-prazo'; true`);
await foto('02-abrir-prazo-formulario', { de: '#cartao-abrir-prazo', ate: '#cartao-abrir-prazo' });
await preencher(formPrazo, {}, { enviarForm: true });
await foto('03-prazo-aberto-mensagem', { alturaMax: 430 });
const prazoId = await js(`Math.max(...[...document.querySelectorAll('a[href^="/painel/prazos/"]')].map(a => parseInt(a.getAttribute('href').split('/').pop(), 10)).filter(n => !isNaN(n)))`);
console.log('prazo', prazoId);

// 3. Ciclo de vida na ficha do prazo: suspender, retomar, dilatar
await ir('/painel/prazos/' + prazoId);
await foto('04-ficha-prazo-aberto', { alturaMax: 1250 });
await preencher(`form[action="/painel/prazos/${prazoId}/suspender"]`, { inicio: '2026-12-01', motivo: 'Convenção das partes (CPC art. 313, II)' }, { enviarForm: true });
await foto('05-prazo-suspenso', { alturaMax: 760 });
await preencher(`form[action="/painel/prazos/${prazoId}/retomar"]`, { retomada: '2026-12-02' }, { enviarForm: true });
await preencher(`form[action="/painel/prazos/${prazoId}/dilatar"]`, { dias: '2', fundamento: 'Decisão de 02/12/2026 (CPC art. 139, VI)' }, { enviarForm: true });
await foto('06-ficha-prazo-trilha', { alturaMax: 2200 });

// 4. Varredura com data simulada
await ir('/painel');
await preencher('form[action="/painel/varredura"].linha', { hoje: '2026-12-11' }, { enviarForm: true });
await foto('07-varredura-alertas', { alturaMax: 1250 });

// 5. Geracao: formulario da peticao inicial com os campos que o gerador declara
await ir('/painel/documentos?processo=' + PUBLICO);
const formGerar = 'form[action="/painel/documentos"][method="post"]';
await preencher(formGerar, {
  tipo: 'PETICAO_INICIAL',
  campo_fatos: 'A ré deixou de pagar três parcelas do contrato de empreitada firmado em 10/03/2026.',
  campo_fundamentos: 'Art. 475 do Código Civil: a parte lesada pelo inadimplemento pode exigir o cumprimento.',
  campo_valorCausa: 'R$ 50.000,00',
  campo_pedidoPrincipal: 'a condenação da ré ao pagamento de R$ 50.000,00',
});
await js(`document.querySelector(${JSON.stringify(formGerar)}).closest('section').id = 'cartao-gerar'; true`);
await foto('08-gerar-peca-formulario', { de: '#cartao-gerar', ate: '#cartao-gerar' });
await preencher(formGerar, {}, { enviarForm: true });
await foto('09-peca-gerada', { alturaMax: 1650 });
const docId = await js(`(() => { const m = document.body.innerText.match(/Peça #(\\d+) gerada/); return m ? parseInt(m[1], 10) : -1; })()`);
console.log('documento', docId);

// 6. Texto versionado: editar, regenerar, comparar
await ir('/painel/documentos/' + docId);
await js(`(() => { const t = document.querySelector('textarea[name="conteudo"]'); t.value = t.value + '\\n\\nRequer a concessão de tutela de urgência.'; return true; })()`);
await preencher(`form[action="/painel/documentos/${docId}/editar"]`, { resumo: 'Acrescenta o pedido de tutela de urgência' }, { enviarForm: true });
await preencher(`form[action="/painel/documentos/${docId}/regenerar"]`, { campo_valorCausa: 'R$ 80.000,00' }, { enviarForm: true });
await js(`(() => { const h = [...document.querySelectorAll('h2')].find(e => e.textContent.includes('Versões do Texto')); h.closest('section').id = 'cartao-versoes'; const r = [...document.querySelectorAll('h2')].find(e => e.textContent.includes('Regenerar')); if (r) r.closest('section').id = 'cartao-regenerar'; return true; })()`);
await foto('10-versoes-do-texto', { de: '#cartao-versoes', ate: '#cartao-versoes' });
await foto('11-regenerar-campos', { de: '#cartao-regenerar', ate: '#cartao-regenerar' });
await ir(`/painel/documentos/${docId}/comparar?de=1&para=3`);
await js(`(() => { const h = [...document.querySelectorAll('h2')].find(e => e.textContent.includes('Comparação')); h.closest('section').id = 'cartao-comparacao'; return true; })()`);
await foto('12-comparacao-versoes', { de: '#cartao-comparacao', ate: '#cartao-comparacao' });

// 7. Peca por modelo cadastrado: campos vem dos marcadores
await ir('/painel/documentos?processo=' + PUBLICO);
await preencher(formGerar, { codigoModelo: 'COBRANCA_ALUGUEL' });
await pausa(200);
await preencher(formGerar, { campo_enderecoImovel: 'Rua da Aurora, 120, Boa Vista', campo_valorDivida: 'R$ 12.500,00' });
await js(`document.querySelector(${JSON.stringify(formGerar)}).closest('section').id = 'cartao-gerar'; true`);
await foto('13-gerar-por-modelo', { de: '#cartao-gerar', ate: '#cartao-gerar' });

// 8. Segredo de justica: Ana nao tem acesso aos autos do processo do Bruno
await ir('/painel/documentos?processo=' + SIGILOSO);
await preencher(formGerar, { tipo: 'PROCURACAO' }, { enviarForm: true });
await foto('14-sigilo-geracao-negada', { alturaMax: 520 });
await ir('/painel/processos/' + SIGILOSO);
await foto('15-processo-sigiloso', { alturaMax: 640 });
await sair();

// ---------------------------------------------------------------- Chefe (admin)
await entrar('admin@praxis.adv.br', '123');
await ir('/painel/auditoria');
await foto('16-auditoria-geracao-negada', { alturaMax: 760 });
await ir('/painel/modelos');
await foto('17-modelos', { alturaMax: 1250 });
await sair();

ws.close();
console.log('fim');
