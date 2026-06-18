"""
IPFS Handler Module
Handles file uploads to IPFS and hash management.
Uses web3.storage (Filecoin) for simple pinning, or local IPFS daemon.
"""

import json
import requests
from typing import Optional, Dict, Any

# IPFS Gateway (public, read-only)
IPFS_GATEWAY = "https://ipfs.io/ipfs"

# Try web3.storage first; fallback to local IPFS or mock
# (web3_storage_py is not a real package; using manual API calls instead)

class IPFSHandler:
    """
    Simple IPFS handler using Pinata (free tier) or local IPFS node.
    For production, replace with dedicated IPFS provider API.
    """
    
    def __init__(self, use_local: bool = True, local_api_url: str = "http://127.0.0.1:5001"):
        """
        Initialize IPFS handler.
        - use_local: True = use local IPFS daemon, False = use Pinata API
        - local_api_url: URL of local IPFS API (default: localhost:5001)
        """
        self.use_local = use_local
        self.local_api_url = local_api_url
        self.gateway = IPFS_GATEWAY
    
    def upload_donor_data(self, donor_data: Dict[str, Any]) -> Optional[str]:
        """
        Upload donor data JSON to IPFS and return IPFS hash.
        
        Args:
            donor_data: Dictionary with donor info (bloodGroup, organType, age, gender, location, etc.)
        
        Returns:
            IPFS hash (e.g., 'Qm...') or None if upload fails
        """
        try:
            json_data = json.dumps(donor_data, indent=2)
            
            if self.use_local:
                return self._upload_to_local_ipfs(json_data, "donor_data.json")
            else:
                return self._upload_to_pinata(json_data, "donor_data.json")
        except Exception as e:
            print(f"[ERROR] IPFS upload failed: {e}")
            return None
    
    def _upload_to_local_ipfs(self, file_content: str, filename: str) -> Optional[str]:
        """
        Upload file to local IPFS daemon.
        Requires: ipfs daemon running on localhost:5001
        """
        try:
            files = {'file': (filename, file_content.encode())}
            response = requests.post(
                f"{self.local_api_url}/api/v0/add",
                files=files,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                ipfs_hash = result.get('Hash')
                print(f"[IPFS] ✓ Uploaded to local IPFS: {ipfs_hash}")
                return ipfs_hash
            else:
                print(f"[IPFS] Local upload failed: {response.status_code} - {response.text}")
                return None
        except requests.exceptions.ConnectionError:
            print("[IPFS] ⚠️  Local IPFS daemon not running. Fallback: storing hash as mock.")
            # Fallback: return a mock hash (for dev/demo; won't actually be on IPFS)
            return self._generate_mock_hash(file_content)
        except Exception as e:
            print(f"[IPFS] Error uploading to local: {e}")
            return None
    
    def _upload_to_pinata(self, file_content: str, filename: str) -> Optional[str]:
        """
        Upload file to Pinata (Filecoin IPFS pinning service).
        Requires: PINATA_API_KEY and PINATA_API_SECRET in environment.
        """
        import os
        
        api_key = os.getenv("PINATA_API_KEY")
        api_secret = os.getenv("PINATA_API_SECRET")
        
        if not api_key or not api_secret:
            print("[IPFS] Pinata credentials not set. Using mock hash.")
            return self._generate_mock_hash(file_content)
        
        try:
            headers = {
                "pinata_api_key": api_key,
                "pinata_secret_api_key": api_secret
            }
            files = {'file': (filename, file_content.encode())}
            
            response = requests.post(
                "https://api.pinata.cloud/pinning/pinFileToIPFS",
                files=files,
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                ipfs_hash = result.get('IpfsHash')
                print(f"[IPFS] ✓ Pinned to Pinata: {ipfs_hash}")
                return ipfs_hash
            else:
                print(f"[IPFS] Pinata upload failed: {response.status_code}")
                return None
        except Exception as e:
            print(f"[IPFS] Pinata error: {e}")
            return None
    
    def _generate_mock_hash(self, content: str) -> str:
        """
        Generate a mock IPFS hash for demo/dev (when daemon unavailable).
        Uses SHA256 to create a deterministic hash prefix.
        """
        import hashlib
        hash_obj = hashlib.sha256(content.encode()).hexdigest()
        # IPFS hashes start with "Qm" (base58 encoded); we'll create a mock
        mock_hash = "Qm" + hash_obj[:44]
        print(f"[IPFS] Mock hash (daemon offline): {mock_hash}")
        return mock_hash
    
    def get_ipfs_url(self, ipfs_hash: str) -> str:
        """
        Construct publicly accessible IPFS gateway URL.
        """
        if not ipfs_hash:
            return ""
        return f"{self.gateway}/{ipfs_hash}"
    
    def retrieve_donor_data(self, ipfs_hash: str) -> Optional[Dict[str, Any]]:
        """
        Fetch donor data from IPFS using gateway.
        """
        try:
            url = self.get_ipfs_url(ipfs_hash)
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                return response.json()
            else:
                print(f"[IPFS] Retrieval failed: {response.status_code}")
                return None
        except Exception as e:
            print(f"[IPFS] Error retrieving data: {e}")
            return None


# Global instance (will be initialized in app.py)
ipfs_handler = None

def init_ipfs_handler(use_local: bool = True):
    """Initialize global IPFS handler."""
    global ipfs_handler
    ipfs_handler = IPFSHandler(use_local=use_local)
    print("[IPFS] Handler initialized (local mode)" if use_local else "[IPFS] Handler initialized (Pinata mode)")
    return ipfs_handler

def get_ipfs_handler() -> IPFSHandler:
    """Get the global IPFS handler instance."""
    global ipfs_handler
    if ipfs_handler is None:
        ipfs_handler = IPFSHandler(use_local=True)
    return ipfs_handler
