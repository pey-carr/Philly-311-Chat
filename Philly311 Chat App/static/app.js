'use strict';
const $ = (selector) => document.querySelector(selector);
const state = { location: null, previous: null, pendingQuestion: null, pendingClarification: null, conversation: 0, busy: false, addressBusy: false, addressSearchId: 0, language: 'en', clientId: crypto.randomUUID(), generation: 0, requests: new AbortController() };
const days = { MON: 'Monday', TUE: 'Tuesday', WED: 'Wednesday', THU: 'Thursday', FRI: 'Friday', SAT: 'Saturday', SUN: 'Sunday' };

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

async function api(path, body) {
  if (path === '/api/chat') body = { ...body, client_id: state.clientId };
  const response = await fetch(path, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    signal: AbortSignal.any([AbortSignal.timeout(95000), state.requests.signal]),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || 'Something went wrong. Please try again.');
  return data;
}

function status(message, error = false) {
  $('#address-status').textContent = message;
  $('#address-status').className = `status${error ? ' error' : ''}`;
}

function scrollChat(answer = null) {
  requestAnimationFrame(() => {
    if (answer) {
      answer.scrollIntoView({ block: 'start', behavior: 'smooth' });
      return;
    }
    const container = $('#conversation-scroll');
    container.scrollTop = container.scrollHeight;
    if (window.matchMedia('(max-width:650px)').matches) $('#messages').lastElementChild?.scrollIntoView({ block: 'start', behavior: 'smooth' });
  });
}

function focusAddress() {
  setChatOpen(true);
  $('#location-panel').open = true;
  $('#address').scrollIntoView({ block: 'center', behavior: 'smooth' });
  $('#address').focus({ preventScroll: true });
}

function setAddressBusy(busy) {
  state.addressBusy = busy;
  $('#address-submit').disabled = busy;
  $('#address').disabled = busy;
  $('#address-submit').textContent = busy ? 'Looking up…' : 'Find my address →';
}

$('#address-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  if (state.addressBusy) return;
  const generation = state.generation;
  const searchId = ++state.addressSearchId;
  setAddressBusy(true);
  $('#address-matches').replaceChildren();
  status('Checking the U.S. Census address service…');
  try {
    const data = await api('/api/address', { address: $('#address').value.trim() });
    if (generation !== state.generation) return;
    status('Is this the address you meant? Confirm a match below.');
    for (const candidate of data.candidates) {
      const button = el('button', 'match-button');
      button.type = 'button';
      button.append(el('strong', '', candidate.label), el('span', '', 'Use this address →'));
      button.addEventListener('click', () => confirmAddress(candidate, { searchId, generation }));
      $('#address-matches').append(button);
    }
  } catch (error) { if (generation === state.generation) status(error.message, true); }
  finally { if (generation === state.generation) setAddressBusy(false); }
});

async function confirmAddress(candidate, context = null) {
  if (state.addressBusy) return;
  if (context && (context.generation !== state.generation || context.searchId !== state.addressSearchId)) {
    if (context.feedback) context.feedback.textContent = state.language === 'es' ? 'Estos resultados ya no están activos. Escriba la dirección de nuevo.' : 'These matches are no longer active. Enter the address again.';
    return;
  }
  const generation = state.generation;
  const feedback = (message, error = false) => { status(message, error); if (context?.feedback) context.feedback.textContent = message; };
  const buttons = [...$('#address-matches').querySelectorAll('button'), ...(context?.buttons || [])];
  setAddressBusy(true);
  buttons.forEach(button => { button.disabled = true; });
  feedback(state.language === 'es' ? 'Consultando las zonas de servicio publicadas…' : 'Finding your service areas in the City’s published maps…');
  try {
    const location = await api('/api/location', { token: candidate.token });
    if (generation !== state.generation) return;
    state.location = location;
    $('#address-matches').replaceChildren();
    $('#address-form').hidden = true;
    $('#selected-location').hidden = false;
    $('#location-label').textContent = location.label;
    $('#location-summary').replaceChildren();
    const collection = location.collection;
    const day = collection.status === 'ok' && days[String(collection.attributes.collday || '').trim().toUpperCase()];
    if (day) $('#location-summary').append(el('small', '', `Published collection day: ${day}`));
    else $('#location-summary').append(el('small', '', 'Collection day could not be verified. Use the official City lookup.'));
    status('Address selected for this visit.');
    if (context?.feedback) context.feedback.textContent = state.language === 'es' ? `Dirección seleccionada: ${location.label}` : `Address selected: ${location.label}`;
    $('#location-panel').open = false;
    if ($('#messages').children.length) {
      $('#messages').append(el('p', 'system-note', 'Location updated. Earlier answers keep their original address; new answers use your selected address.'));
      scrollChat();
    }
    await resumePendingQuestion();
  } catch (error) {
    if (generation !== state.generation) return;
    feedback(error.message, true);
    buttons.forEach(button => { button.disabled = false; });
  } finally { if (generation === state.generation) setAddressBusy(false); }
}

$('#remove-address').addEventListener('click', () => {
  state.location = null;
  $('#selected-location').hidden = true;
  $('#address-form').hidden = false;
  $('#address').value = '';
  $('#address-matches').replaceChildren();
  status('Active address removed. Earlier answers may still show it; use New chat to clear them.');
  focusAddress();
});

function typedChatAddress(message) {
  const prefix = /^(?:my (?:street )?address is|my address[: ]|i live at|i am at|mi direcci[oó]n(?: es|:)?|vivo en)\s*/i;
  const explicit = prefix.test(message.trim());
  const value = message.trim().replace(prefix, '').replace(/[.!?]+$/, '').trim();
  if (value.length < 5 || value.length > 180 || !/^\d{1,6}[a-z]?(?:-\d{1,6})?\s+\p{L}/iu.test(value) || !/^[\p{L}\d\s.,#'’/\-]+$/u.test(value)) return null;
  // Keep case numbers, phone numbers, and descriptions of incidents in normal chat.
  if (/\b(trash|garbage|recycling|pickup|pothole|weeks?|months?|days?|case|ticket|report|someone|somebody|need|help|cars?|vehicles?|trucks?|bags?|people|911|fire|bleeding|shooting)\b/i.test(value)) return null;
  if (/^\d+\s+(?:is|are|was|were|will|can|does)\b/i.test(value)) return null;
  const streetType = /\b(street|st|road|rd|avenue|ave|boulevard|blvd|lane|ln|drive|dr|court|ct|way|place|pl|terrace|ter|pike|parkway|pkwy|circle|cir|square|sq|highway|hwy)\b/i.test(value);
  return streetType || explicit || state.pendingQuestion ? value : null;
}

async function searchAddressInChat(address, originalMessage) {
  if (state.busy || state.addressBusy) { $('#chat-status').textContent = state.language === 'es' ? 'Espere a que termine la consulta de dirección actual.' : 'Please wait for the current address lookup to finish.'; return; }
  const generation = state.generation;
  const searchId = ++state.addressSearchId;
  state.busy = true; setAddressBusy(true);
  $('#send').disabled = true; $('#new-chat').disabled = true; $('#welcome').hidden = true;
  const user = el('article', 'message user-message'); user.append(el('div', 'user-bubble', originalMessage)); $('#messages').append(user);
  $('#question').value = ''; $('#question').style.height = 'auto';
  $('#chat-status').textContent = '';
  $('#address').value = address; $('#address-matches').replaceChildren();
  const article = el('article', 'message assistant-message'); const card = el('div', 'answer-card');
  const feedback = el('p', ''); feedback.setAttribute('role', 'status');
  feedback.textContent = state.language === 'es' ? 'Buscando la dirección con el servicio del Censo…' : 'Checking the address with the U.S. Census address service…';
  card.append(feedback); article.append(card); $('#messages').append(article); scrollChat(article);
  try {
    const data = await api('/api/address', { address });
    if (generation !== state.generation) return;
    feedback.textContent = state.language === 'es' ? '¿Es esta su dirección? Confirme una coincidencia para continuar.' : 'Is this your address? Confirm a match to continue.';
    const buttons = [];
    for (const candidate of data.candidates) {
      const button = el('button', 'match-button'); button.type = 'button';
      button.append(el('strong', '', candidate.label), el('span', '', state.language === 'es' ? 'Usar esta dirección →' : 'Use this address →'));
      button.addEventListener('click', () => confirmAddress(candidate, { generation, searchId, feedback, buttons }));
      buttons.push(button); card.append(button);
    }
    card.append(el('p', 'privacy-note', state.language === 'es' ? '¿No es su dirección? Escríbala de nuevo o use Su ubicación. No se selecciona nada hasta que lo confirme.' : 'Not your address? Type it again or use Your location. Nothing is selected until you confirm.'));
  } catch (error) {
    if (generation !== state.generation) return;
    feedback.textContent = error.message; $('#question').value = originalMessage;
  } finally {
    if (generation === state.generation) {
      state.busy = false; setAddressBusy(false); $('#send').disabled = false; $('#new-chat').disabled = false;
      scrollChat(article); $('#question').focus({ preventScroll: true });
    }
  }
}

function localTime(value) {
  if (!value) return 'Not supplied by the source';
  return new Intl.DateTimeFormat('en-US', {
    timeZone: 'America/New_York', dateStyle: 'medium', timeStyle: 'short',
  }).format(new Date(value)) + ' (Philadelphia time)';
}

function renderClosures(data, card, article, locationToken) {
  const updates = data.closures;
  const controls = el('form', 'closure-controls');
  const first = el('input'); first.type = 'date'; first.value = updates.date_start; first.required = true;
  const last = el('input'); last.type = 'date'; last.value = updates.date_end; last.required = true;
  for (const [text, input] of [['From', first], ['Through', last]]) {
    const label = el('label', 'closure-date', text);
    label.append(input); controls.append(label);
  }
  const sidewalk = el('input'); sidewalk.type = 'checkbox'; sidewalk.checked = updates.include_sidewalks;
  const sidewalkLabel = el('label', 'closure-checkbox');
  sidewalkLabel.append(sidewalk, document.createTextNode('Include sidewalk closures'));
  const refresh = el('button', 'closure-refresh', '↻ Refresh updates'); refresh.type = 'submit';
  const feedback = el('p', 'closure-feedback'); feedback.setAttribute('role', 'status');
  controls.append(sidewalkLabel, refresh);
  controls.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (locationToken !== state.location?.token) {
      feedback.textContent = 'Your selected location changed. Ask about closures again to search your current address.';
      return;
    }
    const query = { message: 'Road closures near my selected address', token: locationToken,
      closure_start: first.value, closure_end: last.value, include_sidewalks: sidewalk.checked, language: state.language };
    refresh.disabled = true; refresh.textContent = 'Checking City data…';
    feedback.textContent = 'Requesting the latest published records…';
    try {
      const updated = await api('/api/chat', query);
      if (!article.isConnected) return;
      if (locationToken !== state.location?.token) {
        feedback.textContent = 'Your location changed during this search. Ask again to use your current address.';
        return;
      }
      updated.user_question = query.message;
      renderAnswer(updated, article, locationToken);
    } catch (error) {
      feedback.textContent = `${error.message} Previous results below have not been refreshed.`;
    } finally {
      refresh.disabled = false; refresh.textContent = '↻ Refresh updates';
    }
  });
  const freshness = el('div', 'closure-freshness');
  freshness.append(el('p', '', `Checked: ${localTime(updates.checked_at)}`),
    el('p', '', `Source last edited: ${localTime(updates.source_updated_at)}`),
    el('p', '', `Search: ${updates.date_start} through ${updates.date_end} · within ¼ mile (straight-line distance)`));
  card.append(controls, feedback, freshness);
  if (updates.source_updated_at && Date.now() - Date.parse(updates.source_updated_at) > 86400000) {
    card.append(el('p', 'closure-notice', 'The source edit time is more than 24 hours old. These records may not reflect recent changes.'));
  }
  if (updates.truncated) card.append(el('p', 'closure-notice', 'The feed returned more records than this search can load. Counts and results are partial; check the official map.'));
  if (updates.street_names_unavailable) card.append(el('p', 'closure-notice', 'Street-name lookup is unavailable. Segment identifiers are shown instead; check permit details or the official map.'));
  function recordCard(record, incomplete = false) {
    const item = el('section', 'closure-record');
    item.append(el('div', 'closure-kind', record.closure_type), el('h3', '', record.streets.join('; ')));
    item.append(el('p', '', record.purpose));
    item.append(el('p', 'closure-schedule', `Permit dates: ${localTime(record.starts_at)} → ${localTime(record.ends_at)}`));
    item.append(el('p', 'closure-detail', `Permit ${record.permit_number} · ${record.permit_type} · Published status: ${record.published_status}`));
    if (incomplete) item.append(el('p', 'closure-notice', 'Dates are incomplete or inconsistent. Applicability to your search dates is unverified.'));
    if (record.permit_url) {
      const url = new URL(record.permit_url);
      if (url.protocol === 'https:' && url.hostname === 'stsweb.phila.gov') {
        const link = el('a', 'closure-permit', 'View official permit ↗');
        link.href = url.href; link.target = '_blank'; link.rel = 'noopener noreferrer'; item.append(link);
      }
    }
    return item;
  }
  for (const record of updates.records || []) card.append(recordCard(record));
  if (updates.undated?.length) {
    card.append(el('h3', 'closure-undated-title', `Other nearby records with unverified dates (${updates.undated_count}; showing up to 5)`));
    for (const record of updates.undated) card.append(recordCard(record, true));
  }
}

function renderAnswer(data, existingArticle = null, locationToken = state.location?.token) {
  const article = el('article', 'message assistant-message');
  const heading = el('div', 'answer-header');
  heading.append(el('span', 'mini-mark', '311'), el('span', '', 'PHILLY 311 CHAT'));
  const card = el('div', 'answer-card');
  const evidence = el('details', 'answer-evidence');
  evidence.append(el('summary', '', state.language === 'es' ? 'Información de esta respuesta' : 'About this answer'));
  const labels = {
    prepared_faq: ['PREPARED FAQ', 'PREGUNTA FRECUENTE PREPARADA'],
    location_snapshot: ['ADDRESS LOOKUP SNAPSHOT', 'RESULTADO DE CONSULTA DE DIRECCIÓN'],
    current_data_query: ['PUBLISHED DATA · FETCHED ON REQUEST', 'DATOS PUBLICADOS · CONSULTADOS AHORA'],
    official_referral: ['OFFICIAL AGENCY REFERRAL', 'ENLACE A AGENCIA OFICIAL'],
  };
  const label = labels[data.answer_type] || ['CONVERSATION GUIDANCE', 'ORIENTACIÓN DE LA CONVERSACIÓN'];
  evidence.append(el('p', 'answer-kind', label[state.language === 'es' ? 1 : 0]));
  if (data.reviewed) {
    evidence.append(el('p', 'review-date', `${state.language === 'es' ? 'Contenido revisado' : 'Content reviewed'}: ${data.reviewed}`));
    if (Date.now() - Date.parse(data.reviewed + 'T00:00:00Z') > 30 * 86400000) card.append(el('p', 'closure-notice', state.language === 'es' ? 'La revisión del contenido tiene más de 30 días. Confirme los detalles en el sitio oficial.' : 'This content review is more than 30 days old. Confirm details with the official source.'));
  }
  if (data.data_updated && Date.now() - Date.parse(data.data_updated + 'T00:00:00Z') > 90 * 86400000) card.append(el('p', 'closure-notice', state.language === 'es' ? 'Los datos publicados tienen más de 90 días desde su última edición. Verifique el resultado con la agencia.' : 'The published data was last edited more than 90 days ago. Verify the result with the responsible agency.'));
  if (data.referral) card.append(el('p', 'referral-label', `OFFICIAL WEBSITE REFERRAL · ${data.referral.agency}`));
  card.append(el('h2', '', data.title));
  if (data.location) card.append(el('p', 'answer-location', `⌖ ${data.location}`));
  if (data.facts?.length) {
    const facts = el('div', 'facts');
    for (const fact of data.facts) {
      const block = el('div', 'fact');
      block.append(el('small', '', fact.label), el('strong', '', fact.value));
      facts.append(block);
    }
    card.append(facts);
  }
  for (const paragraph of data.paragraphs || []) card.append(el('p', '', paragraph));
  if (data.clarification_choices) {
    const generation = state.generation;
    const conversation = state.conversation;
    // Each answer keeps its own original question and options so residents can
    // revisit this choice after later answers have changed the active context.
    const clarification = { question: data.user_question, options: { ...data.request_options }, choices: data.clarification_choices };
    const choices = el('div', 'suggestions');
    data.clarification_choices.forEach((choice, index) => {
      const button = el('button', 'tool-button', `${index + 1}. ${choice.label}`);
      button.type = 'button';
      button.addEventListener('click', () => {
        if (generation === state.generation && conversation === state.conversation) return chooseClarification(choice.id, choice.label, clarification);
      });
      choices.append(button);
    });
    card.append(choices);
  }
  if (data.closures) renderClosures(data, card, existingArticle || article, locationToken);
  if (data.referral && new URL(data.referral.url).protocol === 'https:') {
    const referral = el('a', 'referral-link', `${data.referral.label} ↗`);
    referral.href = data.referral.url;
    referral.target = '_blank';
    referral.rel = 'noopener noreferrer';
    card.append(referral);
  }
  if (data.needs_address) {
    const action = el('button', 'address-action', 'Add an address →');
    action.type = 'button';
    action.addEventListener('click', () => {
      // An older answer's button explicitly selects that question to continue.
      if (data.user_question && !state.busy) state.pendingQuestion = {
        question: data.user_question, topic: data.topic, options: { ...data.request_options },
      };
      focusAddress();
    });
    card.append(action);
  }
  if (data.sources?.length) {
    const sources = el('div', 'answer-sources');
    sources.append(el('span', '', state.language === 'es' ? 'Fuentes oficiales' : 'Official sources'));
    for (const source of data.sources) {
      // URLs come from our server, with an additional protocol check here.
      const url = new URL(source.url);
      if (url.protocol !== 'https:') continue;
      const link = el('a', '', `${source.title} ↗`);
      link.href = url.href;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      sources.append(link);
    }
    card.append(sources);
  }
  if (data.data_updated) evidence.append(el('p', 'data-date', `Boundary data last edited: ${data.data_updated}. Retrieved during this address lookup.`));
  card.append(evidence);
  if (window.assistantTools) {
    const options = el('details', 'answer-options');
    options.append(el('summary', '', state.language === 'es' ? 'Comentarios y más opciones' : 'Feedback & more options'));
    window.assistantTools.addAnswerTools(data, options);
    card.append(options);
  }
  article.append(heading, card);
  if (data.suggestions?.length) {
    const suggestions = el('div', 'suggestions');
    for (const question of data.suggestions) {
      const button = el('button', '', question);
      button.type = 'button';
      button.addEventListener('click', () => sendQuestion(question));
      suggestions.append(button);
    }
    article.append(suggestions);
  }
  if (existingArticle) {
    // Keep the same article node so future refreshes and focus remain local to this result.
    existingArticle.replaceChildren(...article.childNodes);
    existingArticle.querySelector('.closure-refresh')?.focus({ preventScroll: true });
  } else $('#messages').append(article);
  window.assistantTools?.translateInterface(existingArticle || article);
  return existingArticle || article;
}

async function resumePendingQuestion() {
  if (!state.pendingQuestion || !state.location || state.busy) return;
  const pending = state.pendingQuestion;
  state.pendingQuestion = null;
  await sendQuestion(pending.question, { ...pending.options, previous: pending.topic }, true);
}

async function chooseClarification(topic, label, pending = state.pendingClarification) {
  if (!pending?.question || state.busy || !pending.choices.some(choice => choice.id === topic)) return;
  state.pendingClarification = null;
  const user = el('article', 'message user-message');
  user.append(el('div', 'user-bubble', label)); $('#messages').append(user);
  return sendQuestion(pending.question, { ...pending.options, corrected_topic: topic }, true);
}

async function sendQuestion(question, options = {}, continuation = false) {
  if (state.busy || !question.trim()) return;
  if (!continuation && !options.corrected_topic && state.pendingClarification) {
    const choices = state.pendingClarification.choices;
    const value = question.trim().toLocaleLowerCase();
    const choice = choices.find((item, index) => value === String(index + 1) || value === item.label.toLocaleLowerCase());
    if (choice) return chooseClarification(choice.id, question);
    state.pendingClarification = null;
  }
  const address = !continuation && !options.corrected_topic && typedChatAddress(question);
  if (address) return searchAddressInChat(address, question);
  state.pendingQuestion = null;
  state.busy = true;
  const generation = state.generation;
  $('#send').disabled = true;
  $('#new-chat').disabled = true;
  $('#welcome').hidden = true;
  if (!continuation) {
    const user = el('article', 'message user-message');
    user.append(el('div', 'user-bubble', question));
    $('#messages').append(user);
  }
  $('#question').value = '';
  $('#question').style.height = 'auto';
  $('#chat-status').textContent = 'Finding your next step…';
  $('#chat-status').className = 'chat-status pending';
  scrollChat();
  let renderedAnswer = null;
  try {
    const locationToken = state.location?.token;
    const requestOptions = { previous: state.previous, ...options };
    const result = await api('/api/chat', { message: question, token: locationToken, language: state.language, ...requestOptions });
    if (generation !== state.generation) return;
    result.user_question = question; // Browser memory only; needed for user-initiated corrections.
    result.request_options = { ...requestOptions };
    if (result.topic !== 'clarification') state.previous = result.topic;
    state.pendingClarification = result.clarification_choices ? { question, options: { ...options }, choices: result.clarification_choices } : null;
    // Follow the server's location requirement for any topic, including future ones.
    if (result.needs_address && !locationToken) state.pendingQuestion = { question, topic: result.topic, options: { ...options } };
    renderedAnswer = renderAnswer(result, null, locationToken);
    $('#chat-status').textContent = '';
  } catch (error) {
    if (generation !== state.generation) return;
    $('#chat-status').textContent = error.message;
    $('#chat-status').className = 'chat-status error';
    // Keep the question available so a failed request is easy to retry.
    $('#question').value = question;
  } finally {
    if (generation !== state.generation) return;
    state.busy = false;
    $('#send').disabled = false;
    $('#new-chat').disabled = false;
    $('#chat-status').classList.remove('pending');
    scrollChat(renderedAnswer);
    $('#question').focus({ preventScroll: true });
  }
  await resumePendingQuestion();
}

$('#chat-form').addEventListener('submit', (event) => { event.preventDefault(); sendQuestion($('#question').value.trim()); });
$('#question').addEventListener('keydown', (event) => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) { event.preventDefault(); $('#chat-form').requestSubmit(); }
});
$('#clear-visit').addEventListener('click', () => {
  state.generation += 1; state.requests.abort(); state.requests = new AbortController();
  state.location = null; state.previous = null; state.pendingQuestion = null; state.pendingClarification = null; state.busy = false; state.addressBusy = false;
  $('#location-panel').open = false;
  window.photoPrivacy?.close(); window.assistantTools?.reset();
  document.querySelector('#tools-dialog')?.close();
  $('#messages').replaceChildren(); $('#welcome').hidden = false;
  $('#address').value = ''; setAddressBusy(false); $('#address-form').hidden = false;
  $('#selected-location').hidden = true; $('#location-label').textContent = ''; $('#location-summary').replaceChildren(); $('#address-matches').replaceChildren();
  $('#question').value = ''; $('#question').style.height = 'auto'; $('#send').disabled = false; $('#new-chat').disabled = false;
  $('#chat-status').className = 'chat-status'; $('#chat-status').textContent = state.language === 'es' ? 'Se borraron los datos de esta visita.' : 'Your visit has been cleared.';
  status(''); window.assistantTools?.translateInterface(); $('#question').focus();
});
$('#question').addEventListener('input', () => { $('#question').style.height = 'auto'; $('#question').style.height = `${Math.min($('#question').scrollHeight, 135)}px`; });
document.querySelectorAll('[data-question]').forEach((button) => button.addEventListener('click', () => sendQuestion(button.dataset.question)));
$('#new-chat').addEventListener('click', () => {
  if (state.busy) return;
  state.conversation += 1;
  state.previous = null;
  state.pendingQuestion = null;
  state.pendingClarification = null;
  window.assistantTools?.reset();
  $('#messages').replaceChildren();
  $('#welcome').hidden = false;
  $('#chat-status').textContent = '';
  $('#question').value = '';
  $('#question').style.height = 'auto';
  $('#conversation-scroll').scrollTop = 0;
  $('#question').focus({ preventScroll: true });
});
$('#about-open').addEventListener('click', () => $('#about-dialog').showModal());
$('#about-close').addEventListener('click', () => $('#about-dialog').close());
$('#about-dialog').addEventListener('close', () => $('#question').focus({ preventScroll: true }));
$('#about-dialog').addEventListener('click', (event) => { if (event.target === $('#about-dialog')) { const r = $('#about-dialog').getBoundingClientRect(); if (event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom) $('#about-dialog').close(); } });
fetch('/api/health').then((r) => r.json()).then((health) => { if (health.local_search) $('#mode').textContent = health.local_search.model_ready ? 'Local meaning-based service search' : 'Local service search'; else if (health.ai_available) $('#mode').textContent = 'FAQ matching · AI topic recognition enabled'; }).catch(() => { $('#mode').textContent = 'Connection unavailable · restart the local app'; });

function setChatOpen(open) {
  if (!open) setChatExpanded(false);
  $('#chat-widget').hidden = !open;
  $('#chat-launcher').setAttribute('aria-expanded', String(open));
  $('#chat-menu').open = false;
}
$('#chat-launcher').addEventListener('click', () => {
  const open = $('#chat-widget').hidden;
  setChatOpen(open);
  if (open) $('#question').focus({ preventScroll: true });
});
$('#chat-minimize').addEventListener('click', () => {
  setChatOpen(false);
  $('#chat-launcher').focus({ preventScroll: true });
});
$('#location-open').addEventListener('click', focusAddress);
function updateChatSizeLabel() {
  const expanded = $('#chat-widget').getAttribute('data-expanded') === 'true';
  const label = state.language === 'es'
    ? (expanded ? 'Volver al chat compacto' : 'Ampliar chat a pantalla completa')
    : (expanded ? 'Return to compact chat' : 'Expand chat to full screen');
  $('#chat-expand').setAttribute('aria-label', label);
  $('#chat-expand').title = label;
}
function setChatExpanded(expanded) {
  $('#chat-widget').setAttribute('data-expanded', String(expanded));
  $('#chat-expand').setAttribute('aria-pressed', String(expanded));
  $('#chat-expand-icon').hidden = expanded;
  $('#chat-restore-icon').hidden = !expanded;
  $('#site-preview').inert = expanded;
  $('#chat-menu').open = false;
  updateChatSizeLabel();
}
$('#chat-expand').addEventListener('click', () => {
  setChatExpanded($('#chat-widget').getAttribute('data-expanded') !== 'true');
});
window.chatDisplay = { updateLabel: updateChatSizeLabel };
updateChatSizeLabel();
$('#chat-menu').querySelectorAll('button').forEach(button => button.addEventListener('click', () => { $('#chat-menu').open = false; }));
$('#chat-widget').addEventListener('keydown', event => {
  if (event.key === 'Escape' && $('#chat-menu').open) { $('#chat-menu').open = false; $('#chat-menu').querySelector('summary').focus(); }
  else if (event.key === 'Escape' && $('#chat-widget').getAttribute('data-expanded') === 'true') {
    event.preventDefault(); setChatExpanded(false); $('#chat-expand').focus({ preventScroll: true });
  }
});
