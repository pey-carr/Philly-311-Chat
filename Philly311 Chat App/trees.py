"""Distinguish tree safety reports from routine maintenance and permit searches."""
import re
from intent_matching import normalize

EMERGENCY_TOPICS = {'tree_emergency', 'tree_wires'}
SOURCE = 'https://www.phila.gov/services/trees-parks-the-environment/tree-related-services/storms-and-downed-trees/'
FAQ_SOURCE = 'https://www.phila.gov/departments/philadelphia-parks-recreation/street-tree-frequently-asked-questions/'


def topic(message):
    text = normalize(message)
    if re.search(r'\b(family tree|binary tree|directory tree|christmas tree|git branch)\b', text):
        return None
    plant = re.search(r'\b(trees?|arbol|arboles)\b', text)
    branch = re.search(r'\b(branch|branches|limb|limbs|rama|ramas)\b', text)
    if not plant and not (branch and re.search(r'\b(fell|fallen|down|downed|broken|street|road|sidewalk|tree|wires|cayo|caida|calle|acera)\b', text)):
        return None
    # Remove explicit denials of wire contact or obstruction, preserving other hazards.
    text = re.sub(r'\b(?:not|isn t|is not|aren t|are not|doesn t|does not|no esta|no)\s+(?:touching|on|block|blocking|obstruct|obstructing|bloquea|bloqueando|sobre)\b[^,;]*?(?=\b(?:but|and|pero|y)\b|$)', ' ', text)
    text = re.sub(r'\bblocking\s+(?:(?:my|our|the)\s+)?(?:view|sunlight|light|sewer|drain|pipes?)\b', ' ', text)
    text = re.sub(r'\bno\s+(?:(?:power|electrical|electric|utility)\s+)?(?:wires?|lines?|cables?)\b', ' ', text)
    wire_contact = re.search(r'\b(?:on|onto|touching|touches|against|entangled (?:in|with)|tangled (?:in|with)|in contact with|damaged|damaging|hit|sobre|tocando|toca|encima de)\s+(?:(?:the|a|some|my|our|live|overhead|electrical|electric|utility|power|peco|los|las|el|la|unos|unas)\s+){0,5}(?:wires?|lines?|cables?|powerlines?)\b', text)
    fallen = re.search(r'\b(fell|fallen|falling|down|downed|uprooted|cayo|caido|caida|caidas|caidos)\b', text)
    if wire_contact:
        return 'tree_wires'
    access = r'\b(street|streets|road|roads|roadway|sidewalk|sidewalks|traffic|calle|calles|carretera|acera|transito)\b'
    blocked_access = re.search(r'\b(block|blocks|blocked|blocking|obstructing|obstructs|across|in the middle of|bloquea|bloqueando|obstruye|atraviesa)\b.{0,45}' + access, text) or re.search(access + r'.{0,35}\b(blocked|impassable|obstructed|bloqueada|bloqueado)\b', text)
    impact = re.search(r'\b(?:on|onto|hit|struck|sobre)\s+(?:(?:a|the|my|our|his|her|mi|una?|el|la)\s+)?(?:house|home|roof|car|vehicle|building|property|casa|techo|auto|coche)\b', text)
    on_access = re.search(r'\b(?:on|onto|in|sobre|en)\s+(?:(?:a|the|my|our|mi|la|el)\s+)?' + access, text)
    if blocked_access or (fallen and (impact or on_access)):
        return 'tree_emergency'
    return 'trees'
