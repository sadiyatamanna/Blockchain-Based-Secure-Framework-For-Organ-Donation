# Testnet Deployment Guide

Deploy the Organ Donation DApp to Ethereum Sepolia Testnet.

## Prerequisites

- MetaMask wallet with Sepolia testnet enabled
- Testnet ETH (get free from [Sepolia Faucet](https://www.sepoliafaucet.com))
- Infura account (free) for RPC endpoint
- Git and Node.js installed

## Step 1: Get Testnet ETH

1. Visit https://www.sepoliafaucet.com
2. Connect MetaMask wallet
3. Request testnet ETH (you'll receive ~0.05 ETH)
4. Wait for confirmation

## Step 2: Configure Truffle for Sepolia

Edit `blockchain/truffle-config.js`:

```javascript
const HDWalletProvider = require('@truffle/hdwallet-provider');
const dotenv = require('dotenv');
dotenv.config();

const privateKey = process.env.PRIVATE_KEY; // Mnemonic or private key
const infuraKey = process.env.INFURA_KEY;

module.exports = {
  networks: {
    development: {
      host: "127.0.0.1",
      port: 7545,
      network_id: "*"
    },
    sepolia: {
      provider: () => new HDWalletProvider(
        privateKey,
        `https://sepolia.infura.io/v3/${infuraKey}`
      ),
      network_id: 11155111,
      gas: 5500000,
      gasPrice: 2000000000, // 2 gwei
      confirmations: 2,
      timeoutBlocks: 200,
      skipDryRun: true
    }
  },
  compilers: {
    solc: {
      version: "0.8.0"
    }
  }
};
```

## Step 3: Create `.env` File

In `blockchain/` directory, create `.env`:

```
PRIVATE_KEY=your_wallet_private_key_or_mnemonic
INFURA_KEY=your_infura_api_key
```

**⚠️ NEVER commit this file!** Add to `.gitignore`:

```
.env
*.env.local
```

## Step 4: Install Dependencies

```powershell
cd blockchain
npm install @truffle/hdwallet-provider dotenv
```

## Step 5: Deploy to Sepolia

```powershell
truffle migrate --network sepolia
```

**Expected output:**
```
Replacing 'OrganMatcher'
> contract address:    0xABC123...
```

**Copy the contract address!**

## Step 6: Update Backend Configuration

Create `backend/.env`:

```
INFURA_KEY=your_infura_api_key
SEPOLIA_CONTRACT_ADDRESS=0xABC123...
SEPOLIA_RPC=https://sepolia.infura.io/v3/your_infura_key
```

Update `backend/app.py` to read from `.env`:

```python
import os
from dotenv import load_dotenv

load_dotenv()

# Use testnet if available
TESTNET_MODE = os.getenv("SEPOLIA_RPC") is not None

if TESTNET_MODE:
    web3 = Web3(Web3.HTTPProvider(os.getenv("SEPOLIA_RPC")))
    contract_address = os.getenv("SEPOLIA_CONTRACT_ADDRESS")
    print(f"[INFO] Running on Sepolia testnet: {contract_address}")
else:
    web3 = Web3(Web3.HTTPProvider("http://127.0.0.1:7545"))
    print("[INFO] Running on local Ganache")
```

## Step 7: Verify Deployment

1. Go to https://sepolia.etherscan.io
2. Search for your contract address
3. Verify `registerDonor` and `registerRecipient` functions are present

## Step 8: Test on Testnet

1. Update MetaMask to Sepolia network
2. Visit http://localhost:5000
3. Register a donor/recipient
4. View transaction on Etherscan

## Troubleshooting

| Error | Solution |
|-------|----------|
| "Account out of funds" | Get more testnet ETH from faucet |
| "Network timeout" | Check Infura key, switch to different RPC |
| "Gas estimation failed" | Increase gas limit in truffle-config.js |
| "Contract not verified on Etherscan" | Manually verify using ABI at contract address |

## Next: Production Mainnet

When ready for mainnet:
1. Undergo security audit of OrganMatcher.sol
2. Update `truffle-config.js` with mainnet RPC
3. Deploy to mainnet (use real ETH, not test ETH)
4. Enable Etherscan verification for transparency
