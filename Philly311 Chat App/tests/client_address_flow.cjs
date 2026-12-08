// Run with Node.js: exercises the actual app handlers with a minimal DOM and mocked APIs.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../static/app.js'), 'utf8');

function fixture() {
  const nodes = new Map();
  function node() {
    return { children: [], style: {}, value: '', hidden: false, handlers: {},
      classList: { remove() {} }, setAttribute(name, value) { this[name] = value; }, getAttribute(name) { return this[name] ?? null; },
      append(...items) { this.children.push(...items); },
      replaceChildren(...items) { this.children = items; },
      addEventListener(name, handler) { this.handlers[name] = handler; },
      querySelectorAll() { return []; }, focus() {}, scrollIntoView() {}, close() {},
    };
  }
  const document = { createElement: node, querySelectorAll: () => [],
    querySelector(selector) { if (!nodes.has(selector)) nodes.set(selector, node()); return nodes.get(selector); } };
  const context = vm.createContext({ document, window: { matchMedia: () => ({ matches: false }) },
    crypto: { randomUUID: () => 'test-visit' }, AbortController, AbortSignal,
    requestAnimationFrame() {}, fetch: async () => ({ json: async () => ({}) }),
    calls: [], answers: [], failLocation: false,
  });
  vm.runInContext(source, context);
  vm.runInContext(`
    actualRenderAnswer = renderAnswer;
    renderAnswer = data => { answers.push(data); return null; };
    api = async (route, body) => {
      calls.push({ route, body });
      if (route === '/api/address') return { candidates: [{ token: 'candidate-token', label: '1400 JOHN F KENNEDY BLVD, PHILADELPHIA, PA' }] };
      if (route === '/api/location') {
        if (failLocation) throw new Error('Temporary location failure');
        return { token: 'confirmed-token', label: 'PUBLIC TEST ADDRESS', collection: { status: 'ok', attributes: { collday: 'WED' } } };
      }
      if (body.message === 'How do I report a pothole?') return { topic: 'pothole' };
      const topic = body.corrected_topic || (/police|policial/.test(body.message) ? 'police'
        : /sanitation/.test(body.message) ? 'sanitation'
        : /closures|cierres/.test(body.message) ? 'closures'
        : /future/.test(body.message) ? 'future_location_topic' : 'collection');
      return body.token ? { topic, facts: [{ value: topic === 'collection' ? 'Wednesday' : topic + ' result' }] }
        : { topic, needs_address: true };
    };
  `, context);
  return { context, run: code => vm.runInContext(code, context), click: selector => document.querySelector(selector).handlers.click() };
}

(async () => {
  let f = fixture();
  await f.run(`sendQuestion('When is my trash pickup?', { corrected_topic: 'collection' })`);
  assert.equal(f.context.calls.length, 1);
  await f.run(`confirmAddress({ token: 'candidate-token' })`);
  assert.equal(f.context.calls.length, 3);
  assert.equal(f.context.calls[2].body.message, 'When is my trash pickup?');
  assert.equal(f.context.calls[2].body.token, 'confirmed-token');
  assert.equal(f.context.calls[2].body.corrected_topic, 'collection');
  assert.equal(f.context.answers[1].facts[0].value, 'Wednesday');
  assert.equal(f.run(`$('#messages').children.filter(item => item.className === 'message user-message').length`), 1);
  await f.run(`confirmAddress({ token: 'another-candidate' })`);
  assert.equal(f.context.calls.filter(c => c.route === '/api/chat').length, 2, 'Continuation happens once');

  f = fixture();
  await f.run(`sendQuestion('When is my trash pickup?')`);
  await f.run(`failLocation = true; confirmAddress({ token: 'candidate' })`);
  assert.equal(f.context.answers.length, 1, 'Failed confirmation does not resume');
  await f.run(`failLocation = false; confirmAddress({ token: 'candidate' })`);
  assert.equal(f.context.answers.length, 2, 'Successful retry resumes the question');

  f = fixture();
  await f.run(`sendQuestion('When is my trash pickup?')`);
  await f.run(`sendQuestion('How do I report a pothole?')`);
  await f.run(`confirmAddress({ token: 'candidate' })`);
  assert.equal(f.context.calls.filter(c => c.route === '/api/chat').length, 2, 'New topic replaces the pending question');

  for (const button of ['#new-chat', '#clear-visit']) {
    f = fixture();
    await f.run(`sendQuestion('When is my trash pickup?')`);
    f.click(button);
    await f.run(`confirmAddress({ token: 'candidate' })`);
    assert.equal(f.context.calls.filter(c => c.route === '/api/chat').length, 1, `${button} clears the pending question`);
  }

  f = fixture();
  await f.run(`confirmAddress({ token: 'candidate' })`);
  assert.equal(f.context.answers.length, 0, 'Address-only lookup does not invent a question');

  f = fixture();
  f.run(`originalApi = api; api = (route, body) => route === '/api/chat' && !body.token
    ? new Promise(resolve => { finishQuestion = resolve; }) : originalApi(route, body);
    inFlight = sendQuestion('When is my trash pickup?');`);
  await f.run(`confirmAddress({ token: 'candidate' })`);
  f.run(`finishQuestion({ topic: 'collection', needs_address: true })`);
  await f.run('inFlight');
  assert.equal(f.context.answers.at(-1).facts[0].value, 'Wednesday', 'Confirmation during a pending chat request still resumes');

  for (const [question, topic, language] of [
    ['When is my trash pickup?', 'collection', 'en'],
    ['What is my sanitation district?', 'sanitation', 'en'],
    ['What is my police district?', 'police', 'en'],
    ['Road closures tomorrow including sidewalks', 'closures', 'en'],
    ['A future location question', 'future_location_topic', 'en'],
    ['¿Cuál es mi distrito policial?', 'police', 'es'],
    ['¿Hay cierres de calles?', 'closures', 'es'],
  ]) {
    f = fixture();
    f.context.testQuestion = question; f.context.testLanguage = language;
    await f.run(`state.language = testLanguage; sendQuestion(testQuestion, { include_sidewalks: true, closure_start: '2026-11-28', closure_end: '2026-11-29' })`);
    await f.run(`confirmAddress({ token: 'candidate' })`);
    const resumed = f.context.calls.at(-1).body;
    assert.equal(resumed.message, question);
    assert.equal(resumed.previous, topic, 'Recognized topic context survives address entry');
    assert.equal(resumed.language, language);
    assert.equal(resumed.include_sidewalks, true);
    assert.equal(resumed.closure_start, '2026-11-28');
    assert.equal(resumed.closure_end, '2026-11-29');
    assert.equal(f.context.answers.at(-1).topic, topic);
    assert.equal(f.run('state.pendingQuestion'), null);
  }

  f = fixture();
  await f.run(`sendQuestion('What is my police district?')`);
  await f.run(`sendQuestion('Road closures tomorrow')`);
  await f.run(`confirmAddress({ token: 'candidate' })`);
  assert.equal(f.context.answers.at(-1).topic, 'closures', 'Most recent address-dependent question continues');

  f = fixture();
  await f.run(`sendQuestion('What is my police district?')`);
  await f.run(`sendQuestion('How do I report a pothole?')`);
  f.run(`actualRenderAnswer(answers[0]).children[1].children.find(n => n.className === 'address-action').handlers.click()`);
  await f.run(`confirmAddress({ token: 'candidate' })`);
  assert.equal(f.context.answers.at(-1).topic, 'police', 'An older answer’s Add address button resumes that answer’s question');

  f = fixture();
  await f.run(`sendQuestion('When is my trash day?')`);
  f.click('#chat-minimize');
  assert.equal(f.run(`$('#chat-widget').hidden`), true);
  assert.equal(f.run(`$('#chat-launcher')['aria-expanded']`), 'false');
  assert.ok(f.run('state.pendingQuestion'), 'Minimizing preserves the pending conversation');
  f.click('#chat-launcher');
  assert.equal(f.run(`$('#chat-widget').hidden`), false);
  assert.equal(f.run(`$('#chat-launcher')['aria-expanded']`), 'true');

  f.click('#location-open');
  assert.equal(f.run(`$('#location-panel').open`), true);
  await f.run(`confirmAddress({ token: 'candidate' })`);
  assert.equal(f.run(`$('#location-panel').open`), false, 'Confirmation collapses the form and resumes the chat');
  assert.equal(f.context.answers.at(-1).facts[0].value, 'Wednesday');

  f.click('#location-open');
  f.click('#clear-visit');
  assert.equal(f.run(`$('#location-panel').open`), false);
  assert.equal(f.run('state.location'), null);
  assert.equal(f.run('state.pendingQuestion'), null);
  f = fixture();
  await f.run(`sendQuestion('When is my trash pickup?'); $('#question').value = 'Unsent draft';`);
  f.click('#chat-expand');
  assert.equal(f.run(`$('#chat-widget').getAttribute('data-expanded')`), 'true');
  assert.equal(f.run(`$('#chat-expand').getAttribute('aria-pressed')`), 'true');
  assert.equal(f.run(`$('#site-preview').inert`), true);
  assert.equal(f.run(`$('#question').value`), 'Unsent draft');
  assert.ok(f.run('state.pendingQuestion'));
  f.click('#chat-expand');
  assert.equal(f.run(`$('#chat-widget').getAttribute('data-expanded')`), 'false');
  assert.equal(f.run(`$('#site-preview').inert`), false);
  assert.equal(f.context.answers.length, 1);

  f.click('#chat-expand');
  f.run(`$('#chat-widget').handlers.keydown({ key: 'Escape', preventDefault() {} })`);
  assert.equal(f.run(`$('#chat-widget').getAttribute('data-expanded')`), 'false');
  f.click('#chat-expand');
  f.click('#chat-minimize');
  f.click('#chat-launcher');
  assert.equal(f.run(`$('#chat-widget').getAttribute('data-expanded')`), 'false');
  assert.equal(f.run(`$('#site-preview').inert`), false);
  assert.ok(f.run('state.pendingQuestion'));

  f.run(`state.language = 'es'; window.chatDisplay.updateLabel()`);
  assert.equal(f.run(`$('#chat-expand').getAttribute('aria-label')`), 'Ampliar chat a pantalla completa');
  f.click('#chat-expand');
  assert.equal(f.run(`$('#chat-expand').getAttribute('aria-label')`), 'Volver al chat compacto');
  f = fixture();
  for (const text of ['1400 John F Kennedy Blvd', 'My address is 1400 John F Kennedy Blvd', 'I live at 1400 John F Kennedy Blvd', 'Mi dirección es 1400 John F Kennedy Blvd']) {
    f.context.addressText = text;
    assert.equal(f.run('typedChatAddress(addressText)'), '1400 John F Kennedy Blvd');
  }
  f.run(`state.pendingQuestion = { question: 'When is my trash day?' }`);
  for (const text of ['215-686-8686', '12345678', 'DEMO-1001', '311 is closed', '2 abandoned cars on my block', '3 trash bags on the curb']) {
    f.context.addressText = text;
    assert.equal(f.run('typedChatAddress(addressText)'), null, text);
  }

  for (const question of ['When is my trash day?', 'What is my police district?', 'What is my sanitation district?', 'Road closures tomorrow']) {
    f = fixture(); f.context.pendingText = question;
    await f.run('sendQuestion(pendingText)');
    await f.run(`sendQuestion('1400 John F Kennedy Blvd')`);
    assert.equal(f.context.calls[1].route, '/api/address');
    assert.equal(f.run('state.location'), null, 'Typing an address never automatically confirms it');
    assert.equal(f.run('state.pendingQuestion.question'), question);
    await f.run(`$('#messages').children.at(-1).children[0].children.find(n => n.className === 'match-button').handlers.click()`);
    assert.equal(f.context.calls.at(-1).body.message, question);
    assert.equal(f.context.calls.at(-1).body.token, 'confirmed-token');
    assert.equal(f.run('state.pendingQuestion'), null);
  }

  f = fixture();
  await f.run(`sendQuestion('My address is 1400 John F Kennedy Blvd')`);
  await f.run(`$('#messages').children.at(-1).children[0].children.find(n => n.className === 'match-button').handlers.click()`);
  assert.equal(f.context.calls.filter(c => c.route === '/api/chat').length, 0, 'Address-first input is not sent to topic matching');
  assert.equal(f.run('state.location.token'), 'confirmed-token');

  f = fixture();
  await f.run(`sendQuestion('When is my trash day?')`);
  await f.run(`originalApi = api; api = (route, body) => route === '/api/address' ? Promise.reject(new Error('No matching address')) : originalApi(route, body); sendQuestion('1400 John F Kennedy Blvd')`);
  assert.ok(f.run('state.pendingQuestion'));
  assert.equal(f.run(`$('#question').value`), '1400 John F Kennedy Blvd');
  assert.equal(f.run(`$('#messages').children.at(-1).children[0].children[0].textContent`), 'No matching address');
  await f.run(`api = originalApi; sendQuestion('1400 John F Kennedy Blvd')`);
  await f.run(`failLocation = true; chatChoice = $('#messages').children.at(-1).children[0].children.find(n => n.className === 'match-button'); chatChoice.handlers.click()`);
  assert.equal(f.run('chatChoice.disabled'), false);
  assert.ok(f.run('state.pendingQuestion'));
  await f.run('failLocation = false; chatChoice.handlers.click()');
  assert.equal(f.context.answers.at(-1).facts[0].value, 'Wednesday');

  f = fixture();
  await f.run(`sendQuestion('1400 John F Kennedy Blvd')`);
  f.run(`oldChoice = $('#messages').children.at(-1).children[0].children.find(n => n.className === 'match-button')`);
  await f.run(`sendQuestion('123 Main St')`);
  await f.run('oldChoice.handlers.click()');
  assert.equal(f.context.calls.filter(c => c.route === '/api/location').length, 0, 'Superseded matches cannot select the wrong address');

  f = fixture();
  f.run(`originalApi = api; api = (route, body) => route === '/api/address' ? new Promise(resolve => { finishAddress = resolve; }) : originalApi(route, body); lookup = sendQuestion('1400 John F Kennedy Blvd')`);
  f.click('#clear-visit');
  f.run(`finishAddress({ candidates: [{ token: 'old', label: 'Old address' }] })`);
  await f.run('lookup');
  assert.equal(f.run(`$('#messages').children.length`), 0, 'A delayed address response cannot restore cleared chat');
  f = fixture();
  await f.run(`originalApi = api; api = async (route, body) => route === '/api/chat' && !body.corrected_topic ? { topic: 'clarification', clarification_choices: [{id:'streetlight',label:'Street light'}, {id:'traffic_signal',label:'Traffic signal'}] } : originalApi(route, body); sendQuestion('The light is broken')`);
  assert.equal(f.run('state.pendingClarification.question'), 'The light is broken');
  await f.run(`sendQuestion('2')`);
  assert.equal(f.context.calls.at(-1).body.message, 'The light is broken');
  assert.equal(f.context.calls.at(-1).body.corrected_topic, 'traffic_signal');
  assert.equal(f.run('state.pendingClarification'), null);

  f = fixture();
  await f.run(`originalApi = api; api = async (route, body) => route === '/api/chat' && !body.corrected_topic ? { topic: 'clarification', clarification_choices: [{id:'collection',label:'Collection day'}] } : originalApi(route, body); sendQuestion('I have a trash question', {closure_start:'2026-12-07'})`);
  await f.run(`chooseClarification('collection', 'Collection day')`);
  await f.run(`confirmAddress({token:'candidate'})`);
  assert.equal(f.context.calls.at(-1).body.corrected_topic, 'collection');
  assert.equal(f.context.calls.at(-1).body.closure_start, '2026-12-07');
  assert.equal(f.context.answers.at(-1).facts[0].value, 'Wednesday');

  f = fixture();
  f.run(`state.pendingClarification = {question:'Old question', options:{},choices:[{id:'streetlight',label:'Street light'}]}`);
  f.click('#clear-visit');
  await f.run(`chooseClarification('streetlight','Street light')`);
  assert.equal(f.context.calls.length,0);

  f = fixture();
  f.run(`state.pendingClarification = {question:'Old question',options:{},choices:[{id:'streetlight',label:'Street light'}]}`);
  await f.run(`sendQuestion('How do I report a pothole?')`);
  assert.equal(f.context.calls[0].body.corrected_topic,undefined);
  assert.equal(f.run('state.pendingClarification'),null);

  f = fixture();
  f.run(`state.pendingClarification = {question:'The light is broken',options:{},choices:[{id:'traffic_signal',label:'Traffic signal'}]}; card = actualRenderAnswer({topic:'clarification',title:'Choose',paragraphs:[],sources:[],user_question:'The light is broken',clarification_choices:state.pendingClarification.choices}); choiceButton = card.children.find(n => n.className === 'answer-card').children.find(n => n.className === 'suggestions').children[0]`);
  await f.run(`choiceButton.handlers.click()`);
  assert.equal(f.context.calls[0].body.corrected_topic,'traffic_signal');

  // Older clarification cards remain usable after a choice and unrelated turns.
  f = fixture();
  f.run(`oldData = {topic:'clarification',title:'Choose',paragraphs:[],sources:[],user_question:'The light is broken',request_options:{previous:'welcome',closure_start:'2026-12-07'},clarification_choices:[{id:'household_light',label:'A light inside a home'},{id:'streetlight',label:'Street light'}]}; oldCard = actualRenderAnswer(oldData); oldButtons = oldCard.children.find(n => n.className === 'answer-card').children.find(n => n.className === 'suggestions').children; state.pendingClarification = null`);
  await f.run(`oldButtons[0].handlers.click()`);
  await f.run(`sendQuestion('How do I report a pothole?')`);
  await f.run(`oldButtons[1].handlers.click()`);
  assert.equal(f.context.calls.at(-1).body.message,'The light is broken');
  assert.equal(f.context.calls.at(-1).body.corrected_topic,'streetlight');
  assert.equal(f.context.calls.at(-1).body.previous,'welcome');
  assert.equal(f.context.calls.at(-1).body.closure_start,'2026-12-07');
  assert.equal(f.run('state.previous'),'streetlight');
  assert.equal(f.run('state.pendingQuestion.topic'),'streetlight');

  // Reselecting an older address-based choice resumes that original branch.
  await f.run(`oldData.clarification_choices.push({id:'collection',label:'Collection day'}); chooseClarification('collection','Collection day',{question:oldData.user_question,options:oldData.request_options,choices:oldData.clarification_choices})`);
  await f.run(`confirmAddress({token:'candidate'})`);
  assert.equal(f.context.calls.at(-1).body.corrected_topic,'collection');
  assert.equal(f.context.calls.at(-1).body.message,'The light is broken');
  assert.equal(f.context.answers.at(-1).facts[0].value,'Wednesday');

  // Busy requests cannot add duplicate selections; reset conversations reject old cards.
  f.run('state.busy = true; beforeBusy = calls.length');
  await f.run('oldButtons[1].handlers.click()');
  assert.equal(f.run('calls.length'),f.run('beforeBusy'));
  f.run('state.busy = false');
  f.click('#new-chat');
  await f.run('oldButtons[1].handlers.click()');
  assert.equal(f.run('calls.length'),f.run('beforeBusy'));
  f.click('#clear-visit');
  await f.run('oldButtons[0].handlers.click()');
  assert.equal(f.run('calls.length'),f.run('beforeBusy'));

  console.log('Client checks passed (39 scenarios, including revisiting earlier choices, clarification buttons, typed choices, and typed addresses, confirmation, continuation, failures, stale matches, and clearing).');
})().catch(error => { console.error(error); process.exitCode = 1; });
