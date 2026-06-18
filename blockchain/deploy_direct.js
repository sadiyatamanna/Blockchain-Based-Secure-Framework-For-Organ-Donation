// Direct deployment script - bypasses migration system
const OrganMatcher = artifacts.require("OrganMatcher");

module.exports = async function(deployer, network, accounts) {
  console.log("\n========================================");
  console.log("DEPLOYING ORGANMATCHER CONTRACT");
  console.log("========================================\n");
  console.log("Network:", network);
  console.log("Accounts:", accounts.length);
  console.log("Deploying from:", accounts[0]);
  console.log("\n");
  
  try {
    console.log("Deploying OrganMatcher contract...");
    await deployer.deploy(OrganMatcher);
    const instance = await OrganMatcher.deployed();
    
    console.log("\n========================================");
    console.log("✅ CONTRACT DEPLOYED SUCCESSFULLY!");
    console.log("========================================");
    console.log("Contract Address:", instance.address);
    console.log("========================================\n");
    
    // Save to file for easy access
    const fs = require('fs');
    const path = require('path');
    const addressFile = path.join(__dirname, '.contract_address');
    fs.writeFileSync(addressFile, instance.address);
    console.log("✅ Contract address saved to: .contract_address");
    console.log("\n📝 Update app.py with this address:");
    console.log(`   detected_address = "${instance.address}"`);
    console.log("\n");
    
    return instance;
  } catch (error) {
    console.error("\n❌ DEPLOYMENT FAILED!");
    console.error("Error:", error.message);
    console.error("\nMake sure:");
    console.error("1. Ganache is running on port 7545");
    console.error("2. You have enough ETH in your account");
    console.error("3. The network is correct in truffle-config.js");
    throw error;
  }
};

