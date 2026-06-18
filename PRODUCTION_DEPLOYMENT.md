# Production Deployment Checklist & Quick Start

## Pre-Deployment Checklist

- [ ] All errors fixed in `app.py` and `ipfs_handler.py` ✓
- [ ] Smart contract deployed to Ganache ✓
- [ ] `requirements.txt` up to date ✓
- [ ] `Procfile` created for Render ✓
- [ ] `runtime.txt` created ✓
- [ ] GitHub repository ready
- [ ] Environment variables documented

---

## Option 1: Deploy to Render (Backend) + Vercel (Frontend) - RECOMMENDED

### Step 1: Push Code to GitHub

```powershell
git init
git add .
git commit -m "Production ready: IPFS integration, testnet config, cloud deployment"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/organ_donation_project.git
git push -u origin main
```

### Step 2: Deploy Backend to Render

1. Go to https://dashboard.render.com
2. Click "New +" → "Web Service"
3. Connect GitHub and select `organ_donation_project`
4. Set:
   - **Name:** `organ-donation-backend`
   - **Root Directory:** `backend/`
   - **Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn -w 4 -b 0.0.0.0:$PORT app:app`

5. Add Environment Variables:
   ```
   FLASK_ENV=production
   INFURA_KEY=your_infura_api_key
   SEPOLIA_CONTRACT_ADDRESS=0x630589690929E9cdEFDeF0734717a9eF3Ec7Fcfe
   SEPOLIA_RPC=https://sepolia.infura.io/v3/your_infura_key
   IPFS_MODE=local  # or "pinata" if using Pinata
   ```

6. Click "Create Web Service" and wait for deployment
7. **Copy the backend URL** (e.g., `https://organ-donation-backend.onrender.com`)

### Step 3: Deploy Frontend to Vercel

1. Go to https://vercel.com/dashboard
2. Click "Add New" → "Project"
3. Import GitHub repo
4. Set Root Directory: `backend/` (since Flask serves HTML)
5. Add Environment Variables:
   ```
   REACT_APP_API_URL=https://organ-donation-backend.onrender.com
   ```
6. Click "Deploy"

### Step 4: Connect Frontend to Backend

Update `backend/app.py` CORS configuration:

```python
from flask_cors import CORS

CORS(app, resources={
    r"/*": {"origins": ["https://your-vercel-domain.vercel.app", "http://localhost:3000"]}
})
```

---

## Option 2: Deploy to Heroku (Classic - Deprecated but still works)

### Step 1: Install Heroku CLI

```powershell
# Download and install from https://devcenter.heroku.com/articles/heroku-cli
heroku login
```

### Step 2: Create Heroku App

```powershell
cd backend
heroku create organ-donation-backend
git push heroku main
heroku config:set FLASK_ENV=production
heroku config:set INFURA_KEY=your_key
heroku logs --tail
```

---

## Option 3: Quick Local Testing Before Production

```powershell
# Terminal 1: Start Ganache
ganache --host 0.0.0.0 --port 7545 --deterministic

# Terminal 2: Deploy contract
cd blockchain
truffle migrate

# Terminal 3: Start Flask in production mode
cd ../backend
$env:FLASK_ENV="production"
python app.py
```

Then visit `http://localhost:5000` and test end-to-end.

---

## Production Environment Variables

Create `.env` file in `backend/` (do NOT commit):

```
FLASK_ENV=production
SECRET_KEY=your-production-secret-key-min-32-chars
INFURA_KEY=pk_live_your_infura_api_key
SEPOLIA_CONTRACT_ADDRESS=0x630589690929E9cdEFDeF0734717a9eF3Ec7Fcfe
SEPOLIA_RPC=https://sepolia.infura.io/v3/your_infura_key
IPFS_MODE=pinata
PINATA_API_KEY=your_pinata_key
PINATA_API_SECRET=your_pinata_secret
DATABASE_URL=postgresql://user:pass@host/db  # Optional for future
```

Add to `.gitignore`:
```
.env
.env.local
.env.*.local
*.pem
*.key
```

---

## Verify Production Deployment

1. **Backend is running:**
   ```bash
   curl https://organ-donation-backend.onrender.com/health
   ```
   Expected: `{"status": "healthy", "blockchain": "connected"}`

2. **Frontend loads:**
   - Visit `https://your-domain.vercel.app`
   - Should see login page

3. **Test end-to-end:**
   - Register donor/recipient
   - See transaction hash
   - Scan QR code
   - View transaction on blockchain

---

## Cost Analysis (Monthly)

| Service | Free Tier | Pro |
|---------|-----------|-----|
| Render (Backend) | $7.99 | $12–50 |
| Vercel (Frontend) | Free | $20/mo |
| Infura (RPC) | Free (limited) | $20–100 |
| Pinata (IPFS) | 1GB free | $20/mo |
| **Total** | ~$8–30 | $50–170 |

---

## Scaling in Production

**If traffic increases:**
- Render: Auto-scale workers (Pro plan)
- Vercel: Automatic CDN caching
- Add Redis cache layer for IPFS queries
- Use database for transaction logging

---

## Monitoring & Logging

**Render Dashboard:**
- View logs: Service → Logs tab
- Metrics: CPU, memory, response time
- Alerts: Set up email notifications

**Vercel Analytics:**
- Web Vitals: LCP, FID, CLS
- Error tracking
- Real user monitoring

---

## Troubleshooting Production

| Error | Solution |
|-------|----------|
| 502 Bad Gateway | Check backend logs, restart service |
| CORS Error | Verify frontend URL in CORS whitelist |
| Contract not found | Verify SEPOLIA_CONTRACT_ADDRESS env var |
| IPFS timeout | Use Pinata if local daemon not available |
| High latency | Enable Vercel CDN caching for static assets |

---

## Post-Deployment

1. **Add custom domain** (optional)
   - Render: Settings → Custom Domain
   - Vercel: Settings → Domains

2. **Enable HTTPS** (automatic on Render/Vercel)

3. **Setup monitoring** (Uptime Robot, PagerDuty)

4. **Create backup process** for contract data

5. **Document API** for future developers

---

## Next: Mainnet Deployment

When ready for real money:
1. Get mainnet contract audited
2. Update RPC to `https://eth-mainnet.alchemyapi.io/v2/YOUR_KEY`
3. Deploy to mainnet (costs real ETH)
4. Enable Etherscan verification
5. Announce on social media

---

**Ready to deploy?** Start with Option 1 (Render + Vercel) - it's easiest and most cost-effective for startups.

Last updated: November 15, 2025
