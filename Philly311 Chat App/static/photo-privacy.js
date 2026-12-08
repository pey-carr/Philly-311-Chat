'use strict';
// All image processing happens in this browser tab. No image service is called.
async function safePhotoCanvas(file) {
  const bitmap = await createImageBitmap(file);
  try {
    if (bitmap.width * bitmap.height > 25000000) throw new Error('This image is too large to edit safely. Choose a smaller image.');
    const scale = Math.min(1, 1600 / Math.max(bitmap.width, bitmap.height));
    const canvas = document.createElement('canvas');
    canvas.width = Math.max(1, Math.round(bitmap.width * scale));
    canvas.height = Math.max(1, Math.round(bitmap.height * scale));
    canvas.getContext('2d').drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    return canvas;
  } finally { bitmap.close(); }
}

function canvasFile(canvas, name = 'privacy-edited-photo.png') {
  return new Promise((resolve, reject) => canvas.toBlob(blob => {
    if (!blob) { reject(new Error('The image could not be processed.')); return; }
    resolve(new File([blob], name, { type: 'image/png' }));
  }, 'image/png'));
}

const privacyDialog = document.createElement('dialog'); privacyDialog.className = 'tools-dialog photo-editor';
privacyDialog.setAttribute('aria-label', 'Local photo privacy editor'); document.body.append(privacyDialog);
let editorCanvas = null;
function closePhotoEditor() {
  if (editorCanvas) { editorCanvas.width = editorCanvas.height = 1; editorCanvas = null; }
  if (privacyDialog.open) privacyDialog.close();
  privacyDialog.replaceChildren();
}
privacyDialog.addEventListener('cancel', event => { event.preventDefault(); closePhotoEditor(); });

async function editPrivatePhoto(photo, apply) {
  const generation = state.generation;
  const canvas = await safePhotoCanvas(photo.file);
  if (generation !== state.generation) return;
  editorCanvas = canvas;
  privacyDialog.replaceChildren();
  const title = el('h2', '', tx('Crop or cover private details', 'Recortar o cubrir detalles privados'));
  title.tabIndex = -1;
  const status = el('p', 'tool-status'); status.setAttribute('role', 'status');
  const instructions = note(tx('Local editing only. Drag a rectangle, or enter its pixel coordinates below. Crop keeps the selected area; Cover paints it solid black. Review the result before applying. Exporting re-encodes the image without copying original metadata; images may be resized to 1600 pixels.', 'Edición local. Arrastre un rectángulo o ingrese sus coordenadas. Recortar conserva el área; Cubrir la pinta de negro. Revise antes de aplicar. La exportación recodifica la imagen sin copiar metadatos originales; puede reducirla a 1600 píxeles.'));
  const display = el('canvas', 'photo-workspace'); display.setAttribute('aria-label', tx('Photo preview; use the labeled coordinate fields to select an area with the keyboard.', 'Vista previa; use los campos de coordenadas para seleccionar un área con el teclado.'));
  const fields = el('div', 'photo-coordinates'); const values = {};
  for (const [key, text] of [['x', 'X'], ['y', 'Y'], ['width', tx('Width', 'Ancho')], ['height', tx('Height', 'Alto')]]) {
    const input = el('input'); input.type = 'number'; input.min = key === 'x' || key === 'y' ? '0' : '1'; input.step = '1';
    values[key] = input; fields.append(field(text, input)); input.addEventListener('input', draw);
  }
  let undo = null;
  function resetSelection() { values.x.value = '0'; values.y.value = '0'; values.width.value = String(canvas.width); values.height.value = String(canvas.height); }
  function selection() {
    const rect = Object.fromEntries(Object.entries(values).map(([key, input]) => [key, Number(input.value)]));
    if (Object.values(values).some(input => input.value === '') || Object.values(rect).some(v => !Number.isInteger(v)) || rect.x < 0 || rect.y < 0 || rect.width < 1 || rect.height < 1 || rect.x + rect.width > canvas.width || rect.y + rect.height > canvas.height) throw new Error(tx('Select a rectangle inside the photo.', 'Seleccione un rectángulo dentro de la foto.'));
    return rect;
  }
  function draw() {
    display.width = canvas.width; display.height = canvas.height;
    const ctx = display.getContext('2d'); ctx.drawImage(canvas, 0, 0);
    try { const r = selection(); ctx.strokeStyle = '#2176d2'; ctx.lineWidth = Math.max(2, canvas.width / 250); ctx.strokeRect(r.x, r.y, r.width, r.height); } catch {}
  }
  function saveUndo() {
    undo = document.createElement('canvas'); undo.width = canvas.width; undo.height = canvas.height; undo.getContext('2d').drawImage(canvas, 0, 0); undoButton.disabled = false;
  }
  let origin = null;
  function point(event) { const bounds = display.getBoundingClientRect(); return { x: Math.max(0, Math.min(canvas.width - 1, Math.round((event.clientX - bounds.left) / bounds.width * canvas.width))), y: Math.max(0, Math.min(canvas.height - 1, Math.round((event.clientY - bounds.top) / bounds.height * canvas.height))) }; }
  display.addEventListener('pointerdown', event => { origin = point(event); display.setPointerCapture(event.pointerId); });
  display.addEventListener('pointermove', event => {
    if (!origin) return; const end = point(event);
    values.x.value = Math.min(origin.x, end.x); values.y.value = Math.min(origin.y, end.y);
    values.width.value = Math.max(1, Math.abs(end.x - origin.x)); values.height.value = Math.max(1, Math.abs(end.y - origin.y)); draw();
  });
  display.addEventListener('pointerup', () => { origin = null; }); display.addEventListener('pointercancel', () => { origin = null; });
  const controls = el('div', 'tool-actions');
  const crop = action(tx('Crop selection', 'Recortar selección'), () => {
    try { const r = selection(); saveUndo(); canvas.width = r.width; canvas.height = r.height; canvas.getContext('2d').drawImage(undo, r.x, r.y, r.width, r.height, 0, 0, r.width, r.height); resetSelection(); draw(); status.textContent = tx('Cropped locally. Review, then apply.', 'Recortada localmente. Revise y aplique.'); } catch (error) { status.textContent = error.message; }
  });
  const cover = action(tx('Cover selection in black', 'Cubrir selección de negro'), () => {
    try { const r = selection(); saveUndo(); const ctx = canvas.getContext('2d'); ctx.fillStyle = '#000000'; ctx.fillRect(r.x, r.y, r.width, r.height); draw(); status.textContent = tx('Covered locally. Review for any remaining private details.', 'Cubierta localmente. Revise si quedan detalles privados.'); } catch (error) { status.textContent = error.message; }
  });
  const undoButton = action(tx('Undo last edit', 'Deshacer último cambio'), () => { if (!undo) return; canvas.width = undo.width; canvas.height = undo.height; canvas.getContext('2d').drawImage(undo, 0, 0); undo = null; undoButton.disabled = true; resetSelection(); draw(); }); undoButton.disabled = true;
  const applyButton = action(tx('Apply to this draft', 'Aplicar a este borrador'), async () => {
    applyButton.disabled = true;
    try { const edited = await canvasFile(canvas); if (edited.size > 4 * 1024 * 1024) throw new Error(tx('The edited photo is over 4 MB. Crop a smaller area.', 'La foto editada supera 4 MB. Recorte un área menor.')); if (generation !== state.generation) return; apply(edited); closePhotoEditor(); }
    catch (error) { status.textContent = error.message; } finally { applyButton.disabled = false; }
  }, 'tool-primary');
  controls.append(crop, cover, undoButton, applyButton, action(tx('Cancel', 'Cancelar'), closePhotoEditor));
  privacyDialog.append(title, instructions, display, fields, controls, status); resetSelection(); draw(); privacyDialog.showModal(); title.focus();
}

window.photoPrivacy = {
  edit: editPrivatePhoto,
  close: closePhotoEditor,
  // The optional AI route receives a re-encoded copy, not the original file metadata.
  sanitizedFile: async file => { const canvas = await safePhotoCanvas(file); try { return await canvasFile(canvas, 'photo-for-analysis.png'); } finally { canvas.width = canvas.height = 1; } },
};
