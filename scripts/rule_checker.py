import re

def run_rule_checker(symptom: str, show_output: str) -> list:
    """
    Runs deterministic checks on raw CLI outputs.
    Returns a list of strings describing any faults found.
    """
    errors_found = []
    
    # Convert to lowercase for easier string matching
    output_lower = show_output.lower()
    symptom_lower = symptom.lower()

    # ---------------------------------------------------------
    # CHECK 1: Interface Down
    # ---------------------------------------------------------
    if "administratively down" in output_lower or "line protocol down" in output_lower:
        errors_found.append("Fault: Interface is down (administratively down or line protocol down).")

    # ---------------------------------------------------------
    # CHECK 2: Missing VLAN (VLAN exists but has NO ports)
    # ---------------------------------------------------------
    # Regex looks for lines starting with spaces, a number (VLAN ID), 
    # some text, the word "active", and then nothing else (no ports listed).
    vlan_regex = re.compile(r'^\s*\d+\s+\S+\s+active\s*$', re.MULTILINE)
    if vlan_regex.search(show_output):
        errors_found.append("Fault: A VLAN is created and active, but no access ports are assigned to it.")

    # ---------------------------------------------------------
    # CHECK 3: Missing Route
    # ---------------------------------------------------------
    # If the symptom mentions internet/external, check for default route
    if "internet" in symptom_lower or "external" in symptom_lower:
        if "gateway of last resort is not set" in output_lower:
            errors_found.append("Fault: Missing default route (Gateway of last resort is not set).")
    
    # General missing route check (if specific subnet is mentioned as unreachable)
    # Looks for an IP pattern in the symptom and checks if it's totally absent from the routing table output
    subnet_match = re.search(r'(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})/\d{1,2}', symptom)
    if subnet_match:
        target_subnet = subnet_match.group(1)
        # If the target subnet isn't mentioned anywhere in the output, route is likely missing
        if target_subnet not in show_output:
            errors_found.append(f"Fault: Route to {target_subnet} appears to be missing from routing table.")

    # ---------------------------------------------------------
    # CHECK 4: Gateway Mismatch
    # ---------------------------------------------------------
    # Extract PC IP Address
    pc_ip_match = re.search(r'IPv4 Address[\. ]*: (\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', show_output)
    # Extract Default Gateway
    gw_match = re.search(r'Default Gateway[\. ]*: (\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})', show_output)
    
    if pc_ip_match and gw_match:
        # Split by '.' and compare the first 3 octets
        pc_octets = pc_ip_match.group(1).split('.')[:3]
        gw_octets = gw_match.group(1).split('.')[:3]
        
        if pc_octets != gw_octets:
            pc_subnet = ".".join(pc_octets)
            gw_subnet = ".".join(gw_octets)
            errors_found.append(f"Fault: Gateway Mismatch. PC is on {pc_subnet}.x network, but Gateway is {gw_subnet}.x.")

    # ---------------------------------------------------------
    # CHECK 5: Wrong Mask (in DHCP Pool)
    # ---------------------------------------------------------
    # Looks for 'network X.X.X.X Y.Y.Y.Y' inside a DHCP pool
    mask_match = re.search(r'network\s+\d+\.\d+\.\d+\.\d+\s+([\d\.]+)', show_output)
    if mask_match:
        mask = mask_match.group(1)
        # Assuming standard /24 is expected in these labs. Flag if it's something weird like /23 or /25
        if mask != "255.255.255.0":
            errors_found.append(f"Fault: Wrong/Subnet Mask detected in DHCP pool ({mask}).")

    # ---------------------------------------------------------
    # CHECK 6: Duplicate IP
    # ---------------------------------------------------------
    if "duplicate" in output_lower or "ip address conflict" in output_lower:
        errors_found.append("Fault: Duplicate IP address detected on the network.")

    return errors_found


# ==========================================
# TEST BLOCK (Using Case 07 from your CSV)
# ==========================================
if __name__ == "__main__":
    print("--- Running Rule Checker Test ---\n")
    
    test_symptom = "All devices on the 192.168.5.0/24 network lost connectivity to the router."
    test_output = """Router# show ip interface brief
GigabitEthernet0/2  192.168.5.1   YES manual administratively down down"""
    
    # Run the function
    results = run_rule_checker(test_symptom, test_output)
    
    if results:
        print("DETERMINISTIC ERRORS FOUND:")
        for error in results:
            print(f" - {error}")
    else:
        print("PASSED: No deterministic errors found.")