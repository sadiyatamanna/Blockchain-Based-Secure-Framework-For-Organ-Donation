
# ...existing code...

# Place admin dashboard routes after app initialization and other routes

# ...existing code...


# (Admin dashboard routes moved to the end of this file to avoid referencing 'app' before initialization.)
import os
import json
import webbrowser
import threading
import time
import re
import base64
import hashlib
from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from ipfs_handler import init_ipfs_handler, get_ipfs_handler
from data_store import add_donor, add_recipient, get_donors, get_recipients, update_donor, update_recipient, find_matching_donors
from web3 import Web3
try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    # dotenv is optional for local testing; continue if missing
    def load_dotenv():
        return None

# ------------------- FLASK INITIALIZATION -------------------
app = Flask(
    __name__,
    static_folder=os.path.join(os.path.dirname(__file__), "../frontend/static"),
    template_folder=os.path.join(os.path.dirname(__file__), "templates")
)
app.secret_key = "supersecretkey"

# Production settings
FLASK_ENV = os.getenv("FLASK_ENV", "development")
if FLASK_ENV == "production":
    app.config['DEBUG'] = False
else:
    app.config['DEBUG'] = True

# ------------------- HELPER FUNCTIONS -------------------
def generate_mock_tx_hash(donor_id_or_name: str) -> str:
    """Generate a mock 0x transaction hash for simulation mode (deterministic based on input)."""
    # Create a consistent mock hash: 0x + 64 hex chars
    h = hashlib.sha256((donor_id_or_name or "mock").encode()).hexdigest()
    return f"0x{h}"


# ------------------- BLOCKCHAIN SETUP -------------------
web3 = Web3(Web3.HTTPProvider("http://127.0.0.1:7546"))

contract = None
contract_address = None
blockchain_connected = False

def initialize_blockchain():
    """Initialize blockchain connection and load contract with retries"""
    global contract, contract_address, blockchain_connected
    
    try:
        # Check connection
        if not web3.is_connected():
            print("[WARNING] Blockchain not connected yet. Will retry when needed.")
            return False
        
        blockchain_connected = True
        print("[SUCCESS] Connected to blockchain (Ganache)")
        
        # Try to find contract address
        detected_address = find_contract_address()
        
        if not detected_address:
            print("[WARNING] Could not auto-detect contract address")
            return False
        
        contract_address_str = Web3.to_checksum_address(detected_address)
        abi_path = os.path.join(os.path.dirname(__file__), "../blockchain/build/contracts/OrganMatcher.json")

        if not os.path.exists(abi_path):
            print(f"[WARNING] Contract ABI not found at {abi_path}")
            return False

        with open(abi_path, "r") as f:
            contract_abi = json.load(f)["abi"]

        contract = web3.eth.contract(address=contract_address_str, abi=contract_abi)
        contract_address = contract_address_str
        
        # Verify contract is accessible (don't fail if verification fails; just load it)
        try:
            # Simple check: verify the contract address has code
            code = web3.eth.get_code(contract_address)
            if code == b'':
                print(f"[WARNING] Contract address {contract_address} has no code")
                return False
            print(f"[SUCCESS] Contract loaded: {contract_address}")
            return True
        except Exception as e:
            print(f"[WARNING] Contract verification check failed: {e}. Contract still loaded.")
            return True
            
    except Exception as e:
        print(f"[WARNING] Error initializing blockchain: {e}")
        return False

def find_contract_address():
    """Try to find the deployed contract address automatically"""
    # Method 1: Check if there's a contract address file
    address_file = os.path.join(os.path.dirname(__file__), "../blockchain/.contract_address")
    print(f"[DEBUG] Looking for contract address file at: {address_file}")
    if os.path.exists(address_file):
        try:
            with open(address_file, "r", encoding="utf-8-sig") as f:
                addr = f.read().strip()
                print(f"[DEBUG] Read from file: '{addr}'")
                if addr and addr.startswith("0x"):
                    print(f"[INFO] Found contract address in file: {addr}")
                    return addr
                else:
                    print(f"[DEBUG] Address in file does not start with 0x: '{addr}'")
        except Exception as e:
            print(f"[DEBUG] Error reading address file: {e}")
    else:
        print(f"[DEBUG] Address file does not exist")
    
    # Method 2: Try to find from recent contract creation transactions
    if web3.is_connected():
        try:
            latest_block = web3.eth.block_number
            print(f"[DEBUG] Latest block: {latest_block}")
            abi_path = os.path.join(os.path.dirname(__file__), "../blockchain/build/contracts/OrganMatcher.json")
            
            if os.path.exists(abi_path):
                with open(abi_path, "r") as f:
                    contract_abi = json.load(f)["abi"]
                
                # Check last 50 blocks for contract creation (faster)
                for block_num in range(max(0, latest_block - 50), latest_block + 1):
                    try:
                        block = web3.eth.get_block(block_num, full_transactions=True)
                        for tx in block.transactions:
                            if tx.to is None:  # Contract creation
                                try:
                                    receipt = web3.eth.get_transaction_receipt(tx.hash)
                                    if receipt.contractAddress:
                                        # Verify it's our contract
                                        test_contract = web3.eth.contract(
                                            address=receipt.contractAddress, 
                                            abi=contract_abi
                                        )
                                        # Try calling a function to verify
                                        if web3.eth.accounts:
                                            try:
                                                test_contract.functions.donors(web3.eth.accounts[0]).call()
                                                print(f"[INFO] Found contract via transaction scan: {receipt.contractAddress}")
                                                return receipt.contractAddress
                                            except:
                                                pass
                                except:
                                    pass
                    except:
                        pass
        except Exception as e:
            print(f"[DEBUG] Error scanning blocks: {e}")
    
    return None

# Initial blockchain connection attempt
print("Attempting to connect to blockchain...")
initialize_blockchain()

# Initialize IPFS handler
print("\nInitializing IPFS handler...")
init_ipfs_handler(use_local=True)
print("[IPFS] Ready to upload and store donor data on IPFS\n")

# ------------------- ROUTES -------------------

@app.route("/")
def home():
    """Start from login page (inside register.html)"""
    session.clear()
    return render_template("register.html", page_type="login")

@app.route("/health")
def health():
    """Check blockchain connection status"""
    global blockchain_connected
    
    # Try to reconnect if not connected
    if not blockchain_connected:
        initialize_blockchain()
    
    return {
        "status": "connected" if blockchain_connected else "disconnected",
        "contract_loaded": contract is not None,
        "contract_address": contract_address
    }


@app.route('/contract_info')
def contract_info():
    """Return contract ABI and address to frontend for client-side signing."""
    abi_path = os.path.join(os.path.dirname(__file__), "../blockchain/build/contracts/OrganMatcher.json")
    abi = None
    if os.path.exists(abi_path):
        try:
            with open(abi_path, 'r') as f:
                abi = json.load(f).get('abi')
        except Exception:
            abi = None

    return jsonify({
        'address': contract_address,
        'abi': abi
    })


@app.route('/record_tx', methods=['POST'])
def record_tx():
    """Record an on-chain transaction client-side sent back to server and generate QR."""
    data = request.get_json() or {}
    tx_hash = data.get('tx_hash')
    name = data.get('name') or ''
    role = data.get('role') or ''

    if not tx_hash or not re.match(r'^0x[0-9a-fA-F]{64}$', tx_hash):
        return jsonify({'error': 'Invalid tx_hash'}), 400

    # generate QR and return filename (import lazily to avoid heavy dependencies at startup)
    try:
        try:
            from qr_generator import generate_qr_code
            qr_filename = generate_qr_code(tx_hash)
        except Exception:
            qr_filename = None
        return jsonify({'qr_filename': qr_filename, 'tx_hash': tx_hash, 'name': name, 'role': role})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route("/login", methods=["POST"])
def login():
    """Handle login and redirect to donor or recipient form"""
    name = request.form["name"]
    account = request.form["account"]
    role = request.form["role"]

    session["name"] = name
    session["account"] = account
    session["role"] = role

    print(f"User logged in: {name} | Role: {role} | Account: {account}")

    if role == "donor":
        return redirect(url_for("donor_form"))
    elif role == "recipient":
        return redirect(url_for("recipient_form"))
    else:
        return redirect(url_for("home"))


# ---------------- DONOR ROUTES ----------------

@app.route("/donor_form")
def donor_form():
    """Show donor form"""
    if "role" not in session or session["role"] != "donor":
        return redirect(url_for("home"))
    return render_template("donor_form.html", show_qr=False)

@app.route("/submit_donor", methods=["POST"])
def submit_donor():
    """Handle donor data, upload to IPFS, and register on blockchain"""
    global blockchain_connected
    
    # Try to reconnect if not connected
    if not blockchain_connected:
        initialize_blockchain()
    
    donor_data = {
        "name": request.form["name"],
        "bloodGroup": request.form["blood_type"],
        "organType": request.form["organ"],
        "age": int(request.form["age"]),
        "gender": request.form["gender"],
        "location": request.form["location"],
        "contact": request.form["contact"],
        "account": session.get("account"),
    }
    # ----------------- Validation: uniqueness & contact format -----------------
    import re as _re
    contact_raw = donor_data.get("contact", "") or ""
    contact_digits = _re.sub(r'\D', '', contact_raw)
    # If location contains India or Pakistan, require 10-digit phone
    loc = (donor_data.get("location") or "").lower()
    if any(c in loc for c in ["india", "pakistan"]):
        if len(contact_digits) != 10:
            return render_template("error.html", message="Contact number must be 10 digits for India/Pakistan. Please go back and correct it.")

    # Uniqueness enforcement: only apply for manual entries (no connected wallet).
    # If the user is registered via a connected wallet (session account present),
    # allow multiple registrations under that wallet (no uniqueness restriction).
    if not donor_data.get("account"):
        try:
            existing_donors = get_donors()
            existing_recipients = get_recipients()
            for d in existing_donors:
                cd = _re.sub(r'\D', '', str(d.get('contact') or ""))
                if contact_digits and cd and cd == contact_digits:
                    return render_template("error.html", message="A donor or recipient with this contact already exists. Contact must be unique.")
            for r in existing_recipients:
                cr = _re.sub(r'\D', '', str(r.get('contact') or ""))
                if contact_digits and cr and cr == contact_digits:
                    return render_template("error.html", message="A donor or recipient with this contact already exists. Contact must be unique.")
        except Exception:
            # If store unavailable, continue but log
            print("[WARN] Could not validate uniqueness due to data store error")
    else:
        print("[INFO] Connected wallet detected; skipping contact uniqueness enforcement for donor registration.")
    
    # =============== IPFS UPLOAD ===============
    ipfs_hash = None
    ipfs_handler = get_ipfs_handler()
    
    # Prepare data for IPFS (exclude account to avoid exposing wallet)
    ipfs_data = {
        "name": donor_data["name"],
        "bloodGroup": donor_data["bloodGroup"],
        "organType": donor_data["organType"],
        "age": donor_data["age"],
        "gender": donor_data["gender"],
        "location": donor_data["location"],
        "contact": donor_data["contact"],
        "timestamp": time.time(),
        "type": "donor_registration"
    }
    
    ipfs_hash = ipfs_handler.upload_donor_data(ipfs_data)
    print(f"[IPFS] Donor data uploaded: {ipfs_hash}")
    
    # =============== BLOCKCHAIN TRANSACTION ===============
    tx_hash_hex = None

    if contract and blockchain_connected:
        try:
            # Get account address from session or Ganache
            from_address = donor_data["account"]
            accounts = web3.eth.accounts
            # If user provided an address but Ganache doesn't recognize it, fallback to Ganache account
            if from_address and accounts and from_address not in accounts:
                print(f"[WARNING] Provided account {from_address} not found in Ganache accounts. Using {accounts[0]} instead.")
                from_address = accounts[0]
            if not from_address:
                from_address = accounts[0] if accounts else None
            if not from_address:
                raise ValueError("No Ethereum account available for transaction")

            tx_hash = contract.functions.registerDonor(
                donor_data["bloodGroup"],
                donor_data["organType"],
                donor_data["age"],
                donor_data["gender"],
                "",  # hlaType - not collected in form, using empty string
                donor_data["location"],
                ipfs_hash or ""  # Include IPFS hash in blockchain record
            ).transact({"from": from_address})
            tx_hash_hex = tx_hash.hex()
            print(f"Transaction hash: {tx_hash_hex}")
        except Exception as e:
            print("Blockchain transaction failed:", e)
    else:
        print("[INFO] Running in simulation mode (no blockchain).")
        # Generate a valid mock transaction hash for simulation mode
        tx_hash_hex = generate_mock_tx_hash(donor_data["name"])

    # Save donor entry to local data store. QR will be generated when donor is matched to a recipient.
    donor_entry = {
        "name": donor_data["name"],
        "bloodGroup": donor_data["bloodGroup"],
        "organType": donor_data["organType"],
        "age": donor_data["age"],
        "gender": donor_data["gender"],
        "location": donor_data["location"],
        "contact": donor_data["contact"],
        "account": donor_data.get("account"),
        "ipfs_hash": ipfs_hash,
        "tx_hash": tx_hash_hex
    }
    donor_id = add_donor(donor_entry)
    print(f"[DONOR_SAVE] Saved donor: {donor_entry.get('name')} with ID: {donor_id}")

    qr_base64 = ""  # QR will be provided later when matched
    
    # Format timestamp for display
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Generate donor ID from tx_hash
    donor_id = f"DONOR-{tx_hash_hex[:8].upper()}" if tx_hash_hex else "PENDING"
    # Prefer local donor_id if available
    donor_id = donor_entry.get("id") or donor_id
    return render_template(
        "donor_completion.html",
        donor_id=donor_id,
        tx_hash=tx_hash_hex,
        ipfs_hash=ipfs_hash or "LOCAL_STORAGE",
        timestamp=timestamp,
        qr_code=qr_base64
    )

# ---------------- RECIPIENT ROUTES ----------------

@app.route("/recipient_form")
def recipient_form():
    """Show recipient form"""
    if "role" not in session or session["role"] != "recipient":
        return redirect(url_for("home"))
    return render_template("recipient_form.html")

@app.route("/submit_recipient", methods=["POST"])
def submit_recipient():
    """Handle recipient data, upload to IPFS, and register on blockchain"""
    global blockchain_connected
    
    # Try to reconnect if not connected
    if not blockchain_connected:
        initialize_blockchain()
    
    recipient_data = {
        "name": request.form["name"],
        "organType": request.form["organ_type"],
        "bloodGroup": request.form["blood_group"],
        "age": int(request.form["age"]),
        "gender": request.form["gender"],
        "urgency": request.form["urgency"],
        "location": request.form["location"],
        "account": session.get("account"),
    }

    # ----------------- Validation: uniqueness for recipient -----------------
    # Try to ensure recipient is unique by account or by name+location+organ
    # Only enforce uniqueness when there's no connected wallet (manual entry).
    if not recipient_data.get('account'):
        try:
            existing_recipients = get_recipients()
            existing_donors = get_donors()
            # Check account uniqueness (if user provided an account)
            acct = (recipient_data.get('account') or '').strip()
            if acct:
                for r in existing_recipients:
                    if str(r.get('account') or '').strip().lower() == acct.lower():
                        return render_template("error.html", message="A recipient with this account already exists.")
                for d in existing_donors:
                    if str(d.get('account') or '').strip().lower() == acct.lower():
                        return render_template("error.html", message="An entry with this account already exists.")

            # Check for duplicate by name+location+organType (basic check)
            name = (recipient_data.get('name') or '').strip().lower()
            loc = (recipient_data.get('location') or '').strip().lower()
            organ = (recipient_data.get('organType') or '').strip().lower()
            for r in existing_recipients:
                if (str(r.get('name') or '').strip().lower() == name and
                    str(r.get('location') or '').strip().lower() == loc and
                    str(r.get('organType') or '').strip().lower() == organ):
                    return render_template("error.html", message="A similar recipient entry already exists. Please verify before submitting.")
        except Exception:
            print("[WARN] Could not fully validate recipient uniqueness due to data store error")
    else:
        print("[INFO] Connected wallet detected; skipping recipient uniqueness enforcement for connected-wallet registration.")

    # =============== IPFS UPLOAD ===============
    ipfs_hash = None
    ipfs_handler = get_ipfs_handler()
    
    # Prepare data for IPFS
    ipfs_data = {
        "name": recipient_data["name"],
        "bloodGroup": recipient_data["bloodGroup"],
        "organType": recipient_data["organType"],
        "age": recipient_data["age"],
        "gender": recipient_data["gender"],
        "location": recipient_data["location"],
        "urgency": recipient_data["urgency"],
        "timestamp": time.time(),
        "type": "recipient_registration"
    }
    
    ipfs_hash = ipfs_handler.upload_donor_data(ipfs_data)
    print(f"[IPFS] Recipient data uploaded: {ipfs_hash}")

    # =============== BLOCKCHAIN TRANSACTION ===============
    tx_hash_hex = None

    if contract and blockchain_connected:
        try:
            emergency = recipient_data["urgency"].lower() == "urgent"
            # Get account address from session or Ganache
            from_address = recipient_data["account"]
            accounts = web3.eth.accounts
            # If user provided an address but Ganache doesn't recognize it, fallback to Ganache account
            if from_address and accounts and from_address not in accounts:
                print(f"[WARNING] Provided account {from_address} not found in Ganache accounts. Using {accounts[0]} instead.")
                from_address = accounts[0]
            if not from_address:
                from_address = accounts[0] if accounts else None
            if not from_address:
                raise ValueError("No Ethereum account available for transaction")
            
            tx_hash = contract.functions.registerRecipient(
                recipient_data["bloodGroup"],
                recipient_data["organType"],
                recipient_data["age"],
                recipient_data["gender"],
                "",  # hlaType - not collected in form, using empty string
                recipient_data["location"],
                emergency,
                ipfs_hash or ""  # Include IPFS hash in blockchain record
            ).transact({"from": from_address})
            tx_hash_hex = tx_hash.hex()
        except Exception as e:
            print("Blockchain transaction failed:", e)
    else:
        print("[INFO] Running in simulation mode (no blockchain).")
        # Generate a valid mock transaction hash for simulation mode
        tx_hash_hex = generate_mock_tx_hash(recipient_data["name"])

    # Save recipient entry to local data store. Matching will be done later.
    recipient_entry = {
        "name": recipient_data["name"],
        "bloodGroup": recipient_data["bloodGroup"],
        "organType": recipient_data["organType"],
        "age": recipient_data["age"],
        "gender": recipient_data["gender"],
        "urgency": recipient_data["urgency"],
        "location": recipient_data["location"],
        "account": recipient_data.get("account"),
        "ipfs_hash": ipfs_hash,
        "tx_hash": tx_hash_hex
    }
    recipient_id = add_recipient(recipient_entry)
    print(f"[RECIPIENT_SAVE] Saved recipient: {recipient_entry.get('name')} with ID: {recipient_id}")

    qr_base64 = ""
    
    # Format timestamp for display
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Generate recipient ID from tx_hash
    recipient_id = f"RECIPIENT-{tx_hash_hex[:8].upper()}" if tx_hash_hex else "PENDING"
    recipient_id = recipient_entry.get("id") or recipient_id
    return render_template(
        "recipient_completion.html",
        recipient_id=recipient_id,
        tx_hash=tx_hash_hex,
        ipfs_hash=ipfs_hash or "LOCAL_STORAGE",
        timestamp=timestamp,
        blood_type=recipient_data["bloodGroup"],
        qr_code=qr_base64
    )

# ---------------- BLOCKCHAIN DATA VIEWING ROUTES ----------------

@app.route("/view_all")
def view_all():
    """View all donors and recipients from blockchain, or fall back to local store"""
    global blockchain_connected
    
    # Try to reconnect if not connected
    if not blockchain_connected:
        initialize_blockchain()
    
    donors_list = []
    recipients_list = []
    
    if contract and blockchain_connected and web3.is_connected():
        try:
            # Get all accounts from Ganache
            accounts = web3.eth.accounts
            
            # Get all donors (show all registered, not just available)
            for account in accounts:
                try:
                    donor = contract.functions.donors(account).call()
                    # Check if donor exists (at least one field is not empty)
                    if donor[0]:  # bloodGroup field check
                        donors_list.append({
                            "address": account,
                            "bloodGroup": donor[0],
                            "organType": donor[1],
                            "age": donor[2],
                            "gender": donor[3],
                            "location": donor[5],
                            "matched": donor[7]
                        })
                except:
                    pass
            
            # Get all recipients (try to get up to 100 recipients)
            try:
                # Since we can't get array length directly, try to fetch recipients by index
                # Stop when we get an error (array out of bounds)
                for i in range(100):  # Limit to 100 recipients
                    try:
                        recipient = contract.functions.recipients(i).call()
                        recipients_list.append({
                            "index": i,
                            "bloodGroup": recipient[0],
                            "organType": recipient[1],
                            "age": recipient[2],
                            "gender": recipient[3],
                            "location": recipient[5],
                            "emergency": recipient[6],
                            "timestamp": recipient[7],
                            "address": recipient[8],
                            # On-chain recipients don't have a local 'matched' flag; treat as unmatched by default
                            "matched": False
                        })
                    except:
                        break  # No more recipients
            except Exception as e:
                print(f"Error fetching recipients: {e}")
        except Exception as e:
            print(f"Error fetching blockchain data: {e}")
    
    # If blockchain data is not available or lists are empty, fall back to local store
    if not donors_list and not recipients_list:
        try:
            local_donors = get_donors()
            local_recipients = get_recipients()
            print(f"[VIEW_ALL] Fallback: loaded {len(local_donors)} donors and {len(local_recipients)} recipients from local store")
            
            # Map local store entries to the view expected fields
            donors_list = []
            for d in local_donors:
                donors_list.append({
                    "address": d.get("account") or d.get("address") or "local",
                    "bloodGroup": d.get("bloodGroup"),
                    "organType": d.get("organType"),
                    "age": d.get("age"),
                    "gender": d.get("gender"),
                    "location": d.get("location"),
                    "matched": d.get("matched", False)
                })
            recipients_list = []
            for idx, r in enumerate(local_recipients):
                recipients_list.append({
                    "index": idx,
                    "address": r.get("account") or r.get("address") or "local",
                    "bloodGroup": r.get("bloodGroup"),
                    "organType": r.get("organType"),
                    "age": r.get("age"),
                    "gender": r.get("gender"),
                    "location": r.get("location"),
                    "emergency": (str(r.get("urgency", "")).lower() == "urgent"),
                    "timestamp": r.get("timestamp"),
                    "matched": r.get("matched", False)
                })
        except Exception as e:
            print(f"[DEBUG] Could not load local store for fallback: {e}")

    return render_template("view_all.html", 
                         donors=donors_list, 
                         recipients=recipients_list,
                         blockchain_connected=blockchain_connected)


@app.route("/manage_entries")
def manage_entries():
    """Admin interface: view stored donors and recipients and perform matches."""
    donors = get_donors()
    recipients = get_recipients()
    # Support pre-selection via query parameter (recipient_address or recipient_id)
    selected_recipient_id = None
    selected_recipient_address = request.args.get('recipient_address') or request.args.get('recipient_id')
    if selected_recipient_address:
        # Try to find a matching recipient by id or by account/address field
        for r in recipients:
            if not r:
                continue
            # r may have 'id' or 'account' depending on store implementation
            if str(r.get('id')) == str(selected_recipient_address) or str(r.get('account')) == str(selected_recipient_address) or str(r.get('address')) == str(selected_recipient_address):
                selected_recipient_id = r.get('id')
                break

    # Only show unmatched recipients first (recent ones)
    return render_template("manage_entries.html", donors=donors, recipients=recipients, selected_recipient_id=selected_recipient_id)


@app.route("/match", methods=["POST"])
def match():
    """Match a donor to a recipient, generate QR for donor and mark both as matched."""
    recipient_id = request.form.get("recipient_id")
    donor_id = request.form.get("donor_id")
    if not recipient_id or not donor_id:
        return "Missing recipient or donor id", 400

    # Load entries
    donors = get_donors()
    recipients = get_recipients()

    donor = next((d for d in donors if d.get("id") == donor_id), None)
    recipient = next((r for r in recipients if r.get("id") == recipient_id), None)

    if not donor or not recipient:
        return "Donor or recipient not found", 404

    # Simple validation: ensure organ and blood match
    if donor.get("organType") != recipient.get("organType") or donor.get("bloodGroup") != recipient.get("bloodGroup"):
        return "Selected donor does not match recipient criteria", 400

    # Generate QR for donor (if not already generated)
    try:
        from qr_generator import generate_qr_code
        tx_hash = donor.get("tx_hash")
        qr_filename, actual_tx_hash = generate_qr_code(tx_hash)
        # If QR generator created a mock hash (because tx_hash was None), update the donor record
        if actual_tx_hash and actual_tx_hash != tx_hash:
            update_donor(donor_id, {"tx_hash": actual_tx_hash})
            donor["tx_hash"] = actual_tx_hash
    except Exception as e:
        qr_filename = None
        print(f"QR generation failed: {e}")

    # Update store: mark matched and save qr filename
    update_donor(donor_id, {"matched": True, "qr_filename": qr_filename})
    update_recipient(recipient_id, {"matched": True, "matched_donor_id": donor_id})

    # Read QR image and send base64 so it can be shown directly
    qr_base64 = ""
    if qr_filename:
        qr_path = os.path.join(os.path.dirname(__file__), "../frontend/static/qr_code", qr_filename)
        if os.path.exists(qr_path):
            with open(qr_path, "rb") as img_file:
                qr_base64 = base64.b64encode(img_file.read()).decode('utf-8')

    # Render a simple result page showing QR to be given to recipient
    return render_template("match_result.html", donor=donor, recipient=recipient, qr_code=qr_base64)

@app.route("/view_transaction/<tx_hash>")
def view_transaction(tx_hash):
    """View transaction details by hash (with fallback to mock data if blockchain unavailable)"""
    global blockchain_connected
    
    # Try to reconnect if not connected
    if not blockchain_connected:
        initialize_blockchain()
    
    tx_data = None
    receipt = None
    is_simulated = False
    
    # Validate tx_hash format first
    if not tx_hash or not re.match(r'^0x[0-9a-fA-F]{64}$', tx_hash):
        tx_data = {"error": "Invalid transaction hash format"}
        return render_template("view_transaction.html", tx_data=tx_data, blockchain_connected=blockchain_connected, is_simulated=False)

    # Try to fetch from blockchain if connected
    if contract and blockchain_connected and web3.is_connected():
        try:
            # Get transaction receipt
            receipt = web3.eth.get_transaction_receipt(tx_hash)
            
            # Get transaction details
            tx = web3.eth.get_transaction(tx_hash)
            
            tx_data = {
                "hash": tx_hash,
                "from": tx["from"],
                "to": tx["to"],
                "blockNumber": receipt["blockNumber"],
                "gasUsed": receipt["gasUsed"],
                "status": "Success" if receipt["status"] == 1 else "Failed",
                "timestamp": None,
                "value": 0
            }
            
            # Try to get block timestamp
            try:
                block = web3.eth.get_block(receipt["blockNumber"])
                tx_data["timestamp"] = block["timestamp"]
            except:
                pass
                
        except Exception as e:
            print(f"Error fetching transaction: {e}")
            # Fall through to simulation mode below
            tx_data = None
    
    # If blockchain unavailable or tx not found, show simulated/mock data
    if tx_data is None:
        print(f"[SIMULATION] Generating mock transaction details for hash: {tx_hash}")
        is_simulated = True
        # Generate mock transaction data for offline mode
        import hashlib
        # Derive realistic-looking addresses deterministically from tx_hash
        hex_full = hashlib.sha256(tx_hash.encode()).hexdigest()
        # Use 40 hex chars for addresses
        mock_from = '0x' + hex_full[0:40]
        mock_to = '0x' + hex_full[40:80]
        # Make block number reasonably large (e.g., base + offset)
        mock_block = 100000 + (int(hex_full[0:8], 16) % 10000)
        # Deterministic gas used in a realistic range
        mock_gas = 21000 + (int(hex_full[8:12], 16) % 30000)

        tx_data = {
            "hash": tx_hash,
            "from": mock_from,
            "to": mock_to,
            "blockNumber": mock_block,
            "gasUsed": mock_gas,
            "status": "Success",  # Assume success for simulated
            "timestamp": int(time.time()),
            "value": 0
        }
    
    return render_template("view_transaction.html", 
                         tx_data=tx_data,
                         blockchain_connected=blockchain_connected,
                         is_simulated=is_simulated)


@app.route('/view_transaction/')
def view_transaction_root():
    """Helpful page when /view_transaction/ is visited without a hash"""
    return render_template('view_transaction.html', tx_data={"error": "No transaction hash provided. Please paste a full 0x... hash (0x + 64 hex chars) into the scanner or use the View All page."}, blockchain_connected=blockchain_connected)

@app.route("/scan_qr")
def scan_qr():
    """QR code scanner page"""
    return render_template("scan_qr.html")

@app.route("/decode_qr", methods=["POST"])
def decode_qr():
    """Decode QR code data and redirect to transaction view"""
    qr_data = request.form.get("qr_data", "").strip()
    
    # Extract transaction hash from QR code text.
    # Prefer exact 0x + 64-hex match. If not found, try to find any 0x+hex substring and
    # normalize it into candidate hashes. Also accept raw 64-hex or 40-hex without 0x.
    tx_hash = None

    # Preferred: exact 64-hex match
    m = re.search(r'0x[a-fA-F0-9]{64}', qr_data)
    if m:
        tx_hash = m.group(0)
        print(f"[DEBUG] Found exact 64-hex transaction hash: {tx_hash}")
        # Prefer showing the matched donor/recipient when scanning a QR
        return redirect(url_for("view_match", tx_hash=tx_hash))

    # Find all 0x+hex substrings as candidates
    candidates = []
    for m2 in re.finditer(r'0x[0-9a-fA-F]+', qr_data):
        raw = m2.group(0)
        # keep only hex chars after 0x
        hexpart = re.sub(r'[^0-9a-fA-F]', '', raw[2:])
        if not hexpart:
            continue
        # prefer 64-length when possible
        if len(hexpart) >= 64:
            cand = '0x' + hexpart[:64]
            candidates.append(cand)
        elif len(hexpart) >= 40:
            cand = '0x' + hexpart[:40]
            candidates.append(cand)
        else:
            # too short, but include as last-resort
            candidates.append('0x' + hexpart)

    # If any 64-length candidate found, use first and redirect
    for c in candidates:
        if c and re.match(r'^0x[0-9a-fA-F]{64}$', c):
            print(f"[DEBUG] Using candidate 64-hex tx hash: {c}")
            return redirect(url_for("view_match", tx_hash=c))

    # If no 0x-style candidates were found, try raw hex patterns (without 0x)
    if not candidates:
        m_raw64 = re.search(r'\b([0-9a-fA-F]{64})\b', qr_data)
        if m_raw64:
            cand = '0x' + m_raw64.group(1)
            print(f"[DEBUG] Found raw 64-hex, using as tx hash: {cand}")
            return redirect(url_for("view_match", tx_hash=cand))
        m_raw40 = re.search(r'\b([0-9a-fA-F]{40})\b', qr_data)
        if m_raw40:
            cand = '0x' + m_raw40.group(1)
            print(f"[DEBUG] Found raw 40-hex (address), using as candidate: {cand}")
            return render_template("scan_qr.html", error=("⚠️ Found an address-like value but no full transaction hash.\n" 
                                                           "You can use this candidate or paste the full tx hash."), suggested_hash=cand)

    # No 64-length hash found. If we have shorter candidates, present them to the user
    if candidates:
        # prepare a helpful message and prefill the textarea with the first candidate so user can copy/paste
        message = (
            "⚠️ No full 64-hex transaction hash found.\n"
            "Suggested candidate(s) were detected — copy the one you trust and paste into the box to view details.\n"
        )
        # join unique candidates
        unique = []
        for c in candidates:
            if c not in unique:
                unique.append(c)
        # show first candidate in the textarea so user can easily submit
        suggested = unique[0]
        print(f"[DEBUG] Candidates found: {unique}")
        return render_template("scan_qr.html", error=message, suggested_hash=suggested)

    # Nothing useful found
    print(f"[DEBUG] Could not find any hash-like substring in: {qr_data}")
    return render_template("scan_qr.html", error="❌ Could not find transaction hash. Try pasting the raw 0x... hash or use a QR image that contains the transaction hash.")


@app.route("/view_match/<tx_hash>")
def view_match(tx_hash):
    """Show matched donor and recipient details for a tx_hash, plus transaction summary."""
    global blockchain_connected
    # Try to reconnect if not connected
    if not blockchain_connected:
        initialize_blockchain()

    # Validate tx_hash format first
    if not tx_hash or not re.match(r'^0x[0-9a-fA-F]{64}$', tx_hash):
        return render_template("scan_qr.html", error="Invalid transaction hash format. Please provide a 0x + 64 hex chars hash.")

    # Find donor by tx_hash in local store
    donor = None
    try:
        donors = get_donors()
        for d in donors:
            if d and str(d.get('tx_hash') or '').strip().lower() == tx_hash.lower():
                donor = d
                break
    except Exception:
        donor = None

    recipient = None
    if donor:
        # Find recipient matched to this donor
        try:
            recipients = get_recipients()
            for r in recipients:
                if r and str(r.get('matched_donor_id') or '') == str(donor.get('id')):
                    recipient = r
                    break
        except Exception:
            recipient = None

    # Fetch transaction data (reuse same logic as view_transaction)
    tx_data = None
    is_simulated = False
    if contract and blockchain_connected and web3.is_connected():
        try:
            receipt = web3.eth.get_transaction_receipt(tx_hash)
            tx = web3.eth.get_transaction(tx_hash)
            tx_data = {
                "hash": tx_hash,
                "from": tx["from"],
                "to": tx["to"],
                "blockNumber": receipt["blockNumber"],
                "gasUsed": receipt["gasUsed"],
                "status": "Success" if receipt.get("status") == 1 else "Failed",
                "timestamp": None,
                "value": 0
            }
            try:
                block = web3.eth.get_block(receipt["blockNumber"])
                tx_data["timestamp"] = block.get("timestamp")
            except Exception:
                pass
        except Exception as e:
            print(f"Error fetching transaction for view_match: {e}")
            tx_data = None

    if tx_data is None:
        # simulated
        is_simulated = True
        import hashlib
        hex_full = hashlib.sha256(tx_hash.encode()).hexdigest()
        mock_from = '0x' + hex_full[0:40]
        mock_to = '0x' + hex_full[40:80]
        mock_block = 100000 + (int(hex_full[0:8], 16) % 10000)
        mock_gas = 21000 + (int(hex_full[8:12], 16) % 30000)
        tx_data = {
            "hash": tx_hash,
            "from": mock_from,
            "to": mock_to,
            "blockNumber": mock_block,
            "gasUsed": mock_gas,
            "status": "Success",
            "timestamp": int(time.time()),
            "value": 0
        }

    return render_template("view_match.html", donor=donor, recipient=recipient, tx_data=tx_data, blockchain_connected=blockchain_connected, is_simulated=is_simulated)

# ---------------- MAIN ----------------
# ---------------- ADMIN DASHBOARD ROUTES ----------------
@app.route('/admin_dashboard')
def admin_dashboard():
    return render_template('admin_dashboard.html')

@app.route('/admin_stats')
def admin_stats():
    from data_store import get_donors, get_recipients
    donors = get_donors()
    recipients = get_recipients()
    donorCount = len(donors)
    recipientCount = len(recipients)
    matchedCount = sum(1 for r in recipients if r.get('matched'))
    pendingCount = recipientCount - matchedCount
    # Donor organ types
    organ_types = {}
    for d in donors:
        organ = d.get('organType','Unknown')
        organ_types[organ] = organ_types.get(organ,0)+1
    donorOrgans = {'labels': list(organ_types.keys()), 'values': list(organ_types.values())}
    # Recipient urgency
    urgency_types = {}
    for r in recipients:
        urg = r.get('urgency','Normal')
        urgency_types[urg] = urgency_types.get(urg,0)+1
    recipientUrgency = {'labels': list(urgency_types.keys()), 'values': list(urgency_types.values())}
    return jsonify({
        'donorCount': donorCount,
        'recipientCount': recipientCount,
        'matchedCount': matchedCount,
        'pendingCount': pendingCount,
        'donorOrgans': donorOrgans,
        'recipientUrgency': recipientUrgency
    })
def open_browser():
    """Open the browser after a short delay to ensure server is ready"""
    time.sleep(1.5)  # Wait for server to start
    webbrowser.open("http://127.0.0.1:5000")

if __name__ == "__main__":
    # Start browser in a separate thread
    threading.Thread(target=open_browser).start()
    print("\n" + "="*60)
    print("Starting Flask server...")
    print("Browser will open automatically at http://127.0.0.1:5000")
    print("="*60 + "\n")
    app.run(debug=True)
