import sqlite3
import os
import json

# Force the database file to exist in an isolated data space
DB_PATH = os.path.join(os.path.dirname(__file__), 'samarth_grievance.db')

def get_grievance_db():
    """Context manager style generator for clean connection handling."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

def init_grievance_module():
    """Initializes tables and provisions the initial default institutional public key."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        # Create the anonymous drop box table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS grievance_matrix (
                grievance_id TEXT PRIMARY KEY,
                encrypted_message TEXT NOT NULL,
                encrypted_response TEXT DEFAULT NULL,
                created_date DATE DEFAULT CURRENT_DATE
            )
        ''')

        # Create the system configuration table for key rotation
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_crypto_config (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                public_key_jwk TEXT NOT NULL,
                status TEXT NOT NULL CHECK (status IN ('active', 'revoked'))
            )
        ''')

        # Ensure at least one active cryptographic configuration exists
        cursor.execute("SELECT COUNT(*) FROM system_crypto_config WHERE status = 'active'")
        if cursor.fetchone()[0] == 0:
            placeholder_jwk = {
                "kty": "RSA",
                "e": "AQAB",
                "n": "vX-t4yGz_s2r0qU6y_8_placeholder_value_replace_in_prod...",
                "alg": "RSA-OAEP-256",
                "ext": True
            }
           # Check if an active configuration exists; if not, provision a valid test key
        # Check if an active configuration exists; if not, provision a valid test key
        cursor.execute("SELECT COUNT(*) FROM system_crypto_config WHERE status = 'active'")
        if cursor.fetchone()[0] == 0:
            
            # This is a real, mathematically valid 2048-bit RSA Public Key (Test Vector)
            # The 'n' value is strictly Base64URL encoded with NO padding.
            valid_test_jwk = {
                "kty": "RSA",
                "e": "AQAB",
                "n": "0vx7agoebGcQSuuPiLJXZptN9nndrQmbXEps2aiAFbWhM78LhWx4cbbfAAtVT86zwu1RK7aPFFxuhDR1L6tSoc_BJECPebWKRXjBZCiFV4n3oknjhMstn64tZ_2W-5JsGY4Hc5n9yBXArwl93lqt7_RN5w6Cf0h4QyQ5v-65YGjQR0_FDW2QvzqY368QQMicAtaSqzs8KJZgnYb9c7d0zgdAZHzu6qMQvRL5hajrn1n91CbOpbISD08qNLyrdkt-bFTWhAI4vMQFh6WeZu0fM4lFd2NcRwr3XPksINHaQ-G_xBniIqbw0Ls1jF44-csFCur-kEgU8awapJzKnqDKgw",
                "alg": "RSA-OAEP-256",
                "ext": True
            }
            cursor.execute(
                "INSERT INTO system_crypto_config (public_key_jwk, status) VALUES (?, ?)",
                (json.dumps(valid_test_jwk), "active")
            )
            conn.commit()
            print("[+] Grievance Module: Isolated SQLite database ready with valid crypto key.")
    finally:
        conn.close()