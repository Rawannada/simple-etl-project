import datetime
import requests
import pandas as pd
from bs4 import BeautifulSoup
import sqlite3

def log_progress(message):
    timestamp_format = '%Y-%b-%d-%H:%M:%S'
    now = datetime.datetime.now()
    timestamp = now.strftime(timestamp_format)
    with open("code_log.txt", "a") as f:
        f.write(timestamp + ' : ' + message + '\n')

def extract(url):
    log_progress("Extraction started")
    html_page = requests.get(url).text
    data = BeautifulSoup(html_page, 'html.parser')
    df = pd.DataFrame(columns=["Name", "MC_USD_Billion"])
    tables = data.find_all('tbody')
    rows = tables[2].find_all('tr')
    for row in rows:
        col = row.find_all('td')
        if len(col) >= 3:
            bank_name = col[1].get_text().strip()
            market_cap_str = col[2].get_text().strip().replace(',', '')
            try:
                market_cap = float(market_cap_str)
                df1 = pd.DataFrame({"Name": [bank_name], "MC_USD_Billion": [market_cap]})
                df = pd.concat([df, df1], ignore_index=True)
            except ValueError:
                continue
    log_progress("Extraction completed")
    return df

def transform(df, csv_path):
    log_progress("Transformation started")
    df_rates = pd.read_csv(csv_path)
    rates = df_rates.set_index('Currency').to_dict()['Rate']
    df['MC_GBP_Billion'] = [round(x * rates['GBP'], 2) for x in df['MC_USD_Billion']]
    df['MC_EUR_Billion'] = [round(x * rates['EUR'], 2) for x in df['MC_USD_Billion']]
    df['MC_INR_Billion'] = [round(x * rates['INR'], 2) for x in df['MC_USD_Billion']]
    log_progress("Transformation completed")
    return df

def load_to_csv(df, output_path):
    log_progress("Loading to CSV started")
    df.to_csv(output_path, index=False)
    log_progress("Loading to CSV completed")

def load_to_db(df, sql_connection, table_name):
    log_progress("Loading to Database started")
    df.to_sql(table_name, sql_connection, if_exists='replace', index=False)
    log_progress("Loading to Database completed")

def run_queries(query_statement, sql_connection):
    log_progress(f"Running query: {query_statement}")
    query_output = pd.read_sql(query_statement, sql_connection)
    print(query_statement)
    print(query_output)
    log_progress("Query execution completed")

url = "https://web.archive.org/web/20230908091635/https://en.wikipedia.org/wiki/List_of_largest_banks"
csv_path = "exchange_rate.csv"
output_csv_path = "./Largest_banks_data.csv"
db_name = "Banks.db"
table_name = "Largest_banks"

log_progress('Preliminaries complete. Initiating ETL process')

df_extracted = extract(url)
df_transformed = transform(df_extracted, csv_path)
load_to_csv(df_transformed, output_csv_path)

conn = sqlite3.connect(db_name)
load_to_db(df_transformed, conn, table_name)

# Task 6: Queries
run_queries("SELECT * FROM Largest_banks", conn)
run_queries("SELECT AVG(MC_GBP_Billion) FROM Largest_banks", conn)
run_queries("SELECT Name FROM Largest_banks LIMIT 5", conn)

conn.close()
log_progress('ETL process complete. Database connection closed.')