import streamlit as st
import pandas as pd
import time
import uuid
import random
import altair as alt
from datetime import datetime
from db_manager import DatabaseManager
from predict import predict_wait_time

# Page Config
st.set_page_config(
    page_title="Hospital Queue AI",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CUSTOM CSS FOR "COMMAND CENTER" LOOK ---
st.markdown("""
<style>
    /* Global Background */
    .stApp {
        background-color: #0F172A; /* Slate 900 */
    }

    /* KPI Cards - Glassmorphism */
    div[data-testid="stMetric"] {
        background: rgba(30, 41, 59, 0.7); /* Slate 800 transparent */
        border: 1px solid #334155;
        backdrop-filter: blur(10px);
        padding: 15px;
        border-radius: 12px;
        border-left: 4px solid #3B82F6; /* Blue 500 */
    }
    
    /* Active Queue Table Styling */
    div[data-testid="stDataFrame"] {
        border: 1px solid #334155;
        border-radius: 8px;
        overflow: hidden;
    }

    /* Headers */
    h1 {
        color: #F8FAFC;
        font-family: 'Inter', sans-serif;
        font-weight: 700 !important;
        letter-spacing: -1px;
    }
    h2, h3 {
        color: #94A3B8; /* Slate 400 */
    }
    
    /* Custom Alert Box */
    .alert-box {
        padding: 1rem;
        border-radius: 0.5rem;
        margin-bottom: 1rem;
        font-weight: 600;
        display: flex;
        align-items: center;
        gap: 0.5rem;
    }
    .alert-critical { background-color: #450A0A; border: 1px solid #EF4444; color: #FECACA; }
    .alert-warning { background-color: #422006; border: 1px solid #F59E0B; color: #FDE68A; }

</style>
""", unsafe_allow_html=True)

# Initialize DB
db = DatabaseManager()

# --- SIDEBAR: TRIAGE STATION ---
with st.sidebar:
    st.image("https://img.icons8.com/color/96/hospital-2.png", width=60)
    st.title("Triage Station")
    st.caption("Patient Intake & Control")
    
    with st.container(border=True):
        st.markdown("#### ➕ New Patient")
        with st.form("checkin_form", clear_on_submit=True):
            p_name = st.text_input("Full Name", placeholder="e.g. Sarah Connor")
            
            p_modality = st.selectbox("Modality", ["Consultation", "MRI", "CT"])
            p_department = st.selectbox("Department", ["General", "Thoracic", "Pediatric", "Neuro", "Abdominal", "Vascular", "Cardiac", "MSK"])
            
            st.markdown("---")
            st.markdown("---")
            # Stack vertically to prevent text wrapping in narrow sidebar
            p_emergency = st.checkbox("Emergency", value=False)
            p_contrast = st.checkbox("Contrast", value=False)
            
            submitted = st.form_submit_button("Check In", type="primary", use_container_width=True)
            
            if submitted and p_name:
                active = db.get_active_patients()
                q_len = len(active) if active else 0
                wait_time = predict_wait_time(
                    modality=p_modality,
                    department=p_department,
                    is_emergency=p_emergency,
                    current_queue=q_len,
                    contrast_queue=1 if p_contrast else 0,
                    avg_age=45
                )
                new_p = {
                    'patient_id': str(uuid.uuid4())[:8],
                    'patient_name': p_name,
                    'arrival_time': datetime.now(),
                    'patient_type': 'Emergency' if p_emergency else 'Scheduled',
                    'modality': p_modality,
                    'department': p_department,
                    'predicted_wait_minutes': wait_time
                }
                db.add_patient(new_p)
                st.toast(f"✅ Checked in: {p_name}")

# --- DATA LOADING ---
def load_data():
    """Fetch active patients and stats."""
    data = db.get_active_patients()
    stats = db.get_queue_stats()
    
    if not data:
        return pd.DataFrame(), pd.DataFrame(stats)
    
    df = pd.DataFrame(data)
    
    # Calculate Real-Time Elapsed Wait
    now = datetime.now()
    df['elapsed_wait_minutes'] = (now - df['arrival_time']).dt.total_seconds() / 60
    
    # Alert Logic
    df['status_color'] = df.apply(
        lambda x: 'critical' if x['elapsed_wait_minutes'] > (x['predicted_wait_minutes'] + 15)
        else 'warning' if x['elapsed_wait_minutes'] > x['predicted_wait_minutes']
        else 'normal', axis=1
    )
    
    # Status Display Mapping (Database Code -> Emoji)
    df['status_display'] = df['status'].apply(
        lambda x: '🟢 With Doctor' if x == 'WITH_DOCTOR' else '🟡 Waiting'
    )
    
    return df, pd.DataFrame(stats)

# --- MAIN DASHBOARD LAYOUT ---

# Header
c_head_1, c_head_2 = st.columns([3, 1])
with c_head_1:
    st.title("MediFlow Command Center")
    st.caption(f"Real-time Hospital Operations • {datetime.now().strftime('%A, %d %B %Y')}")
with c_head_2:
    if st.button("🔄 Force Refresh", use_container_width=True):
        st.rerun()

# Fetch Data
try:
    df_queue, df_stats = load_data()
    
    # --- 1. HUD (Heads Up Display) ---
    k1, k2, k3, k4 = st.columns(4)
    
    total_q = len(df_queue) if not df_queue.empty else 0
    avg_wait = df_queue['predicted_wait_minutes'].mean() if not df_queue.empty else 0
    emergency_cnt = len(df_queue[df_queue['patient_type'] == 'Emergency']) if not df_queue.empty else 0
    
    crit_cnt = len(df_queue[df_queue['status_color'] == 'critical']) if not df_queue.empty else 0
    
    k1.metric("Active Patients", total_q, delta="Live Queue")
    k2.metric("Est. Wait Time", f"{avg_wait:.0f} min", delta="Avg across depts")
    k3.metric("Emergencies", emergency_cnt, delta="High Priority", delta_color="inverse")
    k4.metric("Breach Risk", crit_cnt, delta="Patients > Target", delta_color="inverse" if crit_cnt > 0 else "normal")

    st.markdown("###")

    # --- 2. ALERT BANNER ---
    if avg_wait > 15 and not df_queue.empty:
        # Group by Modality + Department
        bottleneck = df_queue.groupby(['modality', 'department'])['predicted_wait_minutes'].mean().reset_index()
        worst = bottleneck.loc[bottleneck['predicted_wait_minutes'].idxmax()]
        
        worst_mod = worst['modality']
        worst_dept = worst['department']
        worst_wait = worst['predicted_wait_minutes']
        
        # Only alert if wait is high AND there is significant volume (e.g. > 3 patients)
        if worst_wait > 25 and len(df_queue) > 3:
             st.markdown(f"""
             <div class="alert-box alert-critical">
                <span>🚨</span> 
                <div>
                    <strong>CRITICAL BOTTLENECK DETECTED</strong><br>
                    {worst_dept} ({worst_mod}) is averaging {worst_wait:.0f} mins. Redirect 2 staff immediately.
                </div>
             </div>
             """, unsafe_allow_html=True)
        else:
             st.markdown(f"""
             <div class="alert-box alert-warning">
                <span>⚠️</span> 
                <div>
                    <strong>HIGH TRAFFIC WARNING</strong><br>
                    Load increasing in {worst_dept} ({worst_mod}). Standby for support.
                </div>
             </div>
             """, unsafe_allow_html=True)
    
    # --- 3. MAIN TABS ---
    tab_ops, tab_analytics = st.tabs(["📋 Operations Center", "📊 Analytics & Insights"])

    with tab_ops:
        st.subheader("📋 Triage Command Grid")
        
        if not df_queue.empty:
            # --- 1. URGENCY ALGORITHM ---
            # Helper for 'Is Emergency'
            df_queue['is_emergency_score'] = df_queue['patient_type'].apply(lambda x: 1000 if x == 'Emergency' else 0)
            
            # Helper for 'Contrast' 
            df_queue['urgency_score'] = df_queue['is_emergency_score'] + df_queue['predicted_wait_minutes']
            
            # Sort by Urgency (Highest first)
            df_queue = df_queue.sort_values('urgency_score', ascending=False)

            # --- 4. DIRECT ACTION (ID Column) ---
            st.dataframe(
                df_queue,
                column_order=("patient_id", "status_display", "status_color", "patient_name", "patient_type", "department", "modality", "predicted_wait_minutes", "arrival_time"),
                column_config={
                    "patient_id": st.column_config.TextColumn("🆔 Action ID", help="Copy this ID to 'Quick Complete'", width="small"),
                    "status_display": st.column_config.TextColumn("Current Status", width="small"),
                    "status_color": st.column_config.TextColumn("Risk", width="small"),
                    "patient_name": st.column_config.TextColumn("Patient Name", width="medium"),
                    "patient_type": st.column_config.TextColumn("Type", width="small"),
                    "department": st.column_config.TextColumn("Dept", width="small"),
                    "modality": st.column_config.TextColumn("Scan", width="small"),
                    "predicted_wait_minutes": st.column_config.ProgressColumn(
                        "Est. Wait",
                        format="%.0f m",
                        min_value=0,
                        max_value=60,
                    ),
                    "arrival_time": st.column_config.DatetimeColumn("Arrived", format="HH:mm"),
                },
                use_container_width=True,
                hide_index=True,
                height=500
            )
        else:
            st.info("Waiting room is clear. No active patients.")

    with tab_analytics:
        st.subheader("📊 Operational Analytics")
        
        c_charts_1, c_charts_2 = st.columns(2)
        
        with c_charts_1:
             st.markdown("#### Department Load")
             if not df_queue.empty:
                # Chart 1: Wait by Dept (Horizontal Bar)
                dept_stats = df_queue.groupby('department')['predicted_wait_minutes'].mean().reset_index()
                
                chart_dept = alt.Chart(dept_stats).mark_bar().encode(
                    x=alt.X('predicted_wait_minutes', title='Avg Wait (m)'),
                    y=alt.Y('department', sort='-x', title=None),
                    color=alt.Color('predicted_wait_minutes', scale=alt.Scale(scheme='blues'), legend=None),
                    tooltip=['department', 'predicted_wait_minutes']
                ).properties(height=300)
                st.altair_chart(chart_dept, use_container_width=True)
             else:
                st.caption("No data.")

        with c_charts_2:
             st.markdown("#### Patient Distribution")
             if not df_queue.empty:
                # Chart 2: Modality Donut
                mod_counts = df_queue['modality'].value_counts().reset_index()
                mod_counts.columns = ['modality', 'count']
                
                base = alt.Chart(mod_counts).encode(theta=alt.Theta("count", stack=True))
                pie = base.mark_arc(outerRadius=100).encode(
                    color=alt.Color("modality"),
                    order=alt.Order("count", sort="descending"),
                    tooltip=["modality", "count"]
                )
                text = base.mark_text(radius=120).encode(
                    text="count",
                    order=alt.Order("count", sort="descending"),
                    color=alt.value("white")
                )
                st.altair_chart((pie + text).properties(height=300), use_container_width=True)
             else:
                st.caption("No data.")

        # --- BOTTLENECK INTELLIGENCE MODULE ---
        st.divider()
        with st.container(border=True):
            st.subheader("🧠 Operational Intelligence Engine")
            if not df_queue.empty:
                # 1. Root Cause Analysis
                cause = []
                emergency_ratio = df_queue[df_queue['patient_type'] == 'Emergency'].shape[0] / len(df_queue)
                if emergency_ratio > 0.3:
                    cause.append(f"🔴 **High Emergency Rate**: {emergency_ratio:.0%} of patients are critical.")
                
                # Check for specific department surge
                dept_counts = df_queue['department'].value_counts()
                top_dept = dept_counts.index[0]
                if dept_counts.iloc[0] > (len(df_queue) * 0.4): # If one dept is > 40% of load
                    cause.append(f"🟠 **Department Surge**: **{top_dept}** accounts for {dept_counts.iloc[0]} patients.")

                # Contrast impact
                contrast_scans = df_queue[df_queue['modality'].isin(['MRI', 'CT'])].shape[0]
                if contrast_scans > 5:
                     cause.append(f"🟡 **Complex Scans**: {contrast_scans} patients waiting for MRI/CT (High Duration).")

                # General Volume Overload
                avg_wait = df_queue['predicted_wait_minutes'].mean()
                if avg_wait > 20: 
                     cause.append(f"📉 **System Overload**: Average wait ({avg_wait:.0f}m) exceeds capacity. Staffing inadequate for current volume.")
                elif len(df_queue) > 15:
                     cause.append(f"🟠 **High Volume**: {len(df_queue)} active patients in queue.")

                if not cause:
                    st.success("✅ Operations are balanced. No specific stressors detected.")
                else:
                    for c in cause:
                        st.markdown(c)
                    
                    st.markdown("---")
                    st.markdown("**💡 Admin Action Plan:**")
                    if "Emergency" in str(cause):
                        st.info("• Halt scheduled check-ins for 15 mins.\n• Re-route non-critical ambulance arrivals.")
                    if "Department" in str(cause):
                        st.info(f"• Page on-call **{top_dept}** residents.\n• Fast-track discharge for stable {top_dept} patients.")
                    if "Complex" in str(cause):
                        st.info("• Activate auxiliary scanner Protocol B.\n• Group similar scan types to reduce setup time.")
            else:
                 st.caption("Waiting for data analysis...")

except Exception as e:
    st.error(f"Render Error: {e}")

# Auto-Refresh Logic
time.sleep(1)
st.rerun()
