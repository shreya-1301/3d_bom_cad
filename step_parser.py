import re
from typing import List, Dict  # Add this import at the top

def parse_step_file(file_path: str) -> List[Dict]:
    """Parse STEP file and return raw entities"""
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
    
    entities = []
    for match in re.finditer(r'#(\d+)\s*=\s*(.*?);', content, re.DOTALL):
        entity = _parse_entity(match.group(1), match.group(2))
        if entity:
            entities.append(entity)
    return entities

def _parse_entity(entity_id: str, entity_def: str) -> Dict:
    """Parse individual STEP entity"""
    parts = [p.strip() for p in entity_def.split('(', 1)]
    return {
        'id': entity_id,
        'type': parts[0],
        'parameters': _parse_parameters(parts[1][:-1] if len(parts) > 1 else ''),
        'raw': f"#{entity_id} = {entity_def};"
    }

def _parse_parameters(param_str: str) -> list:
    """Improved parameter parser that handles nested structures"""
    params = []
    current = ""
    depth = 0
    
    for char in param_str:
        if char in '([': depth += 1
        if char in ')]': depth -= 1
        if char == ',' and depth == 0:
            params.append(current.strip())
            current = ""
            continue
        current += char
    if current: params.append(current.strip())
    
    return [_clean_param(p) for p in params]

def _clean_param(param: str):
    """Clean and convert parameters"""
    param = param.strip()
    if param.startswith("'") and param.endswith("'"):
        return param[1:-1]
    if param.startswith("#"): 
        return f"REF:{param[1:]}"
    if param.replace('.','',1).isdigit():
        return float(param) if '.' in param else int(param)
    return param

def extract_step_components(step_data: List[Dict]) -> List[Dict]:
    """Enhanced component extraction focusing on BOM-relevant data"""
    components = []
    product_defs = {e['id']: e for e in step_data if e['type'] == 'PRODUCT_DEFINITION'}
    
    for entity in step_data:
        comp = _extract_component(entity, product_defs)
        if comp:
            components.append(comp)
    
    return components

def _extract_component(entity: Dict, product_defs: Dict) -> Dict:
    """Extract component data from entity and related definitions"""
    if entity['type'] not in {'PRODUCT', 'PRODUCT_DEFINITION', 'SHAPE_REPRESENTATION'}:
        return None
        
    part_number = ''
    description = ''
    footprint = ''

    if entity['type'] == 'PRODUCT_DEFINITION':
        part_number = next((p for p in entity['parameters'] 
                          if isinstance(p, str) and p.strip()), '')
    elif entity['type'] == 'PRODUCT':
        description = next((p for p in entity['parameters'] 
                          if isinstance(p, str) and p.strip()), '')
    elif entity['type'] == 'SHAPE_REPRESENTATION':
        footprint = next((p for p in entity['parameters'] 
                        if isinstance(p, str) and 'X' in p and 'Y' in p), 'Unknown')

    return {
        'id': entity['id'],
        'type': entity['type'],
        'part_number': part_number,
        'description': description,
        'footprint': footprint,
        'parameters': entity['parameters']
    }