# Transaction Hash Flow - Explanation

## Hash Generation Timeline

### 1. **Donor/Recipient Registration** (`/submit_donor` or `/submit_recipient`)
When a user registers as a donor or recipient:

```
Input: User fills form (name, blood type, organ, etc.)
↓
System checks blockchain connection
↓
- IF Ganache connected (blockchain_connected=True):
  → Call blockchain smart contract → Get real tx_hash (0x + 64 hex)
  
- IF Ganache offline (blockchain_connected=False):
  → Generate MOCK tx_hash = SHA256(donor_name) = 0x + 64 hex
  
Output: Stored in database as tx_hash
```

**Example hashes at registration:**
- Real (Ganache): `0x9cbfa99854aef4081eec3386e17261c5604fea3dd89e730566e859d791d37358`
- Mock (Simulation): `0x7d8e4c2a1b9f3e6d5a8c2f4e9b1d3a6c7f2e5a8b9c1d4e7f2a5b8c1e4a7d0`

---

### 2. **Matching** (`/manage_entries` → `/match`)
When admin matches a donor to a recipient:

```
Input: Admin selects donor and recipient from dropdowns
↓
System retrieves donor's EXISTING tx_hash (from registration)
↓
System calls QR generator with tx_hash
  - If tx_hash is valid (0x + 64 hex) → Use it
  - If tx_hash is NULL/invalid → Generate NEW mock hash
↓
QR is generated embedding "Transaction Hash: 0x..."
↓
Output: QR image saved + shown to recipient
```

**Key point:** The tx_hash embedded in the QR is the **SAME hash from registration**, not a new one.

---

### 3. **QR Scanning** (`/scan_qr`)
When a recipient uploads or scans the QR:

```
Input: QR image file
↓
System reads QR content (text inside QR)
↓
System extracts the 0x-hash using regex patterns:
  1. Try exact 0x + 64 hex
  2. Try raw 64 hex (prepend 0x)
  3. Try 0x + 40 hex
  4. Try raw 40 hex (prepend 0x)
  5. Fallback to show full text
↓
Output: Extracted hash filled into textarea
        (or full text if no valid hash found)
```

---

### 4. **Transaction View** (`/view_transaction/<tx_hash>`)
When user clicks "View Transaction":

```
Input: tx_hash (0x + 64 hex from QR or manual)
↓
System tries blockchain:
  - IF Ganache online: Fetch real transaction details from blockchain
  - IF Ganache offline: Generate SIMULATED transaction details
↓
Output: Transaction page showing:
  - Hash
  - Block Number
  - Gas Used
  - Status
  - Timestamp
  (Either real or simulated)
```

---

## Key Differences: Registration Hash vs QR Hash

| Aspect | Registration Hash | QR Hash |
|--------|-------------------|---------|
| **Generated** | When donor/recipient submits form | When admin creates match |
| **Stored** | In database (tx_hash field) | In QR image + database |
| **Format** | 0x + 64 hex (real or mock) | Same as registration hash (no new generation) |
| **Purpose** | Proof of entry | Proof of match |
| **Changes** | Only if tx was failed during registration | Can change if QR generator creates new mock during match |

---

## Why You Were Getting "No Hash" Error

### Problem Scenario
1. Donor registered with **NO blockchain** (Ganache offline)
   → Got mock tx_hash: `0x7d8e...` ✓
2. Admin matched donor to recipient
   → QR was generated with mock tx_hash ✓
3. **OLD CODE**: If tx_hash was somehow lost/None during match
   → QR embedded a message-only text (no 0x hash)
   → "✅ Organ Donation Registration (SIMULATION)..." with NO hash
4. User uploaded QR
   → Scanner looked for 0x hash in QR
   → Found nothing → Error: "Could not find transaction hash"

### Solution (Applied)
- **NEW CODE**: `generate_qr_code()` now ALWAYS generates a mock hash if None is provided
- QR will ALWAYS contain a valid `0x` hash, even in simulation mode
- Scanner will always find and extract the hash
- User can view transaction (simulated) even offline

---

## Testing the Flow

### Test 1: Real Blockchain (Ganache Online)
```
1. Start Ganache
2. Register donor → Gets real tx_hash ✓
3. Register recipient → Gets real tx_hash ✓
4. Match them → QR contains real tx_hash
5. Scan QR → Extract real hash → View real transaction ✓
```

### Test 2: Simulation Mode (Ganache Offline)
```
1. Stop Ganache
2. Register donor → Gets MOCK tx_hash (0x + 64 hex) ✓
3. Register recipient → Gets MOCK tx_hash ✓
4. Match them → QR contains MOCK tx_hash
5. Scan QR → Extract MOCK hash → View SIMULATED transaction ✓
   (Will show "Offline Mode - Showing Simulated Data" banner)
```

---

## Summary

**Registration Hash** = Proof that you registered  
**QR Hash** = Proof that a match was created (same hash from registration embedded in QR)  
**Scanned Hash** = Extracted from QR to view transaction details  

All three are the same value when working correctly.
