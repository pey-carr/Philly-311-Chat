'use strict';
const toolsState = { info: null, health: null, tab: 'report', step: 0, draft: { description: '', category: 'other', location: '', details: '', observed: '', photos: [] }, feedback: [], busy: false };
const tx = (en, es) => state.language === 'es' ? es : en;
const toolsDialog = el('dialog', 'tools-dialog'); toolsDialog.id = 'tools-dialog';
toolsDialog.setAttribute('aria-labelledby', 'tools-title');
document.body.append(toolsDialog);
toolsDialog.addEventListener('close', () => { if (!$('#chat-widget').hidden) $('#question').focus({ preventScroll: true }); });

function action(text, callback, style = 'tool-button') {
  const button = el('button', style, text); button.type = 'button'; button.addEventListener('click', callback); return button;
}
function officialLink(label, url) {
  const link = el('a', 'tool-link', label + ' ↗');
  link.href = url; link.target = '_blank'; link.rel = 'noopener noreferrer'; return link;
}
function field(label, input) {
  const wrapper = el('label', 'tool-field', label); wrapper.append(input); return wrapper;
}
function inputFor(key, tag = 'input') {
  const input = el(tag); input.value = toolsState.draft[key];
  input.addEventListener('input', () => { toolsState.draft[key] = input.value; }); return input;
}
function note(text) { return el('p', 'tool-note', text); }
function setToolStatus(node, text) { node.textContent = text; node.setAttribute('role', 'status'); }

async function ensureInfo() {
  if (!toolsState.info) {
    const response = await fetch('/api/features');
    if (!response.ok) throw new Error('Tools are unavailable. Restart the local app.');
    toolsState.info = await response.json();
    fetch('/api/service-status').then(r => r.json()).then(health => { toolsState.health = health; }).catch(() => {});
  }
  return toolsState.info;
}

async function openTools(tab = 'report', category = null) {
  toolsState.tab = tab;
  if (category && toolsState.step === 0) toolsState.draft.category = category;
  if (!toolsDialog.open) toolsDialog.showModal();
  toolsDialog.replaceChildren(note(tx('Loading tools…', 'Cargando herramientas…')));
  try { await ensureInfo(); drawTools(); }
  catch (error) {
    toolsDialog.replaceChildren(note(error.message), action(tx('Close', 'Cerrar'), () => toolsDialog.close()));
  }
}

function drawTools() {
  toolsDialog.replaceChildren();
  const header = el('div', 'dialog-header');
  const heading = el('h2', '', tx('Your service toolkit', 'Herramientas de servicio')); heading.id = 'tools-title';
  const close = action('×', () => toolsDialog.close(), 'tool-close'); close.setAttribute('aria-label', tx('Close tools', 'Cerrar herramientas'));
  header.append(heading, close);
  const tabs = el('div', 'tool-tabs'); tabs.setAttribute('aria-label', tx('Service tools', 'Herramientas'));
  for (const [key, label] of [['report', tx('Prepare a report', 'Preparar un reporte')], ['tracking', tx('Tracking demo', 'Seguimiento de ejemplo')], ['resources', tx('Other agencies', 'Otras agencias')], ['human', tx('Human help', 'Ayuda humana')], ['feedback', tx('Your feedback', 'Sus comentarios')], ['status', tx('Service status', 'Estado del servicio')]]) {
    const button = action(label, () => { toolsState.tab = key; drawTools(); }, 'tool-tab');
    button.setAttribute('aria-pressed', String(key === toolsState.tab)); tabs.append(button);
  }
  const content = el('section', 'tool-content'); toolsDialog.append(header, tabs, content);
  if (toolsState.tab === 'report') drawReport(content);
  if (toolsState.tab === 'tracking') drawTracking(content);
  if (toolsState.tab === 'resources') drawResources(content);
  if (toolsState.tab === 'human') drawHuman(content);
  if (toolsState.tab === 'feedback') drawFeedbackLog(content);
  if (toolsState.tab === 'status') drawServiceStatus(content);
  heading.tabIndex = -1; toolsDialog.scrollTop = 0; heading.focus({ preventScroll: true });
}

function drawReport(host) {
  const draft = toolsState.draft;
  host.append(el('div', 'tool-badge', tx('DRAFT ONLY · NOTHING IS SUBMITTED', 'SOLO BORRADOR · NO SE ENVÍA NADA')),
    el('h3', '', tx('Let’s organize the details.', 'Organicemos los detalles.')),
    note(tx('For emergencies, call 911. This tool prepares a summary for you to review and submit through an official City channel.', 'Para emergencias, llame al 911. Esta herramienta prepara un resumen para que lo revise y lo envíe por un canal oficial.')));
  const steps = el('ol', 'report-steps');
  [tx('Describe', 'Describir'), tx('Confirm & attach', 'Confirmar y adjuntar'), tx('Review & copy', 'Revisar y copiar')].forEach((label, index) => {
    const item = el('li', index === toolsState.step ? 'current' : '', `${index + 1}. ${label}`);
    if (index === toolsState.step) item.setAttribute('aria-current', 'step'); steps.append(item);
  }); host.append(steps);
  const form = el('form', 'tool-form');
  const status = el('p', 'tool-status'); status.setAttribute('role', 'status');
  if (toolsState.step === 0) {
    const description = inputFor('description', 'textarea'); description.required = true; description.minLength = 10; description.maxLength = 2000; description.rows = 4;
    description.placeholder = tx('For example: A streetlight outside the library has been out since Monday.', 'Por ejemplo: La farola frente a la biblioteca está apagada desde el lunes.');
    form.append(field(tx('What happened?', '¿Qué ocurrió?'), description), note(tx('Describe only what you observed. You can attach photos in the next step.', 'Describa solo lo que observó. Puede adjuntar fotos en el siguiente paso.')));
    const next = el('button', 'tool-primary', tx('Suggest a category →', 'Sugerir categoría →')); next.type = 'submit'; form.append(next);
    form.addEventListener('submit', async (event) => {
      event.preventDefault(); if (toolsState.busy) return;
      toolsState.busy = true; next.disabled = true;
      const generation = state.generation;
      try {
        const suggestion = await api('/api/report/suggest', { description: draft.description });
        if (generation !== state.generation) return;
        if (suggestion.urgent) {
          setToolStatus(status, suggestion.urgent_topic === 'tree_wires'
            ? tx('For a tree on electrical wires, call PECO at (800) 841-4141. If it blocks a street or sidewalk or fell on a home or car, also call 911. This tool cannot dispatch help.', 'Para un árbol sobre cables eléctricos, llame a PECO al (800) 841-4141. Si bloquea la calle o la acera, o cayó sobre una casa o un auto, llame también al 911. Esta herramienta no envía ayuda.')
            : tx('This may involve immediate danger. Call 911 for an emergency. This tool cannot dispatch help.', 'Esto puede implicar peligro inmediato. Llame al 911 para emergencias. Esta herramienta no envía ayuda.')); return;
        }
        draft.category = suggestion.category; toolsState.step = 1;
        if (!draft.location && state.location) draft.location = state.location.label;
        drawTools();
      } catch (error) { setToolStatus(status, error.message); }
      finally { if (generation === state.generation) toolsState.busy = false; next.disabled = false; }
    });
  } else if (toolsState.step === 1) {
    form.append(note(tx('The suggested category comes from your description. Confirm or change it below. A photo alone is not analyzed unless you choose AI analysis.', 'La categoría sugerida proviene de su descripción. Confírmela o cámbiela. La foto no se analiza a menos que elija el análisis de IA.')));
    const category = el('select');
    for (const item of toolsState.info.categories) { const option = el('option', '', item[state.language || 'en']); option.value = item.id; category.append(option); }
    category.value = draft.category;
    category.addEventListener('change', () => { draft.category = category.value; draft.details = ''; drawTools(); });
    const selected = toolsState.info.categories.find(c => c.id === draft.category);
    const location = inputFor('location'); location.required = true; location.minLength = 5; location.maxLength = 240;
    const details = inputFor('details', 'textarea'); details.maxLength = 1000; details.rows = 3;
    const observed = inputFor('observed'); observed.type = 'date';
    form.append(field(tx('Confirm the issue category', 'Confirme la categoría'), category),
      field(tx('Issue location — address or nearest intersection', 'Ubicación — dirección o intersección más cercana'), location),
      field(selected[state.language === 'es' ? 'detail_es' : 'detail_en'], details),
      field(tx('Date observed (optional)', 'Fecha de observación (opcional)'), observed));
    if (draft.category === 'missed') form.append(note(tx('The City says to report missed collections after 7 p.m. on the scheduled collection day. Check official instructions before submitting.', 'La Ciudad indica reportar recolecciones omitidas después de las 7 p. m. del día programado. Consulte las instrucciones oficiales.')));
    if (draft.category === 'dumping') form.append(note(tx('If dumping is happening now, the City directs residents to call 911 and not confront anyone.', 'Si el vertido ocurre ahora, la Ciudad indica llamar al 911 y no confrontar a nadie.')));
    const photos = el('input'); photos.type = 'file'; photos.accept = 'image/jpeg,image/png,image/webp'; photos.multiple = true;
    photos.addEventListener('change', () => {
      const files = [...photos.files];
      if (files.length + draft.photos.length > 3 || files.some(f => !['image/jpeg','image/png','image/webp'].includes(f.type) || f.size > 4 * 1024 * 1024)) {
        setToolStatus(status, tx('Choose up to three JPEG, PNG, or WebP photos, no more than 4 MB each.', 'Elija hasta tres fotos JPEG, PNG o WebP, de hasta 4 MB cada una.')); photos.value = ''; return;
      }
      for (const file of files) draft.photos.push({ file, url: URL.createObjectURL(file) });
      drawTools();
    });
    form.append(field(tx('Attach photos (optional; up to 3)', 'Adjuntar fotos (opcional; hasta 3)'), photos),
      note(tx('Photos stay in this tab. They are not included when you copy the text; attach them separately to the official form. Avoid faces and private information.', 'Las fotos permanecen en esta pestaña. No se incluyen al copiar el texto; adjúntelas por separado al formulario oficial. Evite rostros e información privada.')));
    const gallery = el('div', 'photo-gallery');
    draft.photos.forEach((photo, index) => {
      const figure = el('figure'); const image = el('img'); image.src = photo.url; image.alt = tx(`Selected photo ${index + 1}`, `Foto seleccionada ${index + 1}`);
      const remove = action(tx('Remove photo', 'Quitar foto'), () => { URL.revokeObjectURL(photo.url); draft.photos.splice(index, 1); drawTools(); }, 'text-button');
      const edit = action(tx('Crop / cover details', 'Recortar / cubrir detalles'), async () => {
        try {
          await window.photoPrivacy.edit(photo, edited => {
            URL.revokeObjectURL(photo.url); draft.photos[index] = { file: edited, url: URL.createObjectURL(edited) }; drawTools();
          });
        } catch (error) { setToolStatus(status, error.message); }
      }, 'text-button');
      figure.append(image, el('figcaption', '', photo.file.name), edit, remove); gallery.append(figure);
    }); form.append(gallery);
    if (draft.photos.length) {
      if (toolsState.info.photo_ai_available) {
        const consent = el('input'); consent.type = 'checkbox';
        const consentLabel = el('label', 'tool-checkbox'); consentLabel.append(consent, document.createTextNode(tx('Send the first photo to OpenAI for an optional category suggestion. API charges may apply.', 'Enviar la primera foto a OpenAI para sugerir una categoría. Puede generar cargos de API.')));
        const analyze = action(tx('Analyze first photo with AI', 'Analizar primera foto con IA'), async () => {
          if (!consent.checked) { setToolStatus(status, tx('Select consent before sending a photo.', 'Marque el consentimiento antes de enviar una foto.')); return; }
          analyze.disabled = true;
          const generation = state.generation;
          try {
            const processed = await window.photoPrivacy.sanitizedFile(draft.photos[0].file);
            if (generation !== state.generation) return;
            const image = await new Promise((resolve, reject) => { const reader = new FileReader(); reader.onload = () => resolve(reader.result); reader.onerror = reject; reader.readAsDataURL(processed); });
            if (generation !== state.generation) return;
            const result = await api('/api/photo/category', { consent: true, image });
            if (generation !== state.generation) return;
            draft.category = result.category; category.value = result.category;
            setToolStatus(status, tx('AI suggestion received. Confirm the category above; AI can be wrong. Changing it manually updates the detail prompt.', 'Sugerencia de IA recibida. Confirme la categoría; la IA puede equivocarse. Al cambiarla manualmente se actualiza la pregunta de detalles.'));
          } catch (error) { setToolStatus(status, error.message); }
          finally { analyze.disabled = false; }
        }); form.append(consentLabel, analyze);
      } else form.append(note(tx('AI photo analysis is not configured. Your photos remain local; choose the category yourself. No image-content analysis has occurred.', 'El análisis de fotos con IA no está configurado. Las fotos siguen locales; elija la categoría. No se ha analizado el contenido de las imágenes.')));
    }
    const actions = el('div', 'tool-actions');
    const next = el('button', 'tool-primary', tx('Create my draft →', 'Crear mi borrador →')); next.type = 'submit';
    actions.append(action(tx('← Back', '← Atrás'), () => { toolsState.step = 0; drawTools(); }), next); form.append(actions);
    form.addEventListener('submit', async (event) => {
      event.preventDefault(); if (toolsState.busy) return; toolsState.busy = true; next.disabled = true;
      const generation = state.generation;
      try {
        const result = await api('/api/report/summary', { ...draft, photos: undefined, photo_count: draft.photos.length, language: state.language || 'en' });
        if (generation !== state.generation) return;
        draft.summary = result.summary; toolsState.step = 2; drawTools();
      } catch (error) { setToolStatus(status, error.message); }
      finally { if (generation === state.generation) toolsState.busy = false; next.disabled = false; }
    });
  } else {
    const text = el('textarea', 'report-summary'); text.value = draft.summary; text.readOnly = true; text.rows = 12;
    form.append(field(tx('Review this draft — it has not been submitted', 'Revise este borrador — no se ha enviado'), text));
    const controls = el('div', 'tool-actions');
    controls.append(action(tx('Copy summary', 'Copiar resumen'), async () => {
      try { await navigator.clipboard.writeText(text.value); setToolStatus(status, tx('Copied. Open the official form and attach your photos separately.', 'Copiado. Abra el formulario oficial y adjunte las fotos por separado.')); }
      catch { text.focus(); text.select(); setToolStatus(status, tx('Select and copy the text above.', 'Seleccione y copie el texto de arriba.')); }
    }, 'tool-primary'), action(tx('Download text', 'Descargar texto'), () => download('311-report-draft.txt', text.value, 'text/plain;charset=utf-8')),
      action(tx('Edit details', 'Editar detalles'), () => { toolsState.step = 1; drawTools(); }));
    form.append(controls, officialLink(tx('Continue to official 311 reporting', 'Continuar al reporte oficial del 311'), 'https://www.phila.gov/services/trash-recycling-city-upkeep/report-a-problem-with-trash-recycling-or-city-upkeep/submit-a-service-request-with-311/'));
  }
  form.append(status); host.append(form);
}

function drawTracking(host) {
  host.append(el('div', 'tool-badge', tx('FICTIONAL DEMONSTRATION', 'DEMOSTRACIÓN FICTICIA')), el('h3', '', tx('Explore a sample request.', 'Explore una solicitud de ejemplo.')),
    note(tx('No real City case is queried. Use DEMO-1001, DEMO-1002, or DEMO-1003. These stages do not promise response times.', 'No se consulta ningún caso real. Use DEMO-1001, DEMO-1002 o DEMO-1003. Estas etapas no prometen plazos.')));
  const form = el('form', 'tool-form'); const id = el('input'); id.value = 'DEMO-1001'; id.required = true; id.maxLength = 40;
  const submit = el('button', 'tool-primary', tx('View sample timeline', 'Ver etapas de ejemplo')); submit.type = 'submit';
  const status = el('p', 'tool-status'); status.setAttribute('role', 'status'); const result = el('div');
  form.append(field(tx('Sample case number', 'Número de caso de ejemplo'), id), submit, status);
  form.addEventListener('submit', async event => {
    event.preventDefault(); submit.disabled = true; result.replaceChildren();
    try {
      const demo = await api('/api/tracking-demo', { case_id: id.value, language: state.language || 'en' });
      result.append(note(demo.notice), el('h4', '', `${demo.case_id} · ${demo.title}`));
      const timeline = el('ol', 'tracking-timeline');
      for (const stage of demo.timeline) {
        const item = el('li', stage.complete ? 'complete' : '', `${stage.complete ? '✓ ' : '○ '}${stage.label}`);
        if (stage.current) { item.setAttribute('aria-current', 'step'); item.append(el('strong', '', tx(' — sample current stage', ' — etapa actual de ejemplo'))); }
        timeline.append(item);
      } result.append(timeline); setToolStatus(status, '');
    } catch { setToolStatus(status, tx('Use a listed DEMO number. Real cases must be checked in the official tracker below.', 'Use uno de los números DEMO. Los casos reales deben consultarse en el sistema oficial de abajo.')); }
    finally { submit.disabled = false; }
  });
  host.append(form, result, officialLink(tx('Track a real request on the City website', 'Consultar una solicitud real en el sitio municipal'), 'https://www.phila.gov/services/property-lots-housing/track-a-service-request-with-311/'));
}

function drawResources(host) {
  host.append(el('h3', '', tx('Find the responsible agency.', 'Encuentre la agencia responsable.')), note(tx('These links open official websites. Your selected address and chat are not included in the links.', 'Estos enlaces abren sitios oficiales. No incluyen su dirección seleccionada ni la conversación.')));
  for (const resource of toolsState.info.resources) {
    const card = el('div', 'resource-card'); card.append(el('strong', '', resource[state.language || 'en']), el('small', '', resource.agency), officialLink(tx('Open official website', 'Abrir sitio oficial'), resource.url)); host.append(card);
  }
}

function drawHuman(host) {
  host.append(el('h3', '', tx('Talk with a person.', 'Hable con una persona.')), note(tx('This prototype cannot connect you to a live agent or dispatch help. Use the official contact options below.', 'Este prototipo no conecta con un agente en vivo ni envía ayuda. Use las opciones oficiales.')),
    officialLink(tx('Official Philly311 contact options', 'Opciones oficiales de contacto con Philly311'), 'https://www.phila.gov/departments/philly311/'));
  const call = el('a', 'tool-link', tx('Call 311 · outside Philadelphia: (215) 686-8686', 'Llamar al 311 · fuera de Filadelfia: (215) 686-8686')); call.href = 'tel:2156868686'; host.append(call);
  host.append(note(tx('For City services in another language, call 311 and ask for an interpreter. For emergencies, call 911.', 'Para servicios municipales en otro idioma, llame al 311 y solicite un intérprete. Para emergencias, llame al 911.')),
    officialLink(tx('Language Access Philly', 'Language Access Philly'), 'https://www.phila.gov/programs/language-access-philly/'));
}

function download(name, content, type) {
  const url = URL.createObjectURL(new Blob([content], { type })); const a = el('a'); a.href = url; a.download = name;
  document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function drawFeedbackLog(host) {
  host.append(el('h3', '', tx('Feedback for this visit', 'Comentarios de esta visita')),
    note(tx('Feedback stays in this tab’s memory. It is not sent to the City or a developer. Download it if you want to share it yourself. New chat clears it.', 'Los comentarios permanecen en la memoria de esta pestaña. No se envían a la Ciudad ni a un desarrollador. Descárguelos si desea compartirlos. Una conversación nueva los borra.')));
  if (!toolsState.feedback.length) host.append(note(tx('No feedback yet. Rate an answer in the chat to add a comment.', 'Aún no hay comentarios. Evalúe una respuesta del chat.')));
  for (const entry of toolsState.feedback) { const card = el('div', 'resource-card'); card.append(el('strong', '', entry.answer), el('p', '', `${entry.rating} · ${entry.comment || '—'}`)); host.append(card); }
  const exportButton = action(tx('Download feedback', 'Descargar comentarios'), () => download('311-feedback.json', JSON.stringify(toolsState.feedback, null, 2), 'application/json'));
  exportButton.disabled = !toolsState.feedback.length; host.append(exportButton);
}

async function drawServiceStatus(host) {
  host.append(el('h3', '', tx('Source checks & service status', 'Fuentes y estado del servicio')),
    note(tx('Aggregate counters only. No transcripts, addresses, or visitor identifiers are displayed or logged. Source checks verify reachability, not factual accuracy.', 'Solo contadores agregados. No se muestran ni registran conversaciones, direcciones o identificadores. Las comprobaciones verifican accesibilidad, no exactitud.')));
  try {
    const response = await fetch('/api/service-status'); if (!response.ok) throw new Error('Unavailable');
    const health = await response.json(); if (!host.isConnected) return; toolsState.health = health;
    const counters = health.counters;
    host.append(note(tx(`Requests since restart: ${counters.requests_since_start}. Errors: ${counters.errors_since_start}. Optional AI attempts today: ${counters.ai_calls_today}/${counters.ai_daily_call_limit}.`, `Solicitudes desde el reinicio: ${counters.requests_since_start}. Errores: ${counters.errors_since_start}. Intentos de IA hoy: ${counters.ai_calls_today}/${counters.ai_daily_call_limit}.`)),
      note(tx('Limits reset when the local server restarts. Call allowances are not a dollar spending cap. Public hosting still needs production security and provider billing controls.', 'Los límites se reinician al reiniciar el servidor local. La cuota de llamadas no es un límite de gasto en dólares. Un sitio público aún necesita seguridad de producción y controles de facturación.')));
    const audit = health.sources;
    if (audit.checked_at && Date.now() - Date.parse(audit.checked_at) > 7 * 86400000) host.append(note(tx('The link check is more than seven days old. Links need another check.', 'La comprobación tiene más de siete días. Los enlaces necesitan otra revisión.')));
    host.append(note(audit.checked_at ? tx(`Source links last checked: ${localTime(audit.checked_at)}.`, `Última comprobación de enlaces: ${localTime(audit.checked_at)}.`) : tx('Source links have not been checked yet.', 'Los enlaces aún no se han comprobado.')));
    for (const item of audit.results || []) {
      const row = el('div', 'resource-card'); row.append(el('strong', '', item.status), officialLink(new URL(item.url).hostname, item.url)); host.append(row);
    }
  } catch { host.append(note(tx('Service status is unavailable. General FAQs may still work.', 'El estado no está disponible. Las preguntas frecuentes pueden seguir funcionando.'))); }
}

function addAnswerTools(data, card) {
  const tools = el('div', 'answer-tools');
  if (data.report_category) tools.append(action(tx('Prepare a report with these details', 'Preparar un reporte'), () => openTools('report', data.report_category)));
  if (data.topic === 'tracking') tools.append(action(tx('Explore a fictional tracking demo', 'Explorar seguimiento ficticio'), () => openTools('tracking')));
  tools.append(action(tx('Talk to a person', 'Hablar con una persona'), () => openTools('human'), 'tool-text'));
  card.append(tools);
  const correction = el('details', 'answer-feedback'); correction.append(el('summary', '', tx('That’s not what I meant', 'No era eso lo que quería decir')));
  const correctForm = el('form', 'tool-form'); const topic = el('select');
  const prompt = el('option', '', tx('Choose the topic you meant…', 'Elija el tema correcto…')); prompt.value = ''; topic.append(prompt); topic.required = true;
  ensureInfo().then(info => {
    for (const entry of info.topics || []) { const option = el('option', '', entry[state.language || 'en']); option.value = entry.id; topic.append(option); }
  }).catch(() => {});
  const retry = el('button', 'tool-button', tx('Use this topic', 'Usar este tema')); retry.type = 'submit';
  correctForm.append(field(tx('Intended service topic', 'Tema del servicio deseado'), topic), retry,
    note(tx('This changes the topic, not the safety rules. You can also describe the question differently below.', 'Esto cambia el tema, no las reglas de seguridad. También puede reformular la pregunta.')));
  correctForm.addEventListener('submit', event => { event.preventDefault(); if (data.user_question) sendQuestion(data.user_question, { corrected_topic: topic.value }); });
  const rephrase = el('textarea'); rephrase.rows = 2; rephrase.maxLength = 1000; rephrase.placeholder = tx('Describe your question again, or explain that you are reporting something someone else said. You do not need to repeat offensive words.', 'Reformule la pregunta o explique que reporta algo que dijo otra persona. No necesita repetir palabras ofensivas.');
  const clarify = action(tx('Send clarification', 'Enviar aclaración'), () => { if (rephrase.value.trim()) sendQuestion(rephrase.value.trim()); });
  correctForm.append(field(tx('Clarify or report quoted evidence', 'Aclarar o reportar palabras de otra persona'), rephrase), clarify); correction.append(correctForm); card.append(correction);
  const audit = toolsState.health?.sources;
  if (audit?.checked_at) {
    const broken = new Set(audit.results.filter(item => item.status === 'broken').map(item => item.url));
    if (data.sources?.some(source => broken.has(source.url))) card.append(note(tx('A source link returned a missing-page response in the last check. Use another official source or human help.', 'Un enlace devolvió una página no encontrada en la última comprobación. Use otra fuente oficial o ayuda humana.')));
  }
  const feedback = el('details', 'answer-feedback'); feedback.append(el('summary', '', tx('Was this answer helpful?', '¿Fue útil esta respuesta?')));
  const form = el('form', 'tool-form'); const rating = el('select'); rating.setAttribute('aria-label', tx('Rating', 'Evaluación'));
  for (const [value, label] of [['helpful', tx('Helpful', 'Útil')], ['incorrect', tx('Incorrect or outdated', 'Incorrecta o desactualizada')], ['missing', tx('Missing information', 'Falta información')]]) { const option = el('option', '', label); option.value = value; rating.append(option); }
  const comment = el('textarea'); comment.rows = 2; comment.maxLength = 500; comment.placeholder = tx('Optional comment; do not include personal information.', 'Comentario opcional; no incluya información personal.');
  const submit = el('button', 'tool-button', tx('Save feedback for this visit', 'Guardar comentario de esta visita')); submit.type = 'submit'; const status = el('p', 'tool-status');
  let saved = null;
  form.append(rating, field(tx('Comment (optional)', 'Comentario (opcional)'), comment), submit, status);
  form.addEventListener('submit', event => {
    event.preventDefault(); const value = { topic: data.topic, answer: data.title, rating: rating.value, comment: comment.value.trim() };
    if (saved) Object.assign(saved, value); else { saved = value; toolsState.feedback.push(saved); }
    setToolStatus(status, tx('Saved in this tab only. Not sent to the City or developer.', 'Guardado solo en esta pestaña. No se envió a la Ciudad ni a un desarrollador.'));
  }); feedback.append(form); card.append(feedback);
}

const languagePairs = new Map([
  ['How can I help?', '¿En qué puedo ayudarle?'], ['Ask me about Philadelphia City services. Choose a question or type your own below.', 'Pregunte sobre servicios de Filadelfia. Elija una pregunta o escriba la suya abajo.'],
  ['Common questions', 'Preguntas frecuentes'], ['When is my trash day?', '¿Qué día recogen mi basura?'],
  ['Get or renew a Rental License', 'Obtener o renovar una licencia de alquiler'], ['Book a permit appointment', 'Programar una cita para permisos'], ['Find my police district', 'Buscar mi distrito policial'],
  ['New chat', 'Nueva conversación'], ['About & privacy', 'Información y privacidad'], ['Talk to a person', 'Hablar con una persona'],
  ['Virtual assistant · Unofficial prototype', 'Asistente virtual · Prototipo no oficial'], ['Emergency? Call', '¿Emergencia? Llame al'],
  ['Change or remove address', 'Cambiar o quitar dirección'], ['Address lookups use Census and City mapping services. Kept in this tab for your visit.', 'Las consultas usan servicios del Censo y mapas municipales. Se guarda en esta pestaña durante su visita.'],
  ['TOP 5 PHILLY311 QUESTIONS', 'LAS CINCO PREGUNTAS MÁS FRECUENTES'], ['Based on the City’s top five FAQs ↗', 'Basado en las cinco preguntas frecuentes de la Ciudad ↗'],
  ['How do I contact L&I?', '¿Cómo contacto a L&I?'], ['Find district office contacts', 'Contactos de oficinas de distrito'],
  ['How do I renew a Rental License?', '¿Cómo renuevo una licencia de alquiler?'], ['Applications and renewals', 'Solicitudes y renovaciones'],
  ['How do I book a permit appointment?', '¿Cómo programo una cita para permisos?'], ['Permit and License Center', 'Centro de Permisos y Licencias'],
  ['Clear this visit', 'Borrar esta visita'], ['Service status', 'Estado del servicio'],
  ['Prepare a report', 'Preparar un reporte'], ['Tracking demo', 'Seguimiento de ejemplo'], ['Other agencies', 'Otras agencias'], ['Human help', 'Ayuda humana'],
  ['Your location', 'Su ubicación'], ['Optional', 'Opcional'], ['Philadelphia street address', 'Dirección en Filadelfia'], ['Find my address →', 'Buscar mi dirección →'], ['Find my address', 'Buscar mi dirección'],
  ['Add an address for collection days, nearby closure permits, and service districts.', 'Agregue una dirección para consultar recolección, permisos de cierre y distritos.'],
  ['GOOD PLACES TO START', 'POR DÓNDE EMPEZAR'], ['Trash & recycling', 'Basura y reciclaje'], ['Streets & sidewalks', 'Calles y aceras'], ['Track a 311 request', 'Consultar una solicitud del 311'], ['Nearby road closures', 'Cierres de calles cercanas'], ['Find my polling place', 'Mi lugar de votación'],
  ['PREFER A PERSON?', '¿PREFIERE UNA PERSONA?'], ['Philly311 can help.', 'Philly311 puede ayudarle.'], ['＋ New chat', '＋ Nueva conversación'],
  ['A FRIENDLIER WAY TO FIND YOUR WAY', 'UNA GUÍA AMIGABLE PARA ORIENTARSE'], ['Hey, neighbor.', 'Hola, vecino.'], ['What can we', '¿Qué podemos'], ['clear up?', 'aclarar?'],
  ['TRY A QUESTION', 'PRUEBE UNA PREGUNTA'], ['When’s my trash day?', '¿Qué día recogen mi basura?'], ['Collection days for your address', 'Días de recolección de su dirección'], ["There’s a pothole on my block.", 'Hay un bache en mi calle.'], ['Find the right reporting form', 'Encuentre el formulario correcto'], ["What’s my police district?", '¿Cuál es mi distrito policial?'], ['Look up your published service area', 'Consulte su zona de servicio publicada'], ["My trash wasn’t picked up.", 'No recogieron mi basura.'], ['Know when and how to report it', 'Sepa cuándo y cómo reportarlo'],
  ['A source with every answer.', 'Una fuente para cada respuesta.'], ['Follow the links to check the details and take your next step.', 'Use los enlaces para verificar los detalles y dar el siguiente paso.'],
  ['From trash day to that pothole on your block.', 'Desde la recolección de basura hasta el bache de su calle.'], ['Find your next step, with information from official City sources.', 'Encuentre el siguiente paso con información oficial de la Ciudad.'], ['YOUR PHILADELPHIA SERVICE GUIDE', 'SU GUÍA DE SERVICIOS DE FILADELFIA'],
  ['Add an address →', 'Agregar una dirección →'], ['CHECK THE SOURCE · TAKE THE NEXT STEP', 'CONSULTE LA FUENTE · DÉ EL SIGUIENTE PASO'], ['From', 'Desde'], ['Through', 'Hasta'], ['Include sidewalk closures', 'Incluir cierres de aceras'], ['↻ Refresh updates', '↻ Actualizar datos'],
]);
function translateInterface(root = document) {
  const reverse = new Map([...languagePairs].map(([en, es]) => [es, en]));
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); const nodes = [];
  while (walker.nextNode()) nodes.push(walker.currentNode);
  for (const node of nodes) {
    if (node.parentElement?.closest('script,style,textarea,#tools-dialog,#about-dialog,.user-bubble')) continue;
    const value = node.textContent.trim(); const next = (state.language === 'es' ? languagePairs : reverse).get(value);
    if (next) node.textContent = node.textContent.replace(value, next);
  }
  document.documentElement.lang = state.language || 'en';
  window.chatDisplay?.updateLabel();
  $('#question').placeholder = tx('Type your question…', 'Escriba su pregunta…');
}

window.assistantTools = { open: openTools, addAnswerTools, translateInterface, reset: () => {
  for (const photo of toolsState.draft.photos) URL.revokeObjectURL(photo.url);
  toolsState.draft = { description: '', category: 'other', location: '', details: '', observed: '', photos: [] }; toolsState.step = 0; toolsState.feedback = [];
  toolsState.busy = false;
  if (toolsDialog.open) drawTools();
} };
document.querySelectorAll('[data-tool]').forEach(button => button.addEventListener('click', () => openTools(button.dataset.tool)));
$('#language').addEventListener('change', event => {
  state.language = event.target.value; translateInterface();
  // Earlier answer text keeps its original language; new responses use this choice.
  if ($('#messages').children.length) $('#messages').append(el('p', 'system-note', tx('New answers will be in English. Earlier answers keep their original language.', 'Las respuestas nuevas estarán en español. Las anteriores conservan su idioma.')));
  if (toolsDialog.open) drawTools();
});
ensureInfo().catch(() => {});
