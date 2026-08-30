import os
import streamlit as st
import pandas as pd
import plotly.express as px
import csv
from ai_engine import run_diagnosis  # <-- ADDED: Import our centralized brain

# Set page config for a wide layout
st.set_page_config(page_title="NetSage AI Dashboard", layout="wide")

# --- FULL BENTO GRID CSS STYLING ---
bento_css = """
<link href='https://unpkg.com/boxicons@2.1.4/css/boxicons.min.css' rel='stylesheet'>
<style>
    /* Shrink the expander box */
    [data-testid="stExpander"] {
        border: none;
        background-color: transparent;
    }
    [data-testid="stExpander"] details {
        padding: 0px 5px;
    }
    [data-testid="stExpander"] summary {
        padding: 0px;
        font-size: 12px;
    }
    
    /* NEW: Remove wasted space inside popups */
    [data-testid="stPopoverContent"] {
        padding: 10px 15px !important;
    }

    /* 1. Main App Background - Soft Gray */
    .stApp {
        background-color: #f0f2f5;
    }

    /* 2. The Main White Canvas Container */
    [data-testid="stMainBlockContainer"] {
        background-color: #ffffff;
        border-radius: 24px;
        padding: 40px;
        margin-top: 20px;
        margin-bottom: 20px;
        box-shadow: 0 8px 30px rgba(0, 0, 0, 0.06);
        max-width: 1400px;
        margin-left: auto;
        margin-right: auto;
    }

    /* 3. Top Metrics Row */
    .bento-grid {
        display: flex;
        gap: 20px;
        margin-bottom: 40px;
    }
    .bento-box {
        flex: 1;
        background: linear-gradient(135deg, #f8f9fb 0%, #ffffff 100%);
        border-radius: 20px;
        padding: 25px;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.05);
        border: 1px solid #e6eaf0;
        transition: transform 0.2s ease;
    }
    .bento-box:hover {
        transform: translateY(-4px);
        box-shadow: 0 8px 20px rgba(0, 0, 0, 0.08);
        border-color: #d1d5db;
    }
    .bento-label {
        font-size: 13px;
        font-weight: 600;
        color: #6c7a89;
        margin-bottom: 8px;
        text-transform: uppercase;
        letter-spacing: 0.8px;
    }
    .bento-value {
        font-size: 36px;
        font-weight: 700;
        color: #1f2937;
    }

    /* 4. Chart Containers (Bento Blocks) */
    div[data-testid="stColumn"] {
        background-color: #f8f9fb;
        border-radius: 20px;
        padding: 25px;
        border: 1px solid #eef0f2;
        box-shadow: 0 2px 8px rgba(0,0,0,0.03);
    }

    /* 5. Review Panel Items (Bento List) */
    .review-row-wrapper > div {
        margin-bottom: 12px;
    }
    .review-row-wrapper [data-testid="stColumn"] {
        background-color: #ffffff;
        border: 1px solid #eef0f2;
        box-shadow: 0 2px 6px rgba(0,0,0,0.03);
        padding: 15px;
        border-radius: 16px;
    }
    
    /* Remove default Streamlit padding */
    .block-container {
        padding-top: 2rem;
        padding-bottom: 4rem;
    }
</style>
"""
st.markdown(bento_css, unsafe_allow_html=True)
# --------------------------------------


# 1. Load the Data
@st.cache_data
def load_data():
    df = pd.read_csv("data/cases_final.csv", engine="python", on_bad_lines="skip")
    try:
        live_df = pd.read_csv("data/ai_results.csv", engine="python", on_bad_lines="skip")
        df = pd.concat([df, live_df], ignore_index=True)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        pass 
    return df

df = load_data()

if 'data' not in st.session_state:
    st.session_state.data = df

# 2. Dashboard Title
st.markdown("<h1 style='font-size: 2.2rem; font-weight: 700; margin-bottom: -10px;'><i class='bx bx-wrench' style='color:#6c7a89;'></i> NetSage AI</h1>", unsafe_allow_html=True)

# 3. Top Metrics Row (BENTO STYLE HTML)
total_cases = len(st.session_state.data)

if 'verification_status' in st.session_state.data.columns:
    corrections_needed = len(st.session_state.data[st.session_state.data['verification_status'] == 'CORRECTED'])
else:
    corrections_needed = 0

conf_map = {"High": 1.0, "Medium": 0.5, "Low": 0.0}
numeric_conf = st.session_state.data['ai_confidence'].map(conf_map)
numeric_conf = pd.to_numeric(numeric_conf, errors='coerce')
avg_confidence = round(numeric_conf.mean(), 2) if not numeric_conf.empty else 0.0

st.markdown(f"""
<div class="bento-grid">
    <div class="bento-box">
        <div class="bento-label">Total Test Scenarios</div>
        <div class="bento-value">{total_cases}</div>
    </div>
    <div class="bento-box">
        <div class="bento-label">Cases Requiring Human Correction</div>
        <div class="bento-value">{corrections_needed}</div>
    </div>
    <div class="bento-box">
        <div class="bento-label">Avg. AI Confidence Score</div>
        <div class="bento-value">{avg_confidence}</div>
    </div>
</div>
""", unsafe_allow_html=True)

st.divider()

# 4. Charts Row
col_left, col_right = st.columns(2, gap="medium")

with col_left:
    st.subheader("Issues by Category")
    category_counts = st.session_state.data['issue_type'].value_counts().reset_index()
    category_counts.columns = ['Category', 'Count']
    category_counts['Short_Category'] = category_counts['Category'].astype(str).str[:10]
    
    fig_bar = px.bar(
        category_counts, 
        x='Short_Category', 
        y='Count', 
        color='Short_Category', 
        text_auto=True,
        custom_data=['Category'] 
    )
    fig_bar.update_traces(
        textfont_size=16,
        hovertemplate="<b>Full Label: %{customdata[0]}</b><br>Count: %{y}<extra></extra>"
    )
    fig_bar.update_layout(
        xaxis_title="", 
        yaxis_title="Cases",
        xaxis=dict(tickangle=0), 
        font=dict(size=14),
        height=400,
        margin=dict(l=20, r=20, t=30, b=20)
    )
    st.plotly_chart(fig_bar, use_container_width=True)

with col_right:
    st.subheader("Review Status")
    status_counts = st.session_state.data['human_decision'].value_counts().reset_index()
    status_counts.columns = ['Status', 'Count']
    color_map = {"Accepted":"green", "On Review":"orange", "Rejected":"red", "Pending":"gray", "CORRECTED":"orange", "VERIFIED":"green"}
    fig_pie = px.pie(status_counts, values='Count', names='Status', hole=0.4, color_discrete_map=color_map)
    fig_pie.update_traces(
        textposition='inside', 
        textinfo='percent+label', 
        textfont_size=18
    )
    fig_pie.update_layout(
        font=dict(size=16),               
        legend=dict(font=dict(size=14)),  
        height=400,
        margin=dict(l=20, r=20, t=30, b=20)
    )
    st.plotly_chart(fig_pie, use_container_width=True)

st.divider()

# 5. Create Tabs for Live Tool vs Historical Review
tab1, tab2 = st.tabs(["▸ Live Network Triage", "◈ Historical Case Review"])

# ==========================================
# TAB 1: THE LIVE INTERACTIVE TOOL
# ==========================================
with tab1:
    st.markdown("### Paste current CLI outputs to diagnose a live issue.")
    
    live_symptom = st.text_area("1. Describe the Symptom:", height=60, placeholder="e.g., PC cannot ping server...", key="symptom_key")
    live_output = st.text_area("2. Paste Show Command Outputs:", height=200, placeholder="Router# show ip route \n...", key="output_key")
    
    col_run, col_clear = st.columns([1, 1])
    
    with col_run:
        if st.button("▶  Run Diagnosis", type="primary", use_container_width=True):
            if not live_output:
                st.warning("Please paste some CLI output to diagnose.")
            else:
                with st.spinner("Running Rule Checker and AI..."):
                    # 1. Run deterministic rule checker
                    live_errors = []
                    output_lower = live_output.lower()
                    if "administratively down" in output_lower:
                        live_errors.append("⚠️ Interface Down detected.")
                    if "duplicate" in output_lower or "ip address conflict" in output_lower:
                        live_errors.append("⚠️ Duplicate IP detected.")
                    if "gateway of last resort is not set" in output_lower and "internet" in live_symptom.lower():
                        live_errors.append("⚠️ Missing default route.")

                    # --- Basic CLI Format Sanity Check ---
                    cli_markers = ['#', '>', 'protocol', 'status', 'interface', 'destination', 'vlan', 'address']
                    has_valid_marker = any(marker in output_lower for marker in cli_markers)
                    
                    if not has_valid_marker:
                        live_errors.append("⚠️ Unrecognized Format. Input does not look like standard Cisco CLI output.")

                    # 2. Call the centralized AI Engine (REPLACED 40 LINES OF CODE WITH THIS)
                    ai_result = run_diagnosis(
                        symptom=live_symptom,
                        topology_note="Live User Input",
                        show_command_outputs=live_output
                    )
                
                # Save to session state so it survives dropdown clicks
                st.session_state.live_errors = live_errors
                st.session_state.ai_result = ai_result
                st.session_state.live_symptom = live_symptom
                st.session_state.live_output = live_output

    # Define the clearing function BEFORE the button
    def clear_live_triage():
        st.session_state.symptom_key = None
        st.session_state.output_key = None
        if 'ai_result' in st.session_state:
            del st.session_state.ai_result
        if 'live_errors' in st.session_state:
            del st.session_state.live_errors

    with col_clear:
        st.button("✕  Clear & Reset", use_container_width=True, on_click=clear_live_triage)
        
    # --- DISPLAY RESULTS & REVIEW ---
    if 'ai_result' in st.session_state:
        st.success("Diagnosis Complete!")
        
        col_res1, col_res2 = st.columns(2)
        with col_res1:
            if st.session_state.live_errors:
                st.markdown("<h3 style='margin-top:10px;'><i class='bx bx-error-circle' style='color:red;'></i> Rule Checker Flags:</h3>", unsafe_allow_html=True)
                for err in st.session_state.live_errors:
                    st.error(err)
            else:
                st.markdown("<h3 style='margin-top:10px;'><i class='bx bx-check-circle' style='color:green;'></i> Rule Checker: Passed</h3>", unsafe_allow_html=True)
                st.info("No deterministic errors found.")
                
        with col_res2:
            st.markdown("<h3 style='margin-top:10px;'><i class='bx bx-bot' style='color:#6c7a89;'></i> AI Diagnosis:</h3>", unsafe_allow_html=True)
            if "error" in st.session_state.ai_result:
                st.error(f"AI Failed: {st.session_state.ai_result['error']}")
            else:
                st.json(st.session_state.ai_result)
        
        st.divider()
        st.subheader("👩‍💻 Human Review & Correction")
        st.caption("If the AI was wrong, correct it here before saving to the database.")
        
        final_status = st.selectbox("Verify Status:", ["Accepted", "On Review", "Rejected"])
        final_reason = st.text_area("Correction/Reason:", placeholder="Why did you change it?")
        
        if st.button("⤓  Save to Database (CSV)", use_container_width=True):
            # Safely count rows, defaulting to 1 if file is missing OR completely empty
            try:
                next_id = len(pd.read_csv('data/ai_results.csv')) + 1
            except (FileNotFoundError, pd.errors.EmptyDataError):
                next_id = 1
                
            new_row = {
                'case_id': f"LIVE-{next_id}",
                'symptom': st.session_state.live_symptom,
                'topology_note': "Live User Input",
                'show_command_output': st.session_state.live_output,
                'expected_fault': final_reason,
                'osi_layer': st.session_state.ai_result.get('osi_layer', 'Unknown'),
                'issue_type': st.session_state.ai_result.get('probable_category', 'Live'),
                'severity': 'Unknown',
                'ai_root_cause': st.session_state.ai_result.get('root_cause', ''),
                'ai_confidence': st.session_state.ai_result.get('confidence', ''),
                'ai_evidence': st.session_state.ai_result.get('evidence_quoted', ''),
                'ai_next_command': st.session_state.ai_result.get('next_command', ''),
                'ai_fix_steps': st.session_state.ai_result.get('fix_steps', ''),
                'human_decision': final_status,
                'human_correction': final_reason,
                'verification_status': 'VERIFIED' if final_status == 'Accepted' else 'CORRECTED'
            }
            
            try:
                os.makedirs("data", exist_ok=True)
                with open("data/ai_results.csv", 'a', newline='', encoding='utf-8') as f:
                    writer = csv.DictWriter(f, fieldnames=new_row.keys())
                    if f.tell() == 0:
                        writer.writeheader()
                    writer.writerow(new_row)
                st.success("Saved to database! Check the Historical tab.")
                st.cache_data.clear() 
                
                del st.session_state.ai_result
                del st.session_state.live_errors
                st.rerun()
            except Exception as e:
                st.error(f"Failed to save to CSV: {e}")

# ==========================================
# TAB 2: HISTORICAL USER TRIAGE REVIEW
# ==========================================
with tab2:
    st.markdown("### 📂 Historical Live Triage Review")
    st.caption("View the full diagnostic lifecycle of your past live inputs: Context -> AI Analysis -> Human Correction.")
    
    live_data = st.session_state.data[
        st.session_state.data['case_id'].astype(str).str.startswith("LIVE-", na=False)
    ]

    if live_data.empty:
        st.info("No live triage cases saved yet. Use the 'Live Network Triage' tab to start.")
    else:
        with st.container():
            # --- COLUMN HEADERS ---
            h1, h2, h3, h4, h5 = st.columns([0.35, 0.75, 1.5, 0.75, 0.75])
            header_style = "color: #1e3a8a; font-size: 13px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;"
            
            with h1: st.markdown(f'<span style="{header_style}">Case ID</span>', unsafe_allow_html=True)
            with h2: st.markdown(f'<span style="{header_style}">Category</span>', unsafe_allow_html=True)
            with h3: st.markdown(f'<span style="{header_style}">AI Diagnosis</span>', unsafe_allow_html=True)
            with h4: st.markdown(f'<span style="{header_style}">Status</span>', unsafe_allow_html=True)
            with h5: st.markdown(f'<span style="{header_style}">Details</span>', unsafe_allow_html=True)

            for index, row in live_data.iterrows():
                status = row.get('human_decision', 'Pending')
                
                c1, c2, c3, c4, c5 = st.columns([0.35, 0.75, 1.5, 0.75, 0.75])
                
                with c1:
                    st.write(f"**{row['case_id']}**")
                with c2:
                    st.write(row.get('issue_type', 'Unknown'))
                    
                with c3:
                    ai_fault_full = str(row.get('ai_root_cause', 'No AI output'))
                    if len(ai_fault_full) > 60:
                        ai_fault_short = ai_fault_full[:60] + "..."
                        st.caption(ai_fault_short)
                        with st.expander("▸ more"):
                            st.write(ai_fault_full)
                    else:
                        st.write(ai_fault_full)
                        
                with c4:
                    if status == 'Accepted' or status == 'VERIFIED': 
                        st.success("✅ **Human Review:** Accepted. No correction required.")
                    elif status in ['On Review', 'CORRECTED']: 
                        st.error(f"**Decision:** `{status}`\n\n📝 *{row.get('human_correction', '')}*")
                    elif status == 'Rejected': 
                        st.error(f"**Decision:** `{status}`")
                    else: 
                        st.warning(f"**Decision:** `{status}`")
                        
                with c5:
                    with st.popover("✏️ View Review"):
                        st.markdown(f"**Original Symptom:**\n\n{row.get('symptom', 'No symptom provided.')}")
                        with st.container(border=True, height=200):
                            st.caption(f"**Original CLI Output:**\n\n{row.get('show_command_output', 'No output provided.')}")
            
            st.markdown('</div>', unsafe_allow_html=True)