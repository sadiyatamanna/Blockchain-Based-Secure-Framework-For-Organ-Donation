// Simple script to deploy and get contract address
const OrganMatcher = artifacts.require("OrganMatcher");

module.exports = async function(deployer, network, accounts) {
  console.log("\n========================================");
  console.log("Deploying OrganMatcher Contract");
  console.log("========================================\n");
  
  await deployer.deploy(OrganMatcher);
  const instance = await OrganMatcher.deployed();
  
  console.log("\n========================================");
  console.log("CONTRACT DEPLOYED SUCCESSFULLY!");
  console.log("========================================");
  console.log("Contract Address:", instance.address);
  console.log("========================================\n");
  
  // Save to file
  const fs = require('fs');
  const path = require('path');
  const addressFile = path.join(__dirname, '.contract_address');
  fs.writeFileSync(addressFile, instance.address);
  console.log("Contract address saved to: .contract_address");
  console.log("\nYou can now use this address in app.py!\n");
};

