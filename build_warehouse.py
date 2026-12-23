"""Build aggregate-only credit-risk warehouse from official UCI data."""
import argparse, csv, hashlib, io, sqlite3, zipfile
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parent
SOURCE_URL='https://archive.ics.uci.edu/static/public/350/default%2Bof%2Bcredit%2Bcard%2Bclients.zip'
VIEWS=['portfolio_summary','monthly_monitor','risk_by_stage','risk_by_limit','risk_matrix','roll_matrix','migration_trend']
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--source',type=Path,default=ROOT/'data/raw/uci_credit_card.zip')
    p.add_argument('--output',type=Path,default=ROOT/'outputs')
    args=p.parse_args()
    args.output.mkdir(exist_ok=True,parents=True)
    with zipfile.ZipFile(args.source) as z:
        xls=[n for n in z.namelist() if n.endswith('.xls')]
        if len(xls)!=1: raise ValueError('Expected exactly one original .xls')
        df=pd.read_excel(io.BytesIO(z.read(xls[0])),header=1)
    if df.shape!=(30000,25) or df.isna().any().any(): raise ValueError(f'Unexpected source shape/nulls: {df.shape}')
    df.columns=[c.lower().replace(' ','_') for c in df.columns]
    df=df.rename(columns={'default_payment_next_month':'default_next_month'})
    df=df.drop(columns=['sex','education','marriage','age'])
    with sqlite3.connect(':memory:') as con:
        df.to_sql('raw_card',con,index=False)
        for script in ('01_model.sql','02_marts.sql'):
            con.executescript((ROOT/'sql'/script).read_text())
        quality=con.execute((ROOT/'sql/03_quality.sql').read_text()).fetchall()
        with (args.output/'quality_checks.csv').open('w',newline='') as f:
            writer=csv.writer(f);writer.writerow(['check_name','failures']);writer.writerows(quality)
        if any(n!=0 for _,n in quality): raise RuntimeError(f'Quality checks failed: {quality}')
        wh=args.output/'risk_warehouse.sqlite'
        if wh.exists(): wh.unlink()
        with sqlite3.connect(wh) as dest:
            for table in VIEWS:
                frame=pd.read_sql_query(f'SELECT * FROM {table}',con)
                frame.to_sql(table,dest,index=False)
                frame.to_csv(args.output/f'{table}.csv',index=False)
                print(table,frame.shape)
        print('SHA256 input:',hashlib.sha256(args.source.read_bytes()).hexdigest())
        print('Summary:',con.execute('SELECT * FROM portfolio_summary').fetchone())
        print('13/13 quality checks passed.')
if __name__=='__main__':main()
