import pandas as pd
import numpy as np
import sqlite3
import os

# Set random seed for reproducible, audit-ready data generation
np.random.seed(42)

def build_financial_datastack():
    print("🚀 Running Financial DataStack Engine (Branch 2 - Commercial Only)...")
    
    # 1. Load baseline FPO directory or generate fallback structure
    fpo_file = 'data/fpo_directory_multi_region.csv'
    if os.path.exists(fpo_file):
        df_fpo = pd.read_csv(fpo_file)
    else:
        n_records = 1252
        df_fpo = pd.DataFrame({
            'fpo_id': [f"FPO-IND-2026-{i+1:04d}" for i in range(n_records)],
            'regional_zone': np.random.choice(['EAST_NE', 'WEST_CENTRAL', 'NORTH_HIMALAYAN', 'SOUTH_ISLANDS'], size=n_records),
            'member_count': np.random.randint(120, 1200, size=n_records),
            'cultivated_area_ha': np.round(np.random.uniform(150, 950, size=n_records), 2),
            'composite_score': np.random.randint(55, 98, size=n_records)
        })

    n_fpos = len(df_fpo)
    
    # 2. Commercial Financial Metrics
    turnover_per_ha = np.random.uniform(85000, 210000, size=n_fpos)
    annual_turnover_inr = np.round(df_fpo['cultivated_area_ha'] * turnover_per_ha, 2)
    
    # Bulk input cost savings (8% to 18% savings on seeds, fertilizers, crop protection)
    input_savings_pct = np.random.uniform(0.08, 0.18, size=n_fpos)
    input_cost_savings_inr = np.round(annual_turnover_inr * input_savings_pct, 2)
    
    # FPO Net Margin = 5% baseline trade commission + input savings retained
    fpo_trade_commission_inr = np.round(annual_turnover_inr * 0.05, 2)
    net_fpo_margin_inr = np.round(fpo_trade_commission_inr + input_cost_savings_inr, 2)

    df_financials = pd.DataFrame({
        'fpo_id': df_fpo['fpo_id'],
        'regional_zone': df_fpo['regional_zone'],
        'member_count': df_fpo['member_count'],
        'cultivated_area_ha': df_fpo['cultivated_area_ha'],
        'annual_turnover_inr': annual_turnover_inr,
        'input_cost_savings_inr': input_cost_savings_inr,
        'fpo_trade_commission_inr': fpo_trade_commission_inr,
        'net_fpo_margin_inr': net_fpo_margin_inr
    })

    # 3. Human-in-the-Loop Operational Audit Flags
    audit_flags = []
    for idx, row in df_financials.iterrows():
        members = row['member_count']
        
        # Rule A: High turnover (>₹1.5 Cr) with low member base (<200 members)
        if row['annual_turnover_inr'] > 15000000 and members < 200:
            audit_flags.append({
                'fpo_id': row['fpo_id'],
                'regional_zone': row['regional_zone'],
                'flag_code': 'FLAG_HIGH_TURNOVER_LOW_MEMBERS',
                'severity': 'HIGH',
                'reason': 'High turnover (>₹1.5 Cr) with under 200 members. Verify aggregated trade receipts.'
            })
        # Rule B: Small member count (<250) claiming high input savings (>₹10 Lakhs)
        elif members < 250 and row['input_cost_savings_inr'] > 1000000:
            audit_flags.append({
                'fpo_id': row['fpo_id'],
                'regional_zone': row['regional_zone'],
                'flag_code': 'FLAG_INPUT_SAVINGS_OUTLIER',
                'severity': 'MEDIUM',
                'reason': 'Outlier input savings (>₹10L) relative to member scale. Audit vendor invoices.'
            })
        # Rule C: Large land base (>600 Ha) with low trade margin (<₹5 Lakhs)
        elif row['cultivated_area_ha'] > 600 and row['net_fpo_margin_inr'] < 500000:
            audit_flags.append({
                'fpo_id': row['fpo_id'],
                'regional_zone': row['regional_zone'],
                'flag_code': 'FLAG_UNDERMONETIZED_LAND_BASE',
                'severity': 'LOW',
                'reason': 'Extensive area (>600 Ha) producing low FPO net margin. Commercial restructuring target.'
            })

    df_flags = pd.DataFrame(audit_flags)

    # 4. Save Outputs
    os.makedirs('data', exist_ok=True)
    df_financials.to_csv('data/pan_india_marketplace_financials.csv', index=False)
    df_flags.to_csv('data/human_review_flags.csv', index=False)

    conn = sqlite3.connect('data/agri_master_datastack.db')
    df_financials.to_sql('marketplace_financials', conn, if_exists='replace', index=False)
    df_flags.to_sql('human_review_flags', conn, if_exists='replace', index=False)
    conn.close()

    print(f"✅ Commercial Financial DataStack generated: {len(df_financials)} records")
    print(f"⚠️ Flagged Audit Exceptions: {len(df_flags)} operational records")

if __name__ == '__main__':
    build_financial_datastack()
