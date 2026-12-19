// Utility: Convert ArrayBuffer to Base64 for clean JSON transport
function bufferToBase64(buffer) {
    let binary = '';
    const bytes = new Uint8Array(buffer);
    for (let i = 0; i < bytes.byteLength; i++) {
        binary += String.fromCharCode(bytes[i]);
    }
    return window.btoa(binary);
}

// Utility: Update the UI status logger
function logStatus(message, color = "#10b981") {
    const statusBox = document.getElementById('status-box');
    statusBox.style.color = color;
    statusBox.innerText += `\n${message}`;
}

async function processAndSubmit() {
    const textInput = document.getElementById('grievanceText').value.trim();
    const statusBox = document.getElementById('status-box');
    const submitBtn = document.getElementById('submitBtn');
    
    if (!textInput) {
        alert("Please enter a message.");
        return;
    }

    // Lock UI during cryptographic operations
    submitBtn.disabled = true;
    submitBtn.innerText = "PROCESSING...";
    statusBox.innerText = "[*] Initiating secure connection...";
    statusBox.style.color = "#9ca3af"; // Muted gray for processing

    try {
        // 1. Fetch the Admin's Public Key from FastAPI Backend
        logStatus("[*] Fetching institution public key configuration...");
        const configRes = await fetch('/api/v1/grievance/crypto/config');
        if (!configRes.ok) throw new Error("Failed to retrieve system crypto config.");
        const configData = await configRes.json();
        
        // 2. Import the key into the Web Crypto API
        logStatus("[*] Importing RSA-OAEP key into local browser vault...");
        const adminPublicKey = await window.crypto.subtle.importKey(
            "jwk",
            configData.public_key,
            { name: "RSA-OAEP", hash: "SHA-256" },
            true,
            ["encrypt"]
        );

        // 3. Encrypt the user's message
        logStatus("[*] Encrypting plaintext payload locally...");
        const encoder = new TextEncoder();
        const encodedMessage = encoder.encode(textInput);
        const encryptedBuffer = await window.crypto.subtle.encrypt(
            { name: "RSA-OAEP" },
            adminPublicKey,
            encodedMessage
        );
        const encryptedMessageBase64 = bufferToBase64(encryptedBuffer);

        // 4. Generate local ephemeral Key Pair (Student's Anonymous ID)
        logStatus("[*] Generating ECDSA anonymous identity token...");
        const studentKeyPair = await window.crypto.subtle.generateKey(
            { name: "ECDSA", namedCurve: "P-256" },
            true,
            ["sign", "verify"]
        );
        
        // Export the public key to use as our Database ID
        const studentPubKeyJwk = await window.crypto.subtle.exportKey("jwk", studentKeyPair.publicKey);
        const grievanceId = studentPubKeyJwk.x; // Using the 'x' coordinate string as a unique ID

        // 5. Store Private Key safely in LocalStorage (for future replies)
        const studentPrivKeyJwk = await window.crypto.subtle.exportKey("jwk", studentKeyPair.privateKey);
        localStorage.setItem(`samarth_ticket_${grievanceId}`, JSON.stringify(studentPrivKeyJwk));

        // 6. Transmit to FastAPI Backend
        logStatus("[*] Transmitting blind payload to API router...");
        const submitRes = await fetch('/api/v1/grievance/submit', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                grievance_id: grievanceId,
                encrypted_message: encryptedMessageBase64
            })
        });

        if (submitRes.status === 201) {
            logStatus("[+] SUCCESS: Grievance securely matrixed into database.", "#10b981");
            document.getElementById('grievanceText').value = ""; // Clear text for security
        } else if (submitRes.status === 409) {
            throw new Error("Key collision error. Please try submitting again.");
        } else {
            throw new Error(`Server rejected payload (Status ${submitRes.status}).`);
        }

    } catch (error) {
        console.error(error);
        logStatus(`[-] ERROR: ${error.message}`, "#ef4444"); // Red for error
    } finally {
        // Unlock UI
        submitBtn.disabled = false;
        submitBtn.innerText = "ENCRYPT & SUBMIT";
    }
}