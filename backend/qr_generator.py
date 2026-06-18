import qrcode
import os
import uuid
import socket
import hashlib

def generate_qr_code(tx_hash: str | None, filename: str = None):
    """
    Generate a QR code that includes the transaction hash and a helpful message.
    Scanning it will show both the hash and a link to view it (Ganache or Etherscan style).
    
    If tx_hash is None or invalid, generate a mock hash for simulation mode.
    """

    # Helper: try to discover a LAN-accessible IP for this machine.
    def _get_local_ip():
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            # doesn't actually send data, just used to get the outbound interface
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

    # Ensure tx_hash is always valid (0x + 64 hex)
    # If invalid/None, create a deterministic mock hash from timestamp
    if not tx_hash or not isinstance(tx_hash, str) or not tx_hash.startswith("0x"):
        # Generate a mock hash if none provided
        mock_seed = str(uuid.uuid4())
        mock_hash = '0x' + hashlib.sha256(mock_seed.encode()).hexdigest()
        tx_hash = mock_hash
        is_simulated = True
    else:
        is_simulated = False

    # Create a readable message to embed in QR
    local_ip = _get_local_ip()
    view_url = f"http://{local_ip}:5000/view_transaction/{tx_hash}"
    
    if is_simulated:
        qr_text = (
            f"✅ Organ Donation Registration (SIMULATION MODE)\n"
            f"Transaction Hash: {tx_hash}\n\n"
            f"View details: {view_url}\n"
            f"(This is a simulated transaction — no on-chain record was created.)\n"
            f"If Ganache is running, restart your app for real blockchain transactions."
        )
    else:
        qr_text = (
            f"✅ Organ Donation Blockchain Record\n"
            f"Transaction Hash: {tx_hash}\n\n"
            f"View on your device: {view_url}\n"
            f"Or view on Ganache: http://127.0.0.1:7545\n"
            f"Keep this QR as proof of registration."
        )

    # Build the QR code
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(qr_text)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")

    # Generate a filename using the transaction hash
    if filename is None:
        # Use a unique, non-sensitive filename so the file name itself does not expose the tx hash.
        # Keep a short derivative in the filename for human reference but do NOT use the full hash.
        unique = uuid.uuid4().hex[:12]
        if tx_hash and isinstance(tx_hash, str) and tx_hash.startswith("0x"):
            safe_short = tx_hash[2:10]  # include only first 8 hex chars for reference
            filename = f"qr_{unique}_{safe_short}.png"
        else:
            filename = f"contract_qr_{unique}.png"

    # Save inside frontend/static/qr_code
    # Get the directory of this file (backend), then go up one level to project root
    backend_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(backend_dir)
    output_dir = os.path.join(project_root, "frontend", "static", "qr_code")
    os.makedirs(output_dir, exist_ok=True)

    output_path = os.path.join(output_dir, filename)
    img.save(output_path)

    # Return both filename and the tx_hash (in case it was generated)
    return filename, tx_hash
