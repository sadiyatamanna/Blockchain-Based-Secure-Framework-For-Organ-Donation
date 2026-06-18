# Organ Donation System - Setup & Deployment Guide

## Prerequisites

Make sure you have installed:
- Node.js and npm
- Python 3.8+
- Truffle (`npm install -g truffle`)
- Ganache (`npm install -g ganache`)

## Step 1: Deploy Smart Contract

### 1.1 Start Ganache
```bash
ganache --host 0.0.0.0 --port 7545 --deterministic
```
**Output:**
- Available Accounts will be displayed
- Keep this terminal open
- It should say "Listening on 127.0.0.1:7545"

### 1.2 Compile and Deploy Contract
Open a new terminal in the `blockchain/` directory:

```bash
cd blockchain
truffle compile
truffle migrate
```

**Expected Output:**
```
Deploying 'OrganMatcher'
   ✔ Transaction Hash: 0x...
   ✔ Contract Address: 0x... (save this!)
```

**Important:** The contract address will be **automatically saved** to `.contract_address` file.

## Step 2: Setup Python Backend

### 2.1 Navigate to Backend
```bash
cd backend
```

### 2.2 Create Virtual Environment
```bash
python -m venv venv
venv\Scripts\activate
```

### 2.3 Install Dependencies
```bash
pip install flask web3 qrcode[pil] Pillow
```

## Step 3: Run Flask Application

From the `backend/` directory (with venv activated):

```bash
python app.py
```

**Expected Output:**
```
============================================================
Starting Flask server...
Browser will open automatically at http://127.0.0.1:5000
============================================================

Attempting to connect to blockchain...
[SUCCESS] Connected to blockchain (Ganache)
[INFO] Found contract address in file: 0x...
[SUCCESS] Contract loaded: 0x...
```

### Browser automatically opens to `http://127.0.0.1:5000`

---

## Troubleshooting

### Issue: "Blockchain not connected - running in simulation mode"

**Solution:**
1. Make sure **Ganache is running** on port 7545
   ```bash
   ganache --host 0.0.0.0 --port 7545
   ```

2. Verify Ganache is accessible:
   ```bash
   curl http://127.0.0.1:7545
   ```

3. Check if contract is deployed:
   - Look for `.contract_address` file in `blockchain/` folder
   - If it doesn't exist, run `truffle migrate` again

4. Restart Flask app after Ganache connects

### Issue: Contract Address Not Found

**Manual Fix:**
1. Open Ganache GUI
2. Go to **Contracts** tab
3. Find **OrganMatcher** contract
4. Copy the contract address
5. Save to `blockchain/.contract_address` file:
   ```
   0x1234567890123456789012345678901234567890
   ```

### Issue: "Port 7545 already in use"

```bash
ganache --host 0.0.0.0 --port 7545 --deterministic --force
```

---

## Application Features

### 1. **Login & Registration**
- Enter name, wallet address, and role (Donor/Recipient)
- Click "🔗 Connect Wallet" to auto-fill MetaMask address

### 2. **Donor Registration**
- Fill in health information
- Submit to blockchain
- Receive QR code proof

### 3. **Recipient Registration**
- Fill in organ requirements
- Mark as urgent if needed
- Data saved to blockchain

### 4. **View All Data**
- See all registered donors and recipients
- Shows blockchain connection status
- Lists all active records

### 5. **Scan QR Code**
- Paste QR code data or transaction hash
- View transaction details on blockchain

---

## Smart Contract Details

**File:** `blockchain/contracts/OrganMatcher.sol`

### Structs:
- **Donor**: blood group, organ type, age, gender, HLA type, location, available, matched status
- **Recipient**: blood group, organ type, age, gender, HLA type, location, emergency flag, timestamp, address

### Functions:
- `registerDonor()` - Register a donor
- `registerRecipient()` - Register a recipient
- `matchDonor()` - Find matching recipient for a donor

### Matching Logic:
1. Priority: Emergency recipients first
2. Criteria: Blood group, organ type, gender, HLA type, location must match
3. FIFO: For non-emergency, earliest registered recipient wins

---

## File Structure

```
organ_donation_project/
├── blockchain/
│   ├── contracts/
│   │   └── OrganMatcher.sol
│   ├── migrations/
│   ├── build/
│   ├── truffle-config.js
│   └── deploy_simple.js
│
├── backend/
│   ├── app.py                (Main Flask app)
│   ├── qr_generator.py       (QR code generation)
│   ├── templates/            (HTML templates)
│   └── __pycache__/
│
└── SETUP_GUIDE.md           (This file)
```

---

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/` | GET | Home page (login) |
| `/health` | GET | Check blockchain status |
| `/login` | POST | User login |
| `/donor_form` | GET | Donor registration page |
| `/submit_donor` | POST | Submit donor data |
| `/recipient_form` | GET | Recipient registration page |
| `/submit_recipient` | POST | Submit recipient data |
| `/view_all` | GET | View all blockchain data |
| `/view_transaction/<hash>` | GET | View transaction details |
| `/scan_qr` | GET | QR code scanner page |
| `/decode_qr` | POST | Decode QR code data |

---

## Environment Variables

No environment variables required. Configuration is auto-detected:
- **Web3 Provider:** `http://127.0.0.1:7545` (Ganache)
- **Contract ABI:** Loaded from `blockchain/build/contracts/OrganMatcher.json`
- **Contract Address:** Auto-detected from `.contract_address` file

---

## Next Steps

1. ✅ Start Ganache
2. ✅ Deploy smart contract
3. ✅ Setup Python environment
4. ✅ Run Flask app
5. 🎯 Access UI at `http://127.0.0.1:5000`
6. 🎯 Register donors and recipients
7. 🎯 View transactions

Happy coding! 🚀
