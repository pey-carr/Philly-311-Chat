"""Local, shared phrase matching for supported services; never generates City facts.

Each alternative requires all of its expressions to match. Context words keep
ordinary household problems and unrelated uses of words like 'missed' out of
City report categories. Add representative positive and negative tests with rules.
"""
import re
import unicodedata


def normalize(text):
    text = ''.join(c for c in unicodedata.normalize('NFKD', text.lower()) if not unicodedata.combining(c))
    text = re.sub(r'[^a-z0-9\s]', ' ', text)
    text = ' '.join(text.split())
    for pattern, replacement in [
        (r'\bpot holes?\b|\bpothols?\b', 'pothole'),
        (r'\bstreet ?lite\b', 'streetlight'),
        (r'\brecylcing\b|\brecyl[ei]ng\b', 'recycling'),
        (r'\blicen[cs]e\b|\blisence\b', 'license'),
        (r'\bl and i\b', 'l i'),
    ]:
        text = re.sub(pattern, replacement, text)
    return text


def compile_rules(rules):
    return [(topic, [tuple(re.compile(pattern) for pattern in alternative) for alternative in alternatives])
            for topic, alternatives in rules]


def first_match(text, rules):
    return next((topic for topic, alternatives in rules
                 if any(all(pattern.search(text) for pattern in required) for required in alternatives)), None)


WASTE = r'\b(trash|garbage|recycl(?:e|ing)|rubbish|refuse|bins?|cans?|basura|reciclaje)\b'
PICKUP = r'\b(pick\s?up|picked|collect(?:ion|ed)?|empt(?:y|ied)|take|took|truck|come|came|recogieron|recoger|pasado|pasaron)\b'
MISSED = r'\b(missed|forgot|forgotten|skipped|left behind|still (?:here|there|full|sitting)|never|not|nobody|no one|didn t|hasn t|haven t|wasn t|weren t|did not|have not|has not|no recogieron|no han pasado|no pasaron)\b'
BULK = r'\b(couch|sofa|mattress|furniture|bulky|bulk|dresser|armchair|box spring|bed frame|colchon|muebles|sillon)\b'
DUMP = r'\b(dump(?:ed|ing)?|dropped|left|abandon(?:ed)?|tiraron|dejaron)\b'
PLACE = r'\b(lot|alley|sidewalk|street|block|curb|property|yard|lote|calle|callejon|acera|terreno)\b'
SELF_SETOUT = re.compile(r'\b(?:i|we)\b.{0,12}\b(?:forgot|forget|didn t|did not)\b.{0,25}\b(?:put|set|roll|take|leave)\b.{0,45}\b(?:out|curb)\b')

# More specific incidents precede general collection or bulky-item questions.
REPORT_RULES = compile_rules([
    ('dumping', [
        (r'\b(illegal dumping|illegally dumped|vertido ilegal|basura ilegal)\b',),
        (DUMP, r'\b(someone|somebody|people|person|stranger|alguien|unos)\b', WASTE + '|' + BULK, PLACE),
        (r'\b(dumped|dumping|tiraron)\b', WASTE + '|' + BULK + r'|\b(debris|rubble|tires|tyres|escombros|llantas)\b'),
        (r'\b(pile|piles|mountain|monton)\b', r'\b(junk|debris|tires|rubbish|garbage|basura|escombros)\b', PLACE),
    ]),
    ('streetlight', [
        (r'\b(street\s?lights?|lamp\s?posts?|street lamps?|alumbrado|farolas?)\b',),
        (r'\b(light|lamp|lights|luz)\b', r'\b(pole|poles|poste)\b', r'\b(out|dark|broken|flicker\w*|not working|won t|doesn t|apagada|apagado|funciona)\b'),
        (r'\b(light|lights|lamp)\b', r'\b(street|block|corner)\b', r'\b(out|dark|broken|flicker\w*|blinking|not working|won t turn on|doesn t work)\b'),
    ]),
    ('pothole', [
        (r'\b(potholes?|road damage|street damage|baches?)\b',),
        (r'\b(hole|holes|crater|craters|chunk|chunks|hoyo|agujero)\b', r'\b(road|street|asphalt|pavement|calle|carretera)\b'),
        (r'\b(road|street|asphalt)\b', r'\b(crumbling|breaking apart|falling apart)\b'),
    ]),
    ('vehicle', [
        (r'\b(cars?|vehicles?|trucks?|autos?|vehiculos?|coches?)\b', r'\b(abandoned|abandonado|abandonada)\b'),
        (r'\b(cars?|vehicles?|trucks?|autos?|vehiculos?|coches?)\b', r'\b(hasn t moved|has not moved|never moves|sitting|parked|left|no se mueve)\b', r'\b(weeks?|months?|semanas?|meses?)\b'),
        (r'\b(cars?|vehicles?|trucks?)\b', r'\b(no plates|without (?:a )?(?:license )?plates?|missing plates)\b', r'\b(street|block|parked|sitting|left)\b'),
    ]),
    ('missed', [
        (WASTE, MISSED, PICKUP),
        (WASTE, r'\b(skipped|left behind|still full|still sitting|forgot|forgotten)\b'),
        (r'\b(missed collection|missed pickup|recoleccion omitida)\b',),
    ]),
])


OVERVIEW_SUBJECT = r'(?:philly\s?311|311|you|this (?:chatbot|assistant)|the chatbot)'
OVERVIEW_PATTERNS = [
    rf'(?:what|which) (?:(?:kind|kinds|type|types|sort|sorts) of )?(?:services|issues|problems|requests|things) (?:can|do|does|will) {OVERVIEW_SUBJECT} (?:help(?: me| us)? with|handle|offer|provide|cover|do)',
    rf'what (?:can|does|do) {OVERVIEW_SUBJECT} (?:do(?: for me| for us)?|help(?: me| us)? with|offer|handle)',
    rf'how (?:can|does|do) {OVERVIEW_SUBJECT} (?:help|assist)(?: me| us)?',
    rf'(?:what|which) services are (?:available|offered|provided) (?:through|by) {OVERVIEW_SUBJECT}',
    r'what (?:do|can|should) i (?:call|contact|use) (?:philly\s?311|311) for',
    r'(?:what (?:can|should) i|what (?:types|kinds) of (?:issues|problems) can i) report to (?:philly\s?311|311)',
    r'when should i call (?:philly\s?311|311)',
    r'(?:can (?:philly\s?311|311) help(?: me)?|tell me how (?:philly\s?311|311) can help)',
    rf'(?:what is|what s|tell me about|explain) (?:philly\s?311|311)',
    r'(?:philly\s?311|311) (?:services|help|overview)',
    r'(?:what are your (?:services|capabilities)|what is your purpose|what are you for)',
    r'que (?:servicios|problemas|solicitudes) (?:ofrece|atiende|maneja) (?:el )?(?:philly\s?311|311)',
    r'para que sirve (?:el )?(?:philly\s?311|311)',
    r'que hace (?:el )?(?:philly\s?311|311)',
    r'en que (?:me )?puede ayudar(?:me)? (?:el )?(?:philly\s?311|311)',
]


SERVICE_RULES = compile_rules([
    ('services', [(r'^(?:please |hi |hello |hey )?' + pattern + r'(?: please)?$',) for pattern in OVERVIEW_PATTERNS]),
    ('polling', [
        (r'\b(where|which|what|donde|cual)\b', r'\b(vote|voting|ballot|polls|votar|voto)\b', r'\b(go|place|location|cast|polls|vote|voto|votar)\b'),
        (r'\b(polling|voting)\b', r'\b(place|location|station|precinct|site|booth)\b'),
        (r'\b(cast my ballot|lugar de votacion)\b',),
    ]),
    ('elections', [(r'\b(register to vote|voter registration|registered to vote|mail in ballot|absentee ballot|mail ballot|election results|registro electoral)\b',)]),
    ('parking', [
        (r'\b(parking|parked|ppa|estacionamiento)\b', r'\b(ticket|tickets|fine|fines|citation|citations|pay|dispute|appeal|multa)\b'),
        (r'\b(parking authority|ppa)\b',),
    ]),
    ('waterbill', [
        (r'\b(water|agua)\b', r'\b(bill|bills|billing|invoice|charge|charges|pay|payment|owe|owing|factura|pagar|debo)\b'),
    ]),
    ('language', [
        (r'\b(interpreter|interpreters|translation|translate|interprete|traductor|traduccion)\b',),
        (r'\b(speak|speaks|speaking|help|assist|hablar|habla|atienden|ayuda)\b', r'\b(spanish|chinese|mandarin|arabic|vietnamese|french|russian|portuguese|espanol|ingles)\b'),
        (r'\b(don t|do not|can t|cannot|no)\b', r'\b(speak|understand|hablo|entiendo)\b', r'\b(english|ingles)\b'),
    ]),
    ('transit', [(r'\b(septa|bus|buses|train|trains|subway|trolley|trolleys|autobus|metro)\b', r'\b(route|routes|schedule|late|arrive|arrived|arrival|arrivals|run|running|come|coming|help|complaint|complain|fare|fares|pass|ruta|horario)\b')]),
    ('permit_appointment', [
        (r'\b(qless|permit and license center|permit license center|centro de permisos y licencias)\b',),
        (r'\b(book|booking|appointment|appointments|schedule|cita|reservar)\b', r'\b(permit|permits|license|licenses|l i|eclipse|permisos|licencias)\b'),
    ]),
    ('rental_license', [
        (r'\b(rental|landlord|renting|rent out|alquiler|arrendamiento)\b', r'\b(license|licensing|permit|permission|register|registration|licencia)\b'),
        (r'\b(rent out|renting out)\b', r'\b(paperwork|documents|approval)\b'),
    ]),
    ('li_offices', [(r'\b(l i|licenses? and inspections?|licensing and inspections?|eclipse|licencias e inspecciones)\b',), (r'\b(building inspector|building inspectors)\b', r'\b(contact|phone|office|speak|reach)\b')]),
    ('tracking', [
        (r'\b(report(?:ed)?|request|case|ticket|solicitud|reporte|caso)\b', r'\b(progress|update|updates|follow up|followup|check|checking|status|closed|done|finished|resolved|waiting|waited|working on|happened to|heard back|escalat\w*|estado|seguimiento)\b'),
        (r'\b(no one|nobody)\b', r'\b(fixed|responded|came back|got back)\b', r'\b(report|request|case|311)\b'),
    ]),
    ('closures', [
        (r'\b(road|roads|street|streets|lane|lanes|sidewalk|bridge|block|calle|calles)\b', r'\b(blocked|blocked off|shut|shut down|shut off|closed|closed off|closure|closures|barricad\w*|detour\w*|cerrada|cerrado|cerradas|cortada|cortado|bloqueada|bloqueado)\b'),
        (r'\b(detours?|roadblocks?|road blocks?)\b',),
    ]),
    ('police', [
        (r'\b(police|policia|policial)\b', r'\b(district|districts|station|stations|precinct|precincts|covers|serves|local|nearest|distrito|comisaria)\b'),
        (r'\b(precinct|precincts|comisaria)\b',),
    ]),
    ('sanitation', [(r'\b(sanitation|collection|trash|garbage|recoleccion|limpieza)\b', r'\b(district|zone|area|distrito|zona)\b')]),
    ('holiday', [
        (r'\b(holiday|holidays|thanksgiving|christmas|new year|memorial day|labor day|feriado|festivo)\b', WASTE + '|' + PICKUP),
    ]),
    ('bulk', [(BULK,)]),
    ('collection', [
        (WASTE, r'\b(day|days|when|schedule|scheduled|pickup|pick up|collected|collection|come|comes|coming|take|taken|dia|dias|cuando|recogen|recoger|recoleccion)\b'),
        (r'\b(when|what day)\b', r'\b(garbage men|trash men|sanitation truck|garbage truck|trash truck)\b'),
        (r'\b(bin|bins|cans?)\b', r'\b(put|set|leave|roll)\b', r'\b(out|curb)\b'),
    ]),
    ('contact', [
        (r'\b(real|actual|live|human)\b', r'\b(person|someone|agent|operator|representative|human)\b'),
        (r'\b(talk|speak|connect|transfer|reach|hablar)\b', r'\b(someone|somebody|person|agent|operator|representative|human|persona|agente)\b'),
        (r'\b(customer service|human help|phone number|phone hours|numero de telefono)\b',),
        (r'\b(get|put|want)\b', r'\b(someone|somebody|person|human|agent)\b', r'\b(on the phone|on a call)\b'),
    ]),
    ('report', [(r'\b(file|make|start|submit|open|presentar|hacer)\b', r'\b(report|request|complaint|service request|reporte|solicitud|queja)\b')]),
])

SPECIFIC_RULES = [(topic, rules) for topic, rules in SERVICE_RULES if topic in {
    'polling', 'elections', 'parking', 'waterbill', 'language', 'transit',
    'permit_appointment', 'rental_license', 'li_offices', 'tracking',
}]
GENERAL_RULES = [(topic, rules) for topic, rules in SERVICE_RULES
                 if topic not in {entry[0] for entry in SPECIFIC_RULES}]
SUPPORTED_TOPICS = {entry[0] for entry in SERVICE_RULES + REPORT_RULES} | {'graffiti'}


def match_report(message):
    text = normalize(message)
    if SELF_SETOUT.search(text):
        return None
    topic = first_match(text, REPORT_RULES)
    if topic == 'streetlight' and re.search(r'\b(porch|kitchen|bedroom|bathroom|living room|ceiling|desk)\b.{0,15}\b(light|lamp)\b', text) and not re.search(r'\bstreet\s?light\b', text):
        return None
    if topic == 'dumping' and re.search(r'\b(for (?:regular |scheduled |trash |garbage )?(?:pickup|pick up|collection))\b', text) and not re.search(r'\b(dumped|illegal|illegally)\b', text):
        return None
    return topic


def match_topic(message, previous=None):
    text = normalize(message)
    # Date-only and short followups retain service context, without stealing new topics.
    if previous == 'closures' and re.fullmatch(r'(?:what about |and |how about |y )?(?:today|tomorrow|tonight|this weekend|this week|next week|next 7 days|hoy|manana|esta manana|esta semana)', text):
        return 'closures'
    if previous == 'rental_license' and re.fullmatch(r'(?:how (?:do|can) i )?(?:renew|renew it|renew mine|renewal|renovar|renovarla)', text):
        return 'rental_license'
    # Preserve topic-specific referrals when a query also says 'status' or 'missed'.
    referral = first_match(text, SPECIFIC_RULES)
    if referral:
        return referral
    if re.search(WASTE, text) and SELF_SETOUT.search(text):
        return 'collection'
    issue = match_report(message)
    if issue:
        return issue
    general = first_match(text, GENERAL_RULES)
    if general:
        return general
    if previous in SUPPORTED_TOPICS and re.fullmatch(r'(?:how (?:do|can) i get (?:it|that|this) (?:fixed|removed|cleaned)|can i get (?:it|that) removed|who do i (?:contact|talk to) about (?:this|that|it)|where can i report (?:this|that|it)|what do i do next|como lo reporto|que hago ahora)', text):
        return previous
    return None
