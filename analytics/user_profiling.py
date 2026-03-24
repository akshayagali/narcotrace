"""
User Risk Profiling Module
Tracks individual user behavior and assigns risk scores
"""

import pandas as pd
import os
from datetime import datetime, timedelta

def load_all_messages():
    """Load all message data"""
    data_frames = []
    
    if os.path.exists('data/live_messages.csv'):
        df_live = pd.read_csv('data/live_messages.csv', encoding='utf-8-sig')
        data_frames.append(df_live)
    
    if os.path.exists('data/synthetic_data.csv'):
        df_synthetic = pd.read_csv('data/synthetic_data.csv', encoding='utf-8-sig')
        data_frames.append(df_synthetic)
    
    if data_frames:
        return pd.concat(data_frames, ignore_index=True)
    
    return pd.DataFrame()

def calculate_user_risk_score(user_df):
    """
    Calculate risk score (0-100) for a user based on:
    - Number of high-risk messages (40%)
    - Frequency of activity (30%)
    - Recent activity (30%)
    """
    total_messages = len(user_df)
    high_risk_count = len(user_df[user_df['risk_label'] == 'high'])
    medium_risk_count = len(user_df[user_df['risk_label'] == 'medium'])
    
    # Component 1: Risk message ratio (40 points max)
    risk_ratio = (high_risk_count * 2 + medium_risk_count) / max(total_messages, 1)
    risk_score_component = min(risk_ratio * 40, 40)
    
    # Component 2: Activity frequency (30 points max)
    # More messages = higher score
    frequency_score = min(total_messages * 2, 30)
    
    # Component 3: Recent activity (30 points max)
    # Check if user was active in last 7 days
    if 'timestamp' in user_df.columns:
        try:
            user_df['timestamp'] = pd.to_datetime(user_df['timestamp'])
            recent_date = datetime.now() - timedelta(days=7)
            recent_messages = len(user_df[user_df['timestamp'] > recent_date])
            recent_score = min(recent_messages * 3, 30)
        except:
            recent_score = 0
    else:
        recent_score = 0
    
    total_score = risk_score_component + frequency_score + recent_score
    return min(int(total_score), 100)

def get_user_profiles():
    """Generate risk profiles for all users"""
    df = load_all_messages()
    
    if df.empty:
        return pd.DataFrame()
    
    profiles = []
    
    for username in df['username'].unique():
        user_df = df[df['username'] == username]
        
        total_messages = len(user_df)
        high_risk = len(user_df[user_df['risk_label'] == 'high'])
        medium_risk = len(user_df[user_df['risk_label'] == 'medium'])
        low_risk = len(user_df[user_df['risk_label'] == 'low'])
        
        risk_score = calculate_user_risk_score(user_df)
        
        # Determine threat level
        if risk_score >= 70:
            threat_level = "CRITICAL"
        elif risk_score >= 50:
            threat_level = "HIGH"
        elif risk_score >= 30:
            threat_level = "MEDIUM"
        else:
            threat_level = "LOW"
        
        # Get latest activity
        if 'timestamp' in user_df.columns:
            try:
                user_df['timestamp'] = pd.to_datetime(user_df['timestamp'])
                last_activity = user_df['timestamp'].max()
            except:
                last_activity = "N/A"
        else:
            last_activity = "N/A"
        
        profiles.append({
            'username': username,
            'risk_score': risk_score,
            'threat_level': threat_level,
            'total_messages': total_messages,
            'high_risk_messages': high_risk,
            'medium_risk_messages': medium_risk,
            'low_risk_messages': low_risk,
            'last_activity': last_activity
        })
    
    profiles_df = pd.DataFrame(profiles)
    profiles_df = profiles_df.sort_values('risk_score', ascending=False)
    
    return profiles_df

def get_top_offenders(limit=10):
    """Get top N high-risk users"""
    profiles = get_user_profiles()
    return profiles.head(limit)

if __name__ == "__main__":
    print("🔍 Generating User Risk Profiles...\n")
    profiles = get_user_profiles()
    
    if not profiles.empty:
        print("📊 TOP 10 HIGH-RISK USERS:")
        print("=" * 80)
        for idx, row in profiles.head(10).iterrows():
            print(f"{idx+1}. {row['username']}")
            print(f"   Risk Score: {row['risk_score']}/100 | Threat: {row['threat_level']}")
            print(f"   Messages: {row['total_messages']} (🔴 {row['high_risk_messages']} high-risk)")
            print()
    else:
        print("No data available.")