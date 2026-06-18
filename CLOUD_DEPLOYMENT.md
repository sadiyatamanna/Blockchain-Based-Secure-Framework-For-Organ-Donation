# Cloud Deployment Guide

Deploy the Organ Donation DApp backend to Render or Heroku, and frontend to Vercel/Netlify.

---

## Part 1: Backend Deployment (Render)

### Step 1: Create Render Account

1. Go to https://render.com
2. Sign up with GitHub
3. Authorize Render access to your repositories

### Step 2: Prepare Backend for Deployment

Create `backend/requirements.txt`:

```
Flask==2.3.0
Web3==6.8.0
python-dotenv==1.0.0
qrcode[pil]==7.4.2
Pillow==10.0.0
requests==2.31.0
gunicorn==21.2.0
```

Create `backend/Procfile`:

```
web: gunicorn -w 4 -b 0.0.0.0:$PORT app:app
```

Create `backend/runtime.txt`:

```
python-3.11.4
```

Create `backend/.env.example`:

```
FLASK_ENV=production
INFURA_KEY=your_infura_key
SEPOLIA_CONTRACT_ADDRESS=0x...
SEPOLIA_RPC=https://sepolia.infura.io/v3/your_key
PINATA_API_KEY=optional_for_ipfs
PINATA_API_SECRET=optional_for_ipfs
```

### Step 3: Update `app.py` for Production

```python
import os
from dotenv import load_dotenv

load_dotenv()

# Production settings
if os.getenv("FLASK_ENV") == "production":
    app.config['DEBUG'] = False
    # Use testnet/mainnet RPC
    web3 = Web3(Web3.HTTPProvider(os.getenv("SEPOLIA_RPC")))
else:
    app.config['DEBUG'] = True
    # Use local Ganache
    web3 = Web3(Web3.HTTPProvider("http://127.0.0.1:7545"))

# For production, open browser only on local
if os.getenv("FLASK_ENV") != "production":
    webbrowser.open("http://127.0.0.1:5000")
```

### Step 4: Push to GitHub

```powershell
git add .
git commit -m "Prepare for cloud deployment"
git push origin main
```

### Step 5: Deploy on Render

1. **Create New Web Service on Render:**
   - Go to https://dashboard.render.com
   - Click "New +" → "Web Service"
   - Connect GitHub repository
   - Select `organ_donation_project` repo
   - Set name: `organ-donation-backend`
   - Set root directory: `backend/`

2. **Configure Environment:**
   - Runtime: Python 3
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn -w 4 -b 0.0.0.0:$PORT app:app`

3. **Add Environment Variables:**
   - Click "Environment" → Add from `.env.example`:
     ```
     FLASK_ENV=production
     INFURA_KEY=<your_key>
     SEPOLIA_CONTRACT_ADDRESS=<contract_address>
     SEPOLIA_RPC=<sepolia_rpc_url>
     ```

4. **Deploy:**
   - Click "Create Web Service"
   - Wait for build to complete
   - Copy the generated URL (e.g., `https://organ-donation-backend.onrender.com`)

### Step 6: Enable CORS (if needed)

In `backend/app.py`:

```python
from flask_cors import CORS

CORS(app, resources={
    r"/api/*": {"origins": ["https://your-frontend-domain.com"]}
})
```

Install: `pip install flask-cors`

---

## Part 2: Frontend Deployment (Vercel)

### Step 1: Prepare Frontend

Create `frontend/vercel.json`:

```json
{
  "rewrites": [
    {
      "source": "/(.*)",
      "destination": "/index.html"
    }
  ]
}
```

Create `frontend/.env.production`:

```
REACT_APP_API_URL=https://organ-donation-backend.onrender.com
REACT_APP_CONTRACT_ADDRESS=0x...
```

### Step 2: Deploy to Vercel

1. Go to https://vercel.com
2. Click "Add New" → "Project"
3. Import `organ_donation_project` repo from GitHub
4. Set root directory: `frontend/`
5. Add environment variables from `.env.production`
6. Click "Deploy"

### Alternative: Netlify

1. Go to https://netlify.com
2. Click "Add new site" → "Import an existing project"
3. Connect GitHub
4. Select `organ_donation_project` repo
5. Set build command: `npm run build` (if React)
6. Set publish directory: `frontend/static/` or `frontend/`
7. Add environment variables
8. Deploy

---

## Part 3: Connect Frontend to Backend

Update frontend HTML files to call backend API:

```html
<script>
const API_URL = 'https://organ-donation-backend.onrender.com';

async function submitDonor() {
    const response = await fetch(`${API_URL}/submit_donor`, {
        method: 'POST',
        body: formData
    });
    const data = await response.json();
    console.log(data);
}
</script>
```

---

## Part 4: Monitoring & Scaling

### Render Dashboard
- **Logs:** Real-time debugging
- **Metrics:** CPU, memory, requests
- **Auto-scaling:** Set for high traffic

### Vercel Analytics
- **Web Vitals:** Performance metrics
- **Error tracking:** Automatic error reporting
- **Deployment history:** Rollback capability

---

## Estimated Monthly Costs

| Service | Free Tier | Paid |
|---------|-----------|------|
| Render (backend) | $7.99/month | $12–50 |
| Vercel (frontend) | Free (limited) | $20/month (Pro) |
| Infura RPC | Free (limited) | $50+ |
| Pinata IPFS | 1 GB free | $20/month (100 GB) |
| **Total** | ~$8 | $90–120 |

---

## Deployment Checklist

- [ ] Created `.env` files with secrets
- [ ] Updated `requirements.txt` with all dependencies
- [ ] Created `Procfile` for Render
- [ ] Created `vercel.json` for Vercel
- [ ] Pushed code to GitHub
- [ ] Configured Render web service
- [ ] Added environment variables on Render
- [ ] Deployed backend and copied URL
- [ ] Updated frontend API_URL
- [ ] Deployed frontend on Vercel/Netlify
- [ ] Tested full flow on production
- [ ] Enabled monitoring and logging
- [ ] Configured custom domain (optional)

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Backend 502 error | Check logs, verify environment variables |
| CORS blocked | Add frontend URL to CORS whitelist in app.py |
| Slow IPFS uploads | Use Pinata instead of local daemon |
| Frontend 404 errors | Ensure vercel.json rewrites are configured |
| Contract call fails | Verify contract address and testnet RPC |

---

## Custom Domain (Optional)

### Render
1. Go to service settings
2. Click "Custom Domain"
3. Add your domain
4. Update DNS records with CNAME

### Vercel
1. Go to project settings
2. Click "Domains"
3. Add your domain
4. Follow DNS setup instructions

---

## Disaster Recovery

**Backup procedure:**
```bash
git push origin main  # Backup code to GitHub
# Take snapshots of deployed services
```

**Rollback:**
- **Render:** Redeploy previous commit
- **Vercel:** Click "Deployments" → Select previous → "Promote"
