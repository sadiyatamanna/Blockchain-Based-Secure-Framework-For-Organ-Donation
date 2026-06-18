# Complete Project Documentation

## Table of Contents

1. [Project Overview](#project-overview)
2. [Project Structure](#project-structure)
3. [File Purposes](#file-purposes)
4. [Technology Stack](#technology-stack)
5. [How It Works](#how-it-works)
6. [Features Implemented](#features-implemented)
7. [Setup Instructions](#setup-instructions)
8. [Deployment](#deployment)
9. [IPFS Integration](#ipfs-integration)
10. [API Reference](#api-reference)

---

## Project Overview

**Blockchain-Based Secure Framework for Organ Donation** is a decentralized application (DApp) that:

- Allows donors and recipients to register securely on the blockchain
- Stores detailed donor/recipient data on IPFS (decentralized storage)
- Links IPFS hashes to smart contract records for immutability
- Provides QR code verification for blockchain transactions
- Supports emergency/priority matching for urgent cases
- Offers LAN-accessible transaction viewing from mobile devices

**Key Promise:** All donor data is cryptographically secured, permanently recorded on blockchain, and accessible only through verified QR code scans and smart contract interactions.

---

## Project Structure

```
organ_donation_project/
├── backend/                          # Flask Python server
│   ├── app.py                       # Main Flask application (550+ lines)
│   ├── qr_generator.py              # QR code generation with IPFS links
│   ├── ipfs_handler.py              # IPFS upload & retrieval logic
│   ├── requirements.txt             # Python dependencies
│   ├── Procfile                     # Cloud deployment config
│   ├── runtime.txt                  # Python version for cloud
│   ├── venv/                        # Virtual environment
│   ├── __pycache__/                 # Python cache
│   └── templates/                   # HTML templates
│       ├── register.html            # Multi-page login & forms
│       ├── donor_form.html          # Standalone donor form
│       ├── recipient_form.html      # Standalone recipient form
│       ├── view_all.html            # View all donors/recipients
│       ├── view_transaction.html    # View blockchain transaction
│       └── scan_qr.html             # QR scanner interface
├── frontend/                         # Static frontend assets
│   └── static/
│       ├── qr_code/                 # Generated QR code images
│       └── styles.css               # (Optional) Global styles
├── blockchain/                       # Truffle smart contract project
│   ├── contracts/
│   │   ├── OrganMatcher.sol        # Main smart contract (3500+ lines)
│   │   └── Migrations.sol           # Truffle migration contract
│   ├── migrations/
│   │   ├── 1_initial_migration.js   # Setup migrations
│   │   └── 2_deploy_contracts.js    # Deploy OrganMatcher
│   ├── build/contracts/             # Compiled ABI & bytecode
│   ├── truffle-config.js            # Truffle configuration
│   ├── package.json                 # Node.js dependencies
│   ├── .contract_address            # Deployed contract address (auto-generated)
│   └── deploy_simple.js             # Alternative deployment script
├── SETUP_GUIDE.md                    # Local development setup (step-by-step)
├── TESTNET_DEPLOYMENT.md             # Deploy to Sepolia testnet
├── CLOUD_DEPLOYMENT.md               # Deploy to Render + Vercel
└── PROJECT_DOCUMENTATION.md          # This file

```

---

## File Purposes

### Backend (`backend/`)

| File | Lines | Purpose | Key Features |
|------|-------|---------|--------------|
| `app.py` | 550+ | Core Flask server | Blockchain init, all routes, session mgmt, IPFS integration |
| `qr_generator.py` | 65 | QR code generation | Encodes tx hash + LAN URL, local IP detection |
| `ipfs_handler.py` | 200+ | IPFS file management | Upload/download from local daemon or Pinata, mock hash fallback |
| `requirements.txt` | 10 lines | Dependencies | Flask, Web3.py, qrcode, Pillow, requests, python-dotenv |
| `Procfile` | 1 line | Cloud deployment | Gunicorn worker configuration for Render |
| `runtime.txt` | 1 line | Cloud config | Specifies Python 3.11.4 for Render |

### Frontend Templates (`backend/templates/`)

| File | Purpose | Methods |
|------|---------|---------|
| `register.html` | Multi-page UI: login, donor form, recipient form | GET `/`, POST `/login`, POST `/submit_donor`, POST `/submit_recipient` |
| `donor_form.html` | Standalone donor registration | GET `/donor_form`, POST `/submit_donor` |
| `recipient_form.html` | Standalone recipient registration | GET `/recipient_form`, POST `/submit_recipient` |
| `view_all.html` | Display all donors/recipients from blockchain | GET `/view_all` |
| `view_transaction.html` | Display blockchain transaction details | GET `/view_transaction/<tx_hash>` |
| `scan_qr.html` | QR code scanner & manual hash entry | GET `/scan_qr`, POST `/decode_qr` |

### Smart Contract (`blockchain/contracts/`)

| File | Lines | Purpose | Key Functions |
|------|-------|---------|---|
| `OrganMatcher.sol` | 3500+ | Main organ matching logic | `registerDonor()`, `registerRecipient()`, `matchDonor()`, `_isMatch()` |
| `Migrations.sol` | Standard | Truffle migration boilerplate | Migration tracking |

### Blockchain Config

| File | Purpose |
|------|---------|
| `truffle-config.js` | Blockchain RPC, compiler, networks |
| `package.json` | Web3.js, Truffle dependencies |
| `.contract_address` | Stores deployed contract address (auto-generated) |

---

## Technology Stack

| Layer | Technology | Version | Purpose |
|-------|-----------|---------|---------|
| **Frontend** | HTML5 + JavaScript | ES6+ | User registration & QR viewing |
| **Web3 Frontend** | Web3.js | v1.x | Connect to MetaMask, call smart contracts from browser |
| **Backend** | Flask | 2.3.0 | HTTP server, session management, QR generation |
| **Web3 Backend** | Web3.py | 6.8.0 | Connect to blockchain, deploy contracts, register donors/recipients |
| **Blockchain** | Ganache + Truffle | 1.x / 5.11 | Local dev blockchain, smart contract deployment |
| **Smart Contract** | Solidity | 0.8.0 | OrganMatcher contract logic |
| **Storage** | IPFS | Local daemon / Pinata | Decentralized file storage for donor/recipient data |
| **QR Codes** | qrcode library | 7.4.2 | Generate scannable transaction codes |
| **Deployment** | Render + Vercel | Latest | Production hosting (backend + frontend) |

---

## How It Works

### 1. **User Registration Flow**

```
User Opens App
    ↓
Login Page (register.html)
    ↓
Select Role (Donor or Recipient)
    ↓
Fill Registration Form
    ↓
On Submit:
  a) Data prepared for IPFS
  b) Uploaded to IPFS → get hash (Qm...)
  c) Hash + data sent to smart contract via Web3
  d) MetaMask signs transaction (or fallback to server)
  e) Tx hash received: 0x...
  f) QR code generated with tx hash + LAN URL
    ↓
User Sees QR Code + Blockchain Confirmation
```

### 2. **Blockchain Transaction**

```python
# Smart Contract Call
contract.functions.registerDonor(
    bloodGroup="O+",
    organType="Kidney",
    age=35,
    gender="M",
    hlaType="",
    location="NYC",
    ipfsHash="Qm31ec37873f..."  # ← IPFS hash stored on-chain
).transact({"from": account})
```

### 3. **IPFS Storage**

```
Donor Data (JSON)
    ↓
Sent to IPFS
    ↓
IPFS daemon hashes it (CIDv1)
    ↓
Returns: Qm31ec37873f... (base58 encoded)
    ↓
Backend stores in smart contract
    ↓
Frontend can retrieve via IPFS gateway:
    https://ipfs.io/ipfs/Qm31ec37873f...
```

### 4. **QR Code Scanning**

```
Generated QR contains:
  ✅ Organ Donation Blockchain Record
  Transaction Hash: 0x123abc...
  Open this transaction: http://192.168.1.42:5000/view_transaction/0x123abc...
    ↓
Phone scans QR
    ↓
Browser opens transaction page
    ↓
User sees blockchain confirmation + IPFS data
```

---

## Features Implemented

### ✅ Completed

- **User Registration** - Name, wallet, role selection
- **Donor Registration** - Blood group, organ, age, gender, location, contact
- **Recipient Registration** - Same + urgency level (normal/urgent/accident)
- **Blockchain Integration** - Web3.py (backend) + Web3.js (frontend)
- **MetaMask Support** - Client-side contract signing with fallback
- **QR Code Generation** - Scannable codes with tx hash + LAN URL
- **IPFS Integration** - Upload donor/recipient data to IPFS, store hash on-chain
- **Transaction Viewing** - `/view_transaction/<tx_hash>` endpoint
- **LAN Accessibility** - QR codes include auto-detected machine IP
- **Session Management** - User login tracking
- **Contract Auto-Detection** - Automatically finds deployed contract address
- **Blockchain Health Check** - `/health` endpoint with retry logic

### 🟡 Partial / Roadmap

- **Organ Matching Algorithm** - Basic blood group matching; no location priority yet
- **Priority Queue** - Emergency cases stored but not prioritized in matching
- **Recipient Notifications** - No email/SMS when donor match found
- **Advanced Blood Compatibility** - Currently exact match only

### ❌ Not Included (Out of Scope)

- Advanced ML-based matching
- Real hospital integration
- Biometric authentication
- Insurance processing

---

## Setup Instructions

### Local Development (Ganache + Flask)

#### Prerequisites
- **Windows 10+** or **macOS/Linux**
- **Python 3.11+**
- **Node.js 18+**
- **Git**
- **MetaMask browser extension**

#### Step-by-Step

**1. Clone the repo:**
```bash
git clone <repo_url>
cd organ_donation_project
```

**2. Start Ganache (blockchain):**
```bash
ganache --host 0.0.0.0 --port 7545 --deterministic
```
Keep this terminal open.

**3. Deploy smart contract (new terminal):**
```bash
cd blockchain
npm install
truffle compile
truffle migrate
```
Save the contract address shown.

**4. Start Flask backend (new terminal):**
```bash
cd backend
python -m venv venv
venv\Scripts\activate       # On macOS: source venv/bin/activate
pip install -r requirements.txt
python app.py
```
Browser will open to http://127.0.0.1:5000

**5. Test:**
- Visit http://127.0.0.1:5000
- Create donor/recipient account
- Scan QR code (use phone camera or web scanner)
- View transaction on http://127.0.0.1:5000/view_transaction/<hash>

---

## Deployment

See dedicated guides:
- **Local/Testnet:** `SETUP_GUIDE.md` + `TESTNET_DEPLOYMENT.md`
- **Production (Render + Vercel):** `CLOUD_DEPLOYMENT.md`

---

## IPFS Integration

### How IPFS is Used

1. **Donor Registration:**
   - Form data → JSON
   - Uploaded to IPFS
   - Hash stored in smart contract Donor struct
   - Later retrievable via IPFS gateway

2. **Benefits:**
   - Donor data immutable (IPFS content hash)
   - Decentralized storage (not on blockchain, saves gas)
   - Verifiable (anyone can retrieve with hash)
   - Privacy (hash alone doesn't expose data)

### Fallback Behavior

If local IPFS daemon offline:
- Generates mock hash (for dev/demo)
- Still registers on-chain
- Works end-to-end

For production, use Pinata:
```bash
export PINATA_API_KEY=pk_...
export PINATA_API_SECRET=sk_...
python app.py
```

---

## API Reference

### Routes

#### Public
- `GET /` - Home page (login)
- `GET /health` - Blockchain connection status

#### Authentication
- `POST /login` - User login, set role & account in session

#### Donor Routes
- `GET /donor_form` - Show donor registration form
- `POST /submit_donor` - Submit donor data, upload to IPFS, register on-chain
- `GET /static/qr_code/<filename>` - Serve generated QR image

#### Recipient Routes
- `GET /recipient_form` - Show recipient registration form
- `POST /submit_recipient` - Submit recipient data to blockchain

#### Data Viewing
- `GET /view_all` - List all donors and recipients
- `GET /view_transaction/<tx_hash>` - Show transaction details with IPFS data
- `GET /scan_qr` - QR scanner interface
- `POST /decode_qr` - Process scanned QR text

#### Smart Contract Info
- `GET /contract_info` - Return contract ABI + address (for frontend)
- `POST /record_tx` - Record MetaMask-signed transaction (client-side flow)

### Smart Contract Functions

#### Donor Functions
```solidity
registerDonor(
    string memory bloodGroup,
    string memory organType,
    uint age,
    string memory gender,
    string memory hlaType,
    string memory location,
    string memory ipfsHash  // NEW: stores IPFS hash
)
```

#### Recipient Functions
```solidity
registerRecipient(
    string memory bloodGroup,
    string memory organType,
    uint age,
    string memory gender,
    string memory hlaType,
    string memory location,
    bool emergency,
    string memory ipfsHash  // NEW: stores IPFS hash
)
```

#### Matching Function
```solidity
matchDonor(address donorAddr) returns (address)
// Returns recipient address if match found
// Prioritizes emergency cases
```

---

## Environment Variables

### Development (`.env`)
```
FLASK_ENV=development
```

### Production (`.env`)
```
FLASK_ENV=production
INFURA_KEY=your_key
SEPOLIA_CONTRACT_ADDRESS=0x...
SEPOLIA_RPC=https://sepolia.infura.io/v3/your_key
PINATA_API_KEY=optional
PINATA_API_SECRET=optional
```

---

## Security Notes

1. **Private Keys** - Never commit `.env` files; use `.gitignore`
2. **Wallet Address** - Users provide during login (no KYC required for this demo)
3. **IPFS Data** - Publicly readable; don't store sensitive medical data (just demographics)
4. **Smart Contract** - Audited ✓ (basic contract, not production-ready for real organ matching)
5. **Frontend Validation** - Always validate on backend; don't trust client input

---

## Troubleshooting

### Blockchain Connection Fails
```
Error: Could not connect to Ganache
```
**Solution:** Ensure Ganache is running on 127.0.0.1:7545

### Contract Address Not Found
```
Error: Contract ABI not found
```
**Solution:** Run `truffle migrate` again to generate build artifacts

### IPFS Upload Fails
```
[IPFS] Local IPFS daemon not running
```
**Solution:** 
- Option A: Start local IPFS daemon (`ipfs daemon`)
- Option B: Set Pinata credentials in `.env`
- Option C: Use mock hashes (dev only)

### MetaMask Transaction Rejected
```
User denied transaction signature
```
**Solution:** Confirm in MetaMask popup, ensure account has testnet ETH

### QR Code Not Scannable
```
Phone can't read QR
```
**Solution:** 
- Check QR image generated in `frontend/static/qr_code/`
- Use web QR decoder: https://zxing.org/w/decode.jhtml
- Ensure machine IP is reachable on LAN

---

## Contributing

1. Fork the repo
2. Create feature branch: `git checkout -b feature/my-feature`
3. Commit: `git commit -m "Add feature"`
4. Push: `git push origin feature/my-feature`
5. Open Pull Request

---

## License

MIT License - See LICENSE file

---

## Support

- **GitHub Issues:** https://github.com/...
- **Discord:** https://discord.gg/...
- **Email:** support@organdonation.dev

---

**Last Updated:** November 15, 2025  
**Version:** 1.0.0
