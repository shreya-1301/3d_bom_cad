from fuzzywuzzy import fuzz
import pandas as pd
from typing import List, Dict
import re

def match_components(bom_df: pd.DataFrame, step_components: List[Dict]) -> pd.DataFrame:
    """Enhanced matching with fuzzy logic and better scoring"""
    # Pre-process BOM data
    bom_df = _preprocess_bom(bom_df)
    
    # Pre-process STEP components
    step_data = _preprocess_step(step_components)
    
    matches = []
    
    for _, bom_row in bom_df.iterrows():
        best_match = None
        best_score = 0
        
        for step_comp in step_data:
            # Multi-criteria matching
            score = _calculate_enhanced_score(bom_row, step_comp)
            
            if score > best_score:
                best_score = score
                best_match = step_comp
        
        matches.append({
            'BOM_PartNumber': bom_row['PartNumber'],
            'BOM_Description': bom_row['Description'],
            'STEP_PartNumber': best_match['part_number'] if best_match else None,
            'STEP_Description': best_match['description'] if best_match else None,
            'Match_Score': best_score,
            'Match_Type': _get_match_type(best_score)
        })
    
    # Post-process results
    return _post_process_matches(pd.DataFrame(matches))

def _preprocess_bom(df: pd.DataFrame) -> pd.DataFrame:
    """Clean and standardize BOM data"""
    df = df.copy()
    
    # Ensure required columns exist
    if 'PartNumber' not in df.columns:
        df['PartNumber'] = ''
    if 'Description' not in df.columns:
        df['Description'] = ''
    
    # Clean data
    df['PartNumber'] = df['PartNumber'].astype(str).str.upper().str.strip()
    df['Description'] = df['Description'].astype(str).str.upper().str.strip()
    
    # Remove empty/invalid rows
    df = df[(df['PartNumber'] != '') | (df['Description'] != '')]
    
    return df

def _preprocess_step(components: List[Dict]) -> List[Dict]:
    """Clean and standardize STEP components"""
    processed = []
    for comp in components:
        clean_comp = comp.copy()
        clean_comp['part_number'] = str(comp.get('part_number', '')).upper().strip()
        clean_comp['description'] = str(comp.get('description', '')).upper().strip()
        processed.append(clean_comp)
    return processed

def _calculate_enhanced_score(bom_row, step_comp) -> float:
    """Advanced scoring using multiple matching strategies"""
    scores = []
    
    # 1. Exact part number match
    if bom_row['PartNumber'] and step_comp['part_number']:
        if bom_row['PartNumber'] == step_comp['part_number']:
            return 1.0  # Perfect match
    
    # 2. Fuzzy part number matching
    if bom_row['PartNumber'] and step_comp['part_number']:
        scores.append(fuzz.ratio(bom_row['PartNumber'], step_comp['part_number']) / 100)
    
    # 3. Description contains part number
    if bom_row['PartNumber'] and step_comp['description']:
        if bom_row['PartNumber'] in step_comp['description']:
            scores.append(0.8)
    
    # 4. Fuzzy description matching
    if bom_row['Description'] and step_comp['description']:
        scores.append(fuzz.partial_ratio(bom_row['Description'], step_comp['description']) / 100 * 0.7)
    
    # 5. Token set ratio for descriptions
    if bom_row['Description'] and step_comp['description']:
        scores.append(fuzz.token_set_ratio(bom_row['Description'], step_comp['description']) / 100 * 0.6)
    
    return max(scores) if scores else 0

def _get_match_type(score: float) -> str:
    """Classify match quality"""
    if score >= 0.95:
        return 'Exact Match'
    elif score >= 0.8:
        return 'Strong Match'
    elif score >= 0.6:
        return 'Partial Match'
    return 'Weak/No Match'

def _post_process_matches(df: pd.DataFrame) -> pd.DataFrame:
    """Clean up and filter results"""
    # Remove duplicate matches
    df = df.drop_duplicates(
        subset=['BOM_PartNumber', 'BOM_Description'],
        keep='first'  # Can be 'first', 'last' or False
    )
    
    # Sort by match score
    df = df.sort_values('Match_Score', ascending=False)
    
    # Format scores as percentages
    df['Match_Score'] = df['Match_Score'].apply(lambda x: f"{x:.0%}")
    
    return df