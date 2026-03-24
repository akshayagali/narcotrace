"""
Time-Based Pattern Analysis
Identifies peak hours and days for drug activity
"""

import pandas as pd
import os
from datetime import datetime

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

def analyze_hourly_patterns():
    """Analyze activity by hour of day"""
    df = load_all_messages()
    
    if df.empty or 'timestamp' not in df.columns:
        return pd.DataFrame()
    
    df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
    df['hour'] = df['timestamp'].dt.hour
    
    hourly_stats = df.groupby(['hour', 'risk_label']).size().unstack(fill_value=0)
    hourly_stats['total'] = hourly_stats.sum(axis=1)
    
    return hourly_stats

def analyze_daily_patterns():
    """Analyze activity by day of week"""
    df = load_all_messages()
    
    if df.empty or 'timestamp' not in df.columns:
        return pd.DataFrame()
    
    df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
    df['day_name'] = df['timestamp'].dt.day_name()
    
    # Order days
    day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    df['day_name'] = pd.Categorical(df['day_name'], categories=day_order, ordered=True)
    
    daily_stats = df.groupby(['day_name', 'risk_label']).size().unstack(fill_value=0)
    daily_stats['total'] = daily_stats.sum(axis=1)
    
    return daily_stats

def get_peak_hours(top_n=5):
    """Get peak activity hours"""
    hourly = analyze_hourly_patterns()
    
    if hourly.empty:
        return []
    
    if 'high' in hourly.columns:
        peak = hourly.nlargest(top_n, 'high')
        return peak.index.tolist()
    
    return []

def get_peak_days(top_n=3):
    """Get peak activity days"""
    daily = analyze_daily_patterns()
    
    if daily.empty:
        return []
    
    if 'high' in daily.columns:
        peak = daily.nlargest(top_n, 'high')
        return peak.index.tolist()
    
    return []

if __name__ == "__main__":
    print("📊 TIME-BASED ANALYSIS\n")
    
    print("⏰ HOURLY PATTERNS:")
    print("=" * 60)
    hourly = analyze_hourly_patterns()
    if not hourly.empty:
        print(hourly)
        print(f"\n🔴 Peak Hours: {get_peak_hours()}")
    else:
        print("No data available")
    
    print("\n📅 DAILY PATTERNS:")
    print("=" * 60)
    daily = analyze_daily_patterns()
    if not daily.empty:
        print(daily)
        print(f"\n🔴 Peak Days: {get_peak_days()}")
    else:
        print("No data available")