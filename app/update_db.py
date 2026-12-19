import sqlite3
import json
import os

# 1. PASTE YOUR NEW PUBLIC KEY JSON HERE 
# (It should look exactly like this structure, but with your long 'n' value)
new_public_key ={
  "alg": "RSA-OAEP-256",
  "e": "AQAB",
  "ext": True,
  "key_ops": [
    "encrypt"
  ],
  "kty": "RSA",
  "n": "xNjfoiTwjtZP2FIQRyj3RnB2bvFCiyzwMRFmknPmbjwaI4SWxZ7Er81s2Oze4l_RpMVI0iFWTsK641_VeEFDz35dJmw5C3ueFsGw54he3VEv8Yu4iQ20F0wxKwietrv0QBwiDf3qIfWHEfGW3ML8A-3iG2eDRThhp4kLMY30cdSWN2FcKaGVp-RYd3TGDCe_NMcBl5xr4bCUtfikQcz37VVjJDcMF6VmoR8-ktFCCtfqj8RQp4GsDvSkhPhZZGTm1EEfw3c-TMA0Kf1EwBYesWhIqzS2Smxp7EogJdisnKDI5nSl-Jl1UWNgWQ1zqzLfDrAM0AsCt4KkW6lRpeaDdw"
}

# 2. Point to your isolated grievance database
db_path = os.path.join('app', 'modules', 'grievance', 'samarth_grievance.db')

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # 3. Overwrite the old key with the new one
    cursor.execute(
        "UPDATE system_crypto_config SET public_key_jwk = ? WHERE status = 'active'", 
        (json.dumps(new_public_key),)
    )
    
    conn.commit()
    print("[+] Database successfully updated with the new Admin Public Key!")
except Exception as e:
    print(f"[-] Error: {e}")
finally:
    conn.close()