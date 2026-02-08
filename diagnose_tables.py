import mysql.connector
import json

# DB Configs
CENTRAL_CONF = {
    'host': 'localhost', 'user': 'root', 'password': 'Aditya@414', 'database': 'hospital_flow'
}
SOURCE_CONF = {
    'host': 'localhost', 'user': 'root', 'password': 'Aditya@414', 'database': 'hospital_a_db'
}

def check_db(name, config, table):
    print(f"\n--- Checking {name} ({table}) ---")
    try:
        conn = mysql.connector.connect(**config)
        cur = conn.cursor(dictionary=True)
        
        cur.execute(f"SELECT COUNT(*) as cnt FROM {table}")
        count = cur.fetchone()['cnt']
        print(f"Total Rows: {count}")
        
        if count > 0:
            cur.execute(f"SELECT * FROM {table} ORDER BY id DESC LIMIT 5")
            rows = cur.fetchall()
            print("Last 5 rows:")
            for r in rows:
                print(r)
        
        conn.close()
    except Exception as e:
        print(f"Error checking {name}: {e}")

if __name__ == "__main__":
    check_db("Central DB", CENTRAL_CONF, "patients")
    check_db("Source DB", SOURCE_CONF, "local_patients")
