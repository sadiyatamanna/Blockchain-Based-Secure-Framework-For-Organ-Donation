// Simple deployment - run with: node deploy_simple.js
const Web3 = require('web3');
const fs = require('fs');
const path = require('path');

async function deploy() {
  console.log("\n========================================");
  console.log("DEPLOYING ORGANMATCHER CONTRACT");
  console.log("========================================\n");
  
  // Connect to Ganache
  const web3 = new Web3('http://127.0.0.1:7545');
  
  // Check connection
  const isConnected = await web3.eth.net.isListening();
  if (!isConnected) {
    console.error("❌ Cannot connect to Ganache!");
    console.error("Make sure Ganache is running on http://127.0.0.1:7545");
    process.exit(1);
  }
  console.log("✅ Connected to Ganache\n");
  
  // Get accounts
  const accounts = await web3.eth.getAccounts();
  console.log("Using account:", accounts[0]);
  console.log("Balance:", web3.utils.fromWei(await web3.eth.getBalance(accounts[0]), 'ether'), "ETH\n");
  
  // Load contract
  const contractPath = path.join(__dirname, 'build', 'contracts', 'OrganMatcher.json');
  if (!fs.existsSync(contractPath)) {
    console.error("❌ Contract not compiled!");
    console.error("Run: truffle compile");
    process.exit(1);
  }
  
  const contractData = JSON.parse(fs.readFileSync(contractPath, 'utf8'));
  const bytecode = contractData.bytecode;
  const abi = contractData.abi;
  
  console.log("Deploying contract...\n");
  
  // Deploy
  const contract = new web3.eth.Contract(abi);
  const deploy = contract.deploy({
    data: bytecode
  });
  
  try {
    const instance = await deploy.send({
      from: accounts[0],
      gas: 3000000
    });
    
    console.log("\n========================================");
    console.log("✅ CONTRACT DEPLOYED SUCCESSFULLY!");
    console.log("========================================");
    console.log("Contract Address:", instance.options.address);
    console.log("========================================\n");
    
    // Save address
    const addressFile = path.join(__dirname, '.contract_address');
    fs.writeFileSync(addressFile, instance.options.address);
    console.log("✅ Address saved to: .contract_address\n");
    console.log("📝 Update app.py line 80 with:");
    console.log(`   detected_address = "${instance.options.address}"\n`);
    
    return instance.options.address;
  } catch (error) {
    console.error("\n❌ DEPLOYMENT FAILED!");
    console.error("Error:", error.message);
    process.exit(1);
  }
}

deploy().catch(console.error);

