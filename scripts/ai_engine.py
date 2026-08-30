import os
import json
from groq import Groq
from dotenv import load_dotenv

# Initialize Groq Client once when the app starts
load_dotenv()
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

def run_diagnosis(symptom: str, topology_note: str, show_command_outputs: str) -> dict:
    """
    Takes network symptoms and CLI output, queries the AI, 
    extracts the category, and returns a clean dictionary.
    """
    # 1. Load Prompt
    try:
        with open("prompts/diagnose_prompt.md", "r", encoding="utf-8") as f:
            base_prompt = f.read()
    except FileNotFoundError:
        return {"error": "System Error: prompts/diagnose_prompt.md file is missing."}

    # 2. Format Prompt
    formatted_prompt = base_prompt.replace("{symptom}", str(symptom))
    formatted_prompt = formatted_prompt.replace("{topology_note}", str(topology_note))
    formatted_prompt = formatted_prompt.replace("{show_command_outputs}", str(show_command_outputs))

    # 3. Call Groq API
    try:
        chat_completion = client.chat.completions.create(
            messages=[{"role": "user", "content": formatted_prompt}],
            model="openai/gpt-oss-120b",  # <-- CHANGE MODEL HERE ONCE, APPLIES EVERYWHERE
            response_format={"type": "json_object"},
            temperature=0.1
        )
        ai_result = json.loads(chat_completion.choices[0].message.content)
        
    except Exception as e:
        return {"error": str(e)}

    # 4. Python-Based Category Extraction
    rc = ai_result.get('root_cause', '').lower()
    if 'acl' in rc: probable_cat = 'ACL'
    elif 'trunk' in rc and 'vlan' in rc: probable_cat = 'TRUNK_VLAN'
    elif 'vlan' in rc: probable_cat = 'VLAN_ASSIGNMENT'
    elif 'route' in rc or 'static' in rc: probable_cat = 'STATIC_ROUTE'
    elif 'nat' in rc: probable_cat = 'NAT'
    elif 'dhcp' in rc: probable_cat = 'DHCP'
    elif 'dns' in rc: probable_cat = 'DNS'
    elif 'administratively down' in rc or 'shutdown' in rc: probable_cat = 'INTERFACE_SHUTDOWN'
    elif 'subnet' in rc or 'mask' in rc: probable_cat = 'SUBNET_MASK'
    elif 'gateway' in rc: probable_cat = 'DEFAULT_GATEWAY'
    else: probable_cat = 'OTHER'
    
    ai_result['probable_category'] = probable_cat

    return ai_result