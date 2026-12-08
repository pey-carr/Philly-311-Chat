"""Prepared Spanish FAQ translations. Official source documents keep their language."""
import re

ES = {
    "tree_emergency": ("Árbol caído que bloquea el paso: llame al 911", ["La Ciudad considera una emergencia cuando un árbol o una rama caídos bloquean la calle o la acera, o caen sobre una casa o un vehículo. Llame al 911 para reportarlo.", "Si hay cables eléctricos afectados, llame también a PECO al (800) 841-4141. Este chat no puede enviar personal ni presentar un reporte de emergencia."]),
    "tree_wires": ("Árbol sobre cables eléctricos: llame a PECO", ["Si un árbol está sobre cables eléctricos, llame a la línea de emergencias de PECO: (800) 841-4141.", "Si el árbol o una rama bloquean la calle o la acera, o han caído sobre una casa o un vehículo, llame también al 911. Este chat no puede enviar ayuda."]),
    "trees": ("Mantenimiento de árboles y seguridad", ["Para mantenimiento rutinario de árboles de la calle, contacte al 311 o consulte las instrucciones oficiales. Parks & Recreation atiende árboles de la calle; el mantenimiento rutinario de árboles en patios privados corresponde al propietario.", "Si un árbol o una rama caídos bloquean la calle o la acera, o han caído sobre una casa o un vehículo, llame al 911. Si hay cables eléctricos afectados, contacte a PECO al (800) 841-4141. Este chat no puede enviar ayuda."]),
    "services": ("En qué puede ayudar Philly311", ["Philly311 orienta sobre servicios municipales no urgentes, reportes de problemas del vecindario y solicitudes de servicio, y conecta con el departamento adecuado. Por ejemplo: recolección omitida, baches, grafiti e información sobre permisos o licencias.", "Llame al 311 dentro de Filadelfia o al (215) 686-8686 desde fuera de la ciudad. El horario telefónico es de lunes a viernes, de 8 a. m. a 8 p. m. También puede usar el sitio oficial o la aplicación de Philly311. Solicite un intérprete si lo necesita.", "Para emergencias, llame al 911. Este chat ofrece orientación y borradores; no presenta solicitudes municipales."]),
    "li_offices": ("Contactar una oficina de distrito de L&I", ["Las oficinas de L&I orientan sobre infracciones, permisos y eCLIPSE. ISC atiende construcción y permisos. QOL atiende códigos de propiedades e incendios, cumplimiento comercial, molestias y propiedades vacantes.", "Consulte ubicaciones y teléfonos en el directorio oficial. Las oficinas de distrito no aceptan solicitudes ni pagos. Este chat no asigna una oficina de L&I por dirección."]),
    "rental_license": ("Obtener o renovar una licencia de alquiler", ["Para alquilar espacio residencial en Filadelfia, necesita una licencia de alquiler. Solicítela o renuévela mediante eCLIPSE o programe una visita presencial al Centro de Permisos y Licencias.", "La solicitud requiere tarifas y documentos. Consulte los requisitos y costos aplicables a su propiedad en la página oficial. Este chat no emite ni renueva licencias ni acepta pagos."]),
    "permit_appointment": ("Programar una cita en el Centro de Permisos y Licencias", ["El Centro atiende solicitudes de permisos, licencias, renovaciones y ciertas apelaciones. Se requiere cita; el tipo de atención depende del trámite.", "Programe una cita dentro de los próximos 14 días mediante QLESS, enlazado en la página municipal, o llame al 311. Hay opciones virtuales y presenciales según el servicio. Consulte la página oficial para elegir el tipo correcto; este chat no reserva citas."]),
    "collection": ("Días habituales de recolección", ["Las viviendas elegibles reciben recolección semanal de basura y reciclaje. El día depende de la dirección y puede cambiar por feriados municipales. Consulte los feriados en el buscador oficial.", "Estos son los días habituales del mapa publicado por la Ciudad, no un pronóstico en vivo ni una garantía de elegibilidad. La dirección se ubica aproximadamente en la calle; no se verifica una propiedad específica.", "Los feriados, las interrupciones y los cambios estacionales pueden modificar el horario, incluida la recolección adicional de basura. Confirme el horario de esta semana en la consulta oficial de la Ciudad."]),
    "sanitation": ("Su distrito de recolección", ["El distrito proviene de los límites de recolección publicados por la Ciudad. Identifica una zona de servicio, pero no confirma la elegibilidad de una propiedad para la recolección municipal."]),
    "police": ("Su distrito policial publicado", ["Su distrito policial ofrece información sobre incidentes y reuniones comunitarias. Use el mapa de Distritos y Divisiones de la Policía para consultar una dirección.", "Esta consulta usa la ubicación aproximada de la dirección y los límites policiales publicados por la Ciudad. Sirve para encontrar un distrito; no para reportar una emergencia. Llame al 911 si hay peligro inmediato."]),
    "missed": ("Reportar una recolección omitida", ["La recolección se realiza durante todo el día. La Ciudad indica que debe reportar una recolección omitida después de las 7 p. m. del día programado, tras comprobar que los materiales se sacaron correctamente.", "Use el formulario oficial o llame al 311. Incluya la ubicación exacta e indique si no recogieron la basura, el reciclaje o ambos."]),
    "holiday": ("Consultar cambios por feriados", ["Los feriados observados por la Ciudad pueden cambiar la recolección. Este prototipo no calcula su próxima fecha ni verifica interrupciones en vivo.", "Consulte la información oficial para la semana actual. Si su zona tiene un día adicional de basura, revise también las instrucciones actuales de ese servicio."]),
    "pothole": ("Reportar un bache o daño en la calle", ["Reporte el daño mediante el formulario oficial o llamando al 311. Incluya la ubicación exacta, el tamaño y la forma del hoyo, y una foto si puede tomarla sin riesgo.", "La página oficial explica cómo se atienden los distintos daños. Este asistente puede preparar un resumen y dirigirle al formulario; no presenta el reporte."]),
    "graffiti": ("Solicitar limpieza de grafiti", ["Puede reportar grafiti a Philly311. Incluya la dirección más cercana, una descripción clara de la ubicación y una foto si la tiene.", "Abra la página oficial para presentar la solicitud. Este asistente no la envía por usted."]),
    "dumping": ("Reportar vertido ilegal de basura", ["Si ve que están arrojando basura en este momento, la Ciudad indica llamar al 911 y no confrontar a las personas involucradas.", "Si el vertido ya ocurrió, use el formulario oficial o llame al 311. Incluya ubicación, materiales y cualquier detalle observado sin riesgo sobre personas o vehículos."]),
    "vehicle": ("Reportar un vehículo posiblemente abandonado", ["Use el formulario oficial o llame al 311. Reúna la ubicación exacta, estado del vehículo, marca, modelo, color, tipo de carrocería y matrícula/estado, si los conoce.", "La Policía determina si el vehículo se considera abandonado. Este asistente no toma esa decisión ni promete una fecha de retiro."]),
    "tracking": ("Consultar una solicitud real del 311", ["Use el sistema oficial para consultar una solicitud. Conserve el número que recibió al presentarla.", "Si pasó el plazo esperado, consulte al 311 sobre una escalación. Si una solicitud cerrada sigue sin resolverse, comuníquese con el 311 con su número. Este prototipo no consulta el estado real de casos. Puede explorar una demostración con casos ficticios."]),
    "bulk": ("Consultar recolección de artículos voluminosos", ["Los artículos voluminosos pueden tener instrucciones distintas de la basura habitual. Consulte la página oficial para conocer elegibilidad, materiales aceptados y citas.", "No se han verificado las reglas actuales para su artículo específico. Consulte la página antes de sacar muebles o colchones."]),
    "contact": ("Hablar con Philly311", ["Llame al 311 dentro de Filadelfia o al 215-686-8686 desde fuera de la ciudad. La página municipal indica atención telefónica entre semana, de 8 a. m. a 8 p. m.", "La página oficial también ofrece opciones por internet, aplicación móvil y correo electrónico. Para una emergencia, llame al 911."]),
    "report": ("Preparar una solicitud de servicio", ["Use la página oficial del 311. Incluya una ubicación precisa, detalles claros y fotos cuando sean útiles. Philly311 dirige la solicitud al departamento responsable.", "Este es un prototipo informativo no oficial. Debe terminar de presentar la solicitud por un canal oficial de la Ciudad."]),
    "polling": ("Encontrar su lugar oficial de votación", ["Los funcionarios electorales administran los lugares de votación. Abra la consulta oficial Atlas e ingrese su dirección residencial para consultar su lugar asignado.", "También puede usar el buscador oficial de Pensilvania. Confirme el lugar antes de una elección; este asistente no determina su asignación ni envía automáticamente la dirección seleccionada a esos sitios."]),
    "elections": ("Recursos oficiales de votación y elecciones", ["Para registro electoral, voto por correo, fechas y resultados, consulte el sitio oficial de los Comisionados de la Ciudad. Allí encontrará enlaces a los servicios electorales correspondientes.", "Use las instrucciones oficiales vigentes. Este prototipo no verifica su registro, determina elegibilidad, presenta formularios ni calcula plazos electorales."]),
    "closures": ("Permisos de cierre publicados cerca de usted", ["Estos son permisos publicados por la Ciudad, no confirmación de un bloqueo físico en este momento. Pueden faltar incidentes imprevistos y restricciones por eventos. Respete las señales y consulte los avisos oficiales.", "Cada consulta y actualización solicita los datos publicados más recientes. La hora de consulta indica cuándo los obtuvo esta aplicación; la hora de edición corresponde a la fuente. Use los controles para cambiar las fechas."]),
    "streetlight": ("Reportar una farola apagada", ["Reporte una falla de alumbrado mediante la página oficial del 311. Incluya la dirección o intersección más cercana y, si puede verlo sin riesgo, el número del poste.", "Use Preparar un reporte para organizar los detalles. Revise el resumen y termine el envío mediante un canal oficial."]),
    "transit": ("Obtener ayuda de SEPTA", ["Para servicio de transporte, preguntas de viaje y atención al cliente, visite el sitio oficial de SEPTA. Este asistente no consulta llegadas en vivo ni presenta quejas de transporte."]),
    "parking": ("Ayuda oficial con multas de estacionamiento", ["Para multas de estacionamiento, consulte la página oficial de Philadelphia Parking Authority. Siga sus instrucciones vigentes. No ingrese datos de pago ni números de multa en este chat."]),
    "waterbill": ("Ayuda oficial con la factura del agua", ["Consulte la página municipal de facturación de agua para opciones de pago y ayuda. No ingrese números de cuenta, datos bancarios ni tarjetas en este chat."]),
    "language": ("Solicitar un intérprete", ["Para recibir ayuda con servicios municipales en otro idioma, llame al 311 y solicite un intérprete. La página oficial de Language Access Philly explica los servicios disponibles."]),
}

from service_catalog import TRANSLATIONS
ES.update(TRANSLATIONS)

EXACT = {
    "Type your street address in the chat or use Add an address, then confirm a match. I’ll automatically continue this question using your published service area.": "Escriba su dirección en el chat o use Agregar una dirección y confirme una coincidencia. Continuaré esta pregunta automáticamente usando su zona de servicio publicada.",
    "Type your street address in the chat or use Add an address, then confirm a match. I’ll automatically continue this question and search within a quarter mile of that location.": "Escriba su dirección en el chat o use Agregar una dirección y confirme una coincidencia. Continuaré esta pregunta automáticamente y buscaré dentro de un cuarto de milla de ese punto.",
    "No dated closure permits matched this area and date range in the returned records. That does not establish that the roads are open.": "No se encontraron permisos con fechas coincidentes en los registros recibidos para esta zona y período. Eso no confirma que las calles estén abiertas.",
    "I couldn’t retrieve the City’s closure feed. This does not mean there are no closures. Try Refresh updates or check StreetSmartPHL below.": "No se pudieron obtener los datos de cierres. Esto no significa que no haya cierres. Intente actualizar o consulte StreetSmartPHL.",
}


def spanish_answer(result, topics):
    topic = result["topic"]
    result = {**result}
    if topic in ES:
        title, translated = ES[topic]
        base = topics.get(topic, {}).get("paragraphs", [])
        mapping = dict(zip(base, translated))
        paragraphs = []
        for value in result["paragraphs"]:
            if value in mapping:
                paragraphs.append(mapping[value])
            elif value in EXACT:
                paragraphs.append(EXACT[value])
            elif value.startswith("Found "):
                count = re.search(r"\d+", value)[0]
                paragraphs.append(f"Se encontraron {count} permisos publicados con fechas coincidentes dentro de un cuarto de milla de la ubicación. Se muestran hasta 20, ordenados por distancia aproximada.")
            elif "This published boundary layer was last edited" in value:
                stamp = re.search(r"\d{4}-\d{2}-\d{2}", value)[0]
                paragraphs.append(f"Estos límites se editaron por última vez el {stamp}. Confirme el distrito en el mapa actual de la Policía antes de depender del resultado.")
            else:
                paragraphs.append("Aviso de la fuente (inglés): " + value)
        result.update(title=title, paragraphs=paragraphs, suggestions=[])
    elif topic == "emergency":
        result.update(title="Para emergencias, llame al 911", paragraphs=["Philly311 atiende servicios municipales no urgentes. Si hay peligro inmediato, llame al 911. Este asistente no puede enviar ayuda."], suggestions=[])
    else:
        result.update(title="Encontrar el servicio adecuado", paragraphs=["Puedo ayudar con recolección, baches, grafiti, alumbrado, permisos de cierre y enlaces oficiales. Si no encuentro una respuesta verificada, consulte el directorio municipal o llame al 311.", "Para preguntas sobre su zona de servicio, agregue y confirme una dirección. Para hablar con una persona, llame al 311 o al 215-686-8686 desde fuera de Filadelfia."], suggestions=["¿Cuándo recogen la basura?", "¿Cómo reporto un bache?"])
    if result.get("referral"):
        result["referral"] = {**result["referral"], "label": "Abrir sitio oficial"}
    if result.get("facts"):
        labels = {"Regular trash & recycling": "Basura y reciclaje habituales", "Additional trash day": "Día adicional de basura", "Published sanitation district": "Distrito de recolección publicado", "Published police district": "Distrito policial publicado"}
        days = dict(zip(["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"], ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]))
        result["facts"] = [{"label": labels.get(f["label"], f["label"]), "value": days.get(f["value"], f["value"])} for f in result["facts"]]
    return result
