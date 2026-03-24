"""
NARCOTRACE DASHBOARD - CLEAN WITH ANALYTICS
Simple design + User Profiling + Time Analysis
"""

import streamlit as st
import pandas as pd
import os
import sys
from datetime import datetime
import re

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

# Import analytics modules (optional - won't break if not available)
try:
    from analytics.user_profiling import get_user_profiles
    USER_PROFILING_AVAILABLE = True
except:
    USER_PROFILING_AVAILABLE = False

try:
    from analytics.time_analysis import analyze_hourly_patterns, analyze_daily_patterns, get_peak_hours, get_peak_days
    TIME_ANALYSIS_AVAILABLE = True
except:
    TIME_ANALYSIS_AVAILABLE = False

# ============================================
# PAGE CONFIG
# ============================================

st.set_page_config(
    page_title="NarcoTrace Dashboard",
    page_icon="🚨",
    layout="wide"
)

# ============================================
# HELPER FUNCTIONS
# ============================================

def extract_emojis(text):
    """Extract all emojis from text"""
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"
        "\U0001F300-\U0001F5FF"
        "\U0001F680-\U0001F6FF"
        "\U0001F1E0-\U0001F1FF"
        "\U00002702-\U000027B0"
        "\U000024C2-\U0001F251"
        "]+", 
        flags=re.UNICODE
    )
    emojis = emoji_pattern.findall(text)
    return ' '.join(emojis) if emojis else ''

def load_data():
    """Load data from CSV files"""
    data_frames = []
    
    if os.path.exists('data/live_messages.csv'):
        df_live = pd.read_csv('data/live_messages.csv', encoding='utf-8-sig')
        data_frames.append(df_live)
    
    if os.path.exists('data/synthetic_data.csv'):
        df_synthetic = pd.read_csv('data/synthetic_data.csv', encoding='utf-8-sig')
        data_frames.append(df_synthetic)
    
    if data_frames:
        df = pd.concat(data_frames, ignore_index=True)
        df['detected_emojis'] = df['message_text'].apply(extract_emojis)
        return df
    
    return pd.DataFrame()

def get_risk_color(risk_level):
    """Return color based on risk level"""
    colors = {
        'high': '#FF4B4B',
        'medium': '#FFA500',
        'low': '#00D26A'
    }
    return colors.get(risk_level.lower(), '#808080')

def get_threat_color(threat_level):
    """Return color for threat level"""
    colors = {
        'CRITICAL': '#8B0000',
        'HIGH': '#FF4B4B',
        'MEDIUM': '#FFA500',
        'LOW': '#00D26A'
    }
    return colors.get(threat_level, '#808080')

# ============================================
# MAIN DASHBOARD
# ============================================

def main():
    # Header
    st.title("🚨 NarcoTrace Dashboard")
    st.markdown("### Real-Time Drug Activity Monitoring System")
    
    # Load data
    df = load_data()
    
    if df.empty:
        st.warning("⚠️ No data available. Start the Telegram bot to collect messages.")
        st.info("Run: `py -3.10 ingestion/telegram_bot.py`")
        return
    
    # ============================================
    # STATISTICS ROW
    # ============================================
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Total Messages", len(df))
    
    with col2:
        high_risk = len(df[df['risk_label'] == 'high'])
        st.metric("🔴 High Risk", high_risk)
    
    with col3:
        medium_risk = len(df[df['risk_label'] == 'medium'])
        st.metric("🟡 Medium Risk", medium_risk)
    
    with col4:
        low_risk = len(df[df['risk_label'] == 'low'])
        st.metric("🟢 Low Risk", low_risk)
    
    st.markdown("---")
    
    # ============================================
    # USER RISK PROFILING SECTION
    # ============================================
    
    if USER_PROFILING_AVAILABLE:
        st.header("👤 User Risk Profiling")
        
        try:
            profiles_df = get_user_profiles()
            
            if not profiles_df.empty:
                # Display top 10 users
                for idx, row in profiles_df.head(10).iterrows():
                    col1, col2, col3, col4, col5 = st.columns([0.5, 2, 1.5, 1.5, 1.5])
                    
                    with col1:
                        st.markdown(f"**#{idx + 1}**")
                    
                    with col2:
                        st.markdown(f"**{row['username']}**")
                    
                    with col3:
                        score = row['risk_score']
                        color = get_threat_color(row['threat_level'])
                        st.markdown(f"<div style='background-color: {color}; color: white; padding: 8px; border-radius: 5px; text-align: center;'><b>{score}/100</b></div>", unsafe_allow_html=True)
                    
                    with col4:
                        threat = row['threat_level']
                        st.markdown(f"<div style='background-color: {get_threat_color(threat)}; color: white; padding: 8px; border-radius: 5px; text-align: center;'><b>{threat}</b></div>", unsafe_allow_html=True)
                    
                    with col5:
                        st.markdown(f"**Messages:** {row['total_messages']}")
                        st.markdown(f"🔴 **High-Risk:** {row['high_risk_messages']}")
                    
                    st.markdown("---")
            else:
                st.info("📊 Not enough data for user profiling yet.")
        
        except Exception as e:
            st.error(f"Error: {e}")
        
        st.markdown("---")
    
    # ============================================
    # TIME-BASED ANALYSIS SECTION
    # ============================================
    
    if TIME_ANALYSIS_AVAILABLE:
        st.header("⏰ Time-Based Pattern Analysis")
        
        try:
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("📊 Activity by Hour")
                
                hourly_df = analyze_hourly_patterns()
                
                if not hourly_df.empty:
                    st.bar_chart(hourly_df[['high', 'medium', 'low']] if all(col in hourly_df.columns for col in ['high', 'medium', 'low']) else hourly_df)
                    
                    peak_hours = get_peak_hours(5)
                    if peak_hours:
                        st.success(f"🔴 Peak Hours: {', '.join([f'{h}:00' for h in peak_hours])}")
                else:
                    st.info("Not enough timestamp data")
            
            with col2:
                st.subheader("📅 Activity by Day")
                
                daily_df = analyze_daily_patterns()
                
                if not daily_df.empty:
                    st.bar_chart(daily_df[['high', 'medium', 'low']] if all(col in daily_df.columns for col in ['high', 'medium', 'low']) else daily_df)
                    
                    peak_days = get_peak_days(3)
                    if peak_days:
                        st.success(f"🔴 Peak Days: {', '.join(peak_days)}")
                else:
                    st.info("Not enough timestamp data")
        
        except Exception as e:
            st.error(f"Error: {e}")
        
        st.markdown("---")
    
    # ============================================
    # HIGH-RISK ALERTS SECTION
    # ============================================
    
    st.header("🔴 High-Risk Alerts")
    
    high_risk_df = df[df['risk_label'] == 'high'].sort_values('timestamp', ascending=False)
    
    if len(high_risk_df) > 0:
        st.markdown(f"**{len(high_risk_df)} high-risk messages detected**")
        
        # Display as table
        for idx, row in high_risk_df.head(20).iterrows():
            col1, col2, col3, col4, col5 = st.columns([1, 2, 3, 2, 1])
            
            with col1:
                st.markdown(f"**{row.get('username', 'Unknown')}**")
            
            with col2:
                st.markdown(f"`{row['message_text']}`")
            
            with col3:
                emojis = row.get('detected_emojis', '')
                if emojis:
                    st.markdown(f"🎯 **Detected:** {emojis}")
                else:
                    st.markdown("_No emojis detected_")
            
            with col4:
                st.markdown(f"<span style='color: {get_risk_color('high')}'>**HIGH** 🔴</span>", unsafe_allow_html=True)
            
            with col5:
                timestamp = row.get('timestamp', 'N/A')
                if isinstance(timestamp, str):
                    try:
                        time_only = timestamp.split(' ')[1]
                        st.markdown(f"🕐 {time_only}")
                    except:
                        st.markdown(f"🕐 {timestamp}")
                else:
                    st.markdown("🕐 N/A")
            
            st.markdown("---")
    else:
        st.success("✅ No high-risk messages detected")
    
    # ============================================
    # MEDIUM-RISK ALERTS SECTION
    # ============================================
    
    st.header("🟡 Medium-Risk Alerts (Distress Signals)")
    
    medium_risk_df = df[df['risk_label'] == 'medium'].sort_values('timestamp', ascending=False)
    
    if len(medium_risk_df) > 0:
        st.markdown(f"**{len(medium_risk_df)} distress signals detected**")
        
        for idx, row in medium_risk_df.head(10).iterrows():
            col1, col2, col3, col4 = st.columns([1, 3, 2, 1])
            
            with col1:
                st.markdown(f"**{row.get('username', 'Unknown')}**")
            
            with col2:
                st.markdown(f"`{row['message_text']}`")
            
            with col3:
                st.markdown(f"<span style='color: {get_risk_color('medium')}'>**MEDIUM** 🟡</span>", unsafe_allow_html=True)
            
            with col4:
                timestamp = row.get('timestamp', 'N/A')
                if isinstance(timestamp, str):
                    try:
                        time_only = timestamp.split(' ')[1]
                        st.markdown(f"🕐 {time_only}")
                    except:
                        st.markdown(f"🕐 {timestamp}")
                else:
                    st.markdown("🕐 N/A")
            
            st.markdown("---")
    else:
        st.info("ℹ️ No distress signals detected")
    
    # ============================================
    # ALL MESSAGES TABLE
    # ============================================
    
    st.header("📊 All Messages")
    
    # Display full data table
    display_df = df[['timestamp', 'username', 'message_text', 'detected_emojis', 'risk_label']].copy()
    display_df = display_df.sort_values('timestamp', ascending=False)
    
    st.dataframe(
        display_df.head(50),
        use_container_width=True,
        height=400
    )
    
    # ============================================
    # DOWNLOAD SECTION
    # ============================================
    
    st.markdown("---")
    st.header("📥 Download Data")
    
    col1, col2 = st.columns(2)
    
    with col1:
        csv = df.to_csv(index=False, encoding='utf-8-sig')
        st.download_button(
            label="⬇️ Download Filtered Data (CSV)",
            data=csv,
            file_name=f"narcotrace_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )
    
    with col2:
        high_risk_csv = high_risk_df.to_csv(index=False, encoding='utf-8-sig')
        st.download_button(
            label="⬇️ Download High-Risk Only (CSV)",
            data=high_risk_csv,
            file_name=f"high_risk_alerts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )
    
    # ============================================
    # FOOTER
    # ============================================
    
    st.markdown("---")
    st.caption(f"Last updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | NarcoTrace v2.0")

# ============================================
# RUN APP
# ============================================

if __name__ == "__main__":
    main()