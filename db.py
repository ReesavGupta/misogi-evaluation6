import sqlite3

class Database:
    def __init__(self, db_path : str):
        self.db_path = db_path
        self.conn = None
        self.cursor = None

    def connect(self):
        if not self.conn:
            self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
            self.cursor = self.conn.cursor()
            print("connected to the db!!")
        else: 
            print("we are already connected")

    def disconnect(self):
        if self.conn:
            self.conn.close()
            self.conn = None
            self.cursor = None
            print("we are disconnected")
        else:
            print("no active db connections to disconnect")
            
    def query(self, sql: str, params: tuple = ()):
        if not self.cursor:
            raise ValueError("Database not connected. Call connect() first")
        
        try:
            self.cursor.execute(sql, params)
            
            if sql.strip().upper().startswith("SELECT"):
                rows = self.cursor.fetchall()
                columns = [desc[0] for desc in self.cursor.description]
                return {"type": "select", "rows": [dict(zip(columns, row)) for row in rows]}
                
            else:
                if not self.conn:
                    raise ValueError("the db is not connected please conenct() first")

                self.conn.commit()
                return {"type": "update", "rowcount": self.cursor.rowcount}

        except sqlite3.Error as e:
            print(f"Query failed: {e}")
            return None
